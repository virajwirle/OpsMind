from pathlib import Path
import json
import hashlib
import logfire

from pathlib import Path
from typing import Any
from collections.abc import Iterator

from Ingestion.schemas.document import RawDocuments

SUPPORTED_EXTENSIONS = {".md", ".json", ".html", ".h"}
def load_document(dataset_dir: Path , metadata : dict[str,Any])->RawDocuments:
    """To Load the Single Document"""
    with logfire.span("Loading document from {dataset}",dataset=dataset_dir.name) as span:
        try:
            required_fields = ("id", "path", "source", "sha256")
            for field in required_fields:
                value = metadata.get(field)
                if not isinstance(value,str) or not value.strip():
                    raise ValueError(f"Missing or invalid field: {field}")

            # Construct document path
            relative_path = Path(metadata["path"])
            source_dir = (dataset_dir / "data").resolve()
            file_path = (dataset_dir / relative_path).resolve()

            #validate path
            if relative_path.is_absolute() or not file_path.is_relative_to(source_dir):
                raise ValueError("Invalid document path")

            # indentify extension
            extension = file_path.suffix.lower()

            #check in supported Extension
            if extension not in SUPPORTED_EXTENSIONS:
                raise ValueError(f"Unsupported extension: {extension}")

            # Attach tracing information
            span.set_attribute("document_id", metadata["id"])
            span.set_attribute("file_type", extension)

            # Read original document
            raw_bytes = file_path.read_bytes()
            # Verify document integrity
            content_hash = hashlib.sha256(raw_bytes).hexdigest()
            if content_hash != metadata["sha256"]:
                raise ValueError("Document CheckSum MisMatch")
            
            #convert bytes into text
            content = raw_bytes.decode("utf-8")
            #check for the Empty String
            if not content.strip():
                raise ValueError("Document is Empty")

            # Validate JSON documents
            if extension == ".json":
                 if not isinstance(json.loads(content), dict):
                     raise ValueError("Expected a JSON object")

            span.set_attribute("file_size_bytes", len(raw_bytes))
            span.set_attribute("content_length", len(content))

            # Return raw document
            return RawDocuments(
                document_id=metadata["id"],
                dataset=dataset_dir.name,
                title=metadata.get("title"),
                category=metadata.get("category"),
                source_url=metadata["source"],
                source_path=metadata["path"],
                file_type=extension,
                version=metadata.get("version"),
                revision=metadata.get("revision"),
                repo=metadata.get("repo"),
                content_hash=content_hash,
                content=content,
                metadata=metadata.copy()
            )
        
        except (OSError, ValueError):
            logfire.exception("Failed to load document from {dataset}",dataset=dataset_dir.name,
                        document_id=metadata.get("id"),
                        source_path=metadata.get("path")
                    )
            raise



            
            

def load_manifest(dataset_dir: Path) -> list[Any]:
    """Used to Saved  metadata"""
    manifest_path = dataset_dir / "sources.json"
    with logfire.span("Loading manifest for {dataset}",dataset=dataset_dir.name,
        manifest_path=str(manifest_path)) as span:
        try:
            with manifest_path.open("r", encoding="utf-8") as file:
                manifest = json.load(file)

            if not isinstance(manifest, list):
                raise ValueError("Manifest must contain a JSON array")

            span.set_attribute("total_documents",len(manifest))

            return manifest

        except (OSError, ValueError):
            logfire.exception("Failed to load manifest for {dataset}",dataset=dataset_dir.name)
            raise



def load_documents(raw_dir: Path) -> Iterator[RawDocuments]:
    total_loaded = 0
    total_skipped = 0
    completed = False

    logfire.info("Starting document loading",raw_directory=str(raw_dir))
    try:
        for dataset_dir in raw_dir.iterdir():
            if not dataset_dir.is_dir():
                continue

            manifest = load_manifest(dataset_dir)

            dataset_loaded = 0
            dataset_skipped = 0

            for index, metadata in enumerate(manifest, start=1):
                try:
                    if not isinstance(metadata, dict):
                        raise ValueError("Invalid metadata record")

                    document = load_document(dataset_dir,metadata)

                except ValueError as error:

                    total_skipped += 1
                    dataset_skipped += 1

                    logfire.warning("Skipping invalid document",dataset=dataset_dir.name,manifest_index=index,
                        error=str(error))
                    continue

                total_loaded += 1
                dataset_loaded += 1

                yield document

            logfire.info("Finished loading {dataset}",dataset=dataset_dir.name,loaded=dataset_loaded,
                skipped=dataset_skipped
            )

        completed = True

    finally:
        logfire.info("Document loading summary",total_loaded=total_loaded,total_skipped=total_skipped,
            completed=completed
        )

    
