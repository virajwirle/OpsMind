import yaml
import logfire

from typing import Any
from markdown_it import MarkdownIt


parser = MarkdownIt()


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