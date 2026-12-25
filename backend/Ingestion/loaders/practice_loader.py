# from pathlib import Path

# file_path = Path("data/raw/kubernetes/sources.json")

# print(file_path.name)
# print(file_path.stem)
# print(file_path.parent)
# print(file_path.parent.name)


# from pathlib import Path

# raw_dir = Path("data/raw")

# datasets = ["kubernetes", "docker", "prometheus"]

# for dataset in datasets:
#     dataset_dir = raw_dir / dataset
#     manifest_dir = dataset_dir / "sources.json"

#     print(manifest_dir)


# from pathlib import Path

# raw_dir = Path("data/raw")

# print(Path.cwd())

# print(raw_dir.exists())

# if raw_dir.exists:
#     for folder in raw_dir.iterdir():
#         print(folder.name)
#         print(folder.is_dir())
#         print(folder / "sources.json")
#         print((folder / "sources.json").exists())



# import hashlib
# import json
# import logfire

# from pathlib import Path
# from typing import Any


# SUPPORTED_EXTENSIONS = {".md", ".json", ".html", ".h"}


# def load_document(dataset_dir: Path, metadata: dict[str, Any]) -> dict[str, Any]:
#     with logfire.span("Loading document from {dataset}",dataset=dataset_dir.name) as span:
#         try:
#             # Validate required metadata
#             required_fields = ("id", "path", "source", "sha256")
#             for field in required_fields:
#                 value = metadata.get(field)

#                 if not isinstance(value, str) or not value.strip():
#                     raise ValueError(f"Missing or invalid field: {field}")

#             # Construct document path
#             relative_path = Path(metadata["path"])
#             source_dir = (dataset_dir / "data").resolve()
#             file_path = (dataset_dir / relative_path).resolve()

#             # Validate document location
#             if relative_path.is_absolute() or not file_path.is_relative_to(source_dir):
#                 raise ValueError("Invalid document path")

#             # Identify document format
#             extension = file_path.suffix.lower()

#             if extension not in SUPPORTED_EXTENSIONS:
#                 raise ValueError(f"Unsupported extension: {extension}")

#             # Attach tracing information
#             span.set_attribute("document_id", metadata["id"])
#             span.set_attribute("file_type", extension)

#             # Read original document
#             raw_bytes = file_path.read_bytes()

#             # Verify document integrity
#             content_hash = hashlib.sha256(raw_bytes).hexdigest()

#             if content_hash != metadata["sha256"]:
#                 raise ValueError("Document checksum mismatch")

#             # Convert bytes into text
#             content = raw_bytes.decode("utf-8")

#             if not content.strip():
#                 raise ValueError("Document is empty")

#             # Validate JSON documents
#             if extension == ".json":
#                 if not isinstance(json.loads(content), dict):
#                     raise ValueError("Expected a JSON object")

#             span.set_attribute("file_size_bytes", len(raw_bytes))
#             span.set_attribute("content_length", len(content))

#             # Return raw document
#             return {
#                 "document_id": metadata["id"],
#                 "dataset": dataset_dir.name,
#                 "title": metadata.get("title"),
#                 "category": metadata.get("category"),
#                 "source_url": metadata["source"],
#                 "source_path": metadata["path"],
#                 "file_type": extension,
#                 "version": metadata.get("version"),
#                 "revision": metadata.get("revision"),
#                 "repo": metadata.get("repo"),
#                 "content_hash": content_hash,
#                 "content": content,
#                 "metadata": metadata.copy()
#             }

#         except (OSError, ValueError):

#             logfire.exception(
#                 "Failed to load document from {dataset}",
#                 dataset=dataset_dir.name,
#                 document_id=metadata.get("id"),
#                 source_path=metadata.get("path")
#             )

#             raise