import yaml
import logfire

from typing import Any
from markdown_it import MarkdownIt

from Ingestion.schemas.document import RawDocuments ,DocumentBlock ,ParsedDocument
from Ingestion.loaders.loader import load_documents
from io import StringIO
from pydantic import ValidationError


parser = MarkdownIt()

SOURCE_BLOCKS = {
    "bullet_list_open": "list",
    "ordered_list_open": "list",
    "blockquote_open": "blockquote",
    "html_block": "html",
    "hr": "thematic_break"
}


def extract_front_matter(content: str) -> tuple[dict[str, Any], str, int]:
    """Extract YAML metadata while preserving Markdown content."""
    with logfire.span("Extracting YAML front matter") as span:

        lines = content.splitlines(keepends=True)

        closing_index = None

        # Check opening delimiter
        if not lines or lines[0].rstrip("\r\n") != "---":
            span.set_attribute("has_front_matter", False)
            return {}, content, 0

        # Find closing delimiter
        for index, line in enumerate(lines[1:], start=1):
            if line.rstrip("\r\n") == "---":
                closing_index = index
                break

        # Handle missing closing delimiter
        if closing_index is None:
            logfire.warning("Missing YAML closing delimiter")
            return {}, content, 0

        # Separate metadata and Markdown
        front_matter_text = "".join(lines[1:closing_index])
        markdown_body_text = "".join(lines[closing_index + 1:])
        line_offset = closing_index + 1

        try:
            front_matter_metadata = yaml.safe_load(front_matter_text)

        except yaml.YAMLError as error:
            logfire.warning("Failed to parse YAML front matter",error_type=type(error).__name__)
            return {}, content, 0

        # Handle empty YAML
        if front_matter_metadata is None:
            front_matter_metadata = {}

        # Validate metadata structure
        if not isinstance(front_matter_metadata, dict):
            logfire.warning("YAML metadata must be a dictionary")
            return {}, content, 0

        # Record successful extraction
        span.set_attribute("has_front_matter", True)

        span.set_attribute("metadata_fields",len(front_matter_metadata))
        span.set_attribute("line_offset", line_offset)
        return (
            front_matter_metadata,
            markdown_body_text,
            line_offset
        )

def parse_markdown_blocks(markdown_body_text: str,line_offset: int) -> list[DocumentBlock]:
    with logfire.span("Parse Markdown blocks") as span:
        # Input validation
        if not isinstance(markdown_body_text, str):
            raise TypeError("markdown_body_text must be a string")

        if type(line_offset) is not int or line_offset < 0:
            raise ValueError("line_offset must be a nonnegative integer")
        
        span.set_attribute("line_offset", line_offset)

        # Markdown token extraction
        tokens = parser.parse(markdown_body_text)

        span.set_attribute("token_count", len(tokens))

        lines = StringIO(markdown_body_text,newline="").readlines()

        heading_stack: list[tuple[int, str]] = []
        blocks: list[DocumentBlock] = []

        empty_headings = 0
        unsupported = 0

        for index, token in enumerate(tokens):
            # Skip nested and unmapped tokens
            if token.level != 0 or token.map is None:
                continue
            start, end = token.map
            start_line = start + line_offset + 1
            end_line = end + line_offset

            heading_level = None
            language = None

            # Headings and paragraphs
            if token.type in ("heading_open", "paragraph_open"):
                if (index + 1 >= len(tokens) or tokens[index + 1].type != "inline"):
                    raise ValueError(f"Expected inline text at line {start_line}")
                content = tokens[index + 1].content
                if token.type == "heading_open":
                    heading_level = int(token.tag[1:])
                    while(heading_stack and heading_stack[-1][0] >= heading_level):
                        heading_stack.pop()
                    if not content.strip():
                        empty_headings += 1
                        continue
                    heading_stack.append(
                        (heading_level, content)
                    )
                    block_type = "heading"
                else:
                    if not content.strip():
                        continue
                    block_type = "paragraph"

            # Code blocks
            elif token.type in ("fence", "code_block"):
                block_type = "code"
                content = token.content
                parts = token.info.split()
                language = parts[0] if parts else None

            # Lists, blockquotes, HTML and horizontal rules
            elif token.type in SOURCE_BLOCKS:
                block_type = SOURCE_BLOCKS[token.type]
                content = "".join(lines[start:end])
            # Unsupported tokens
            else:
                unsupported += 1
                continue

            # Pydantic validation
            try:
                block = DocumentBlock(
                    block_type=block_type,
                    content=content,
                    heading_path=[
                        title for _, title in heading_stack
                    ],
                    heading_level=heading_level,
                    language=language,
                    start_line=start_line,
                    end_line=end_line
                )
            except ValidationError:
                span.set_attribute("failed_block_type", block_type)
                span.set_attribute("failed_line", start_line)
                span.set_attribute("blocks_before_failure", len(blocks))
                raise
            blocks.append(block)

        # Observability
        span.set_attribute("block_count", len(blocks))
        span.set_attribute("empty_headings", empty_headings)
        span.set_attribute("unsupported_tokens", unsupported)

        return blocks


def parse_markdown(document: RawDocuments) -> ParsedDocument:
    with logfire.span("Parsing Markdown document",document_id=document.document_id,
                      dataset =document.dataset,file_type=document.file_type,) as span:
        stage = "check_file_type"
        try:
            if document.file_type.lower() != ".md":
                raise ValueError(f"Unsupported file type: {document.file_type}")
            
            stage = "front_matter"
            front_matter, body, offset = extract_front_matter(
                document.content
            )

            span.set_attribute("has_front_matter", offset > 0)
            span.set_attribute("line_offset", offset)
            span.set_attribute("body_length", len(body))

            stage = "blocks"

            blocks = parse_markdown_blocks(body, offset)
            span.set_attribute("block_count", len(blocks))

            stage = "parsed_document"

            result = ParsedDocument(
                document_id=document.document_id,
                dataset=document.dataset,
                source_url=document.source_url,
                source_path=document.source_path,
                content_hash=document.content_hash,
                metadata=document.metadata,
                front_matter=front_matter,
                line_offset=offset,
                blocks=blocks,
            )

        except Exception as error:
            span.set_attribute("parsing_success", False)
            span.set_attribute("failed_stage", stage)
            span.set_attribute("error_type", type(error).__name__)

            if isinstance(error, ValidationError):
                span.set_attribute(
                    "validation_error_count",
                    error.error_count()
                )
            raise
        span.set_attribute("parsing_success", True)
        
        return result