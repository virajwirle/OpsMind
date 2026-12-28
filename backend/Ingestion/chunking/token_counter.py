import math 
from pathlib import Path
from Ingestion.loaders.loader import load_document ,load_manifest
from Ingestion.parsers.markdown_parser import parse_markdown
from functools import lru_cache
from Ingestion.schemas.document import DocumentBlock

from google import genai
import os
from dotenv import load_dotenv
import logfire
from google.genai import errors
import re

api_key = os.getenv("GEMINI_BACKUP_API_KEY")
model_name = os.getenv("GEMINI_EMBEDDING_MODEL")
client = genai.Client(api_key = api_key,model=model_name)

load_dotenv()
CHARS_PER_TOKEN = {
    "paragraph": 4.0,
    "code": 2.5,
    "heading": 3.0,
    "list": 3.0,
    "blockquote": 3.5,
    "html": 2.5,
    "thematic_break": 2.0
}
DEFAULT_CHARS_PER_TOKEN = 3.0

def estimate_tokens(block: DocumentBlock) -> int:
    """Estimate token count using a block-specific character ratio."""

    if not isinstance(block, DocumentBlock):
        raise TypeError("Expected a DocumentBlock instance")

    if not block.content.strip():
        return 0

    ratio = CHARS_PER_TOKEN.get(block.block_type,DEFAULT_CHARS_PER_TOKEN)

    if ratio <= 0:
        raise ValueError(
            "Token estimation ratio must be positive"
        )

    estimated_tokens = math.ceil(
        len(block.content) / ratio
    )

    return estimated_tokens



@lru_cache(maxsize=1000)
def count_tokens(text: str, model_name: str) -> int:
    """Return the Gemini token count for the supplied text."""

    if not isinstance(text, str):
        raise TypeError("Text must be a string")

    if not isinstance(model_name, str):
        raise TypeError("Model name must be a string")

    if not model_name.strip():
        raise ValueError("Model name cannot be empty")

    if not text:
        return 0

    with logfire.span("Count Gemini tokens",character_count=len(text),model_name=model_name) as span:
        try:
            response = client.models.count_tokens(
                model=model_name,
                contents=text
            )

            token_count = response.total_tokens

            if token_count is None or token_count < 0:
                raise ValueError(
                    "Gemini returned an invalid token count"
                )

            span.set_attribute("token_count", token_count)
            span.set_attribute("success", True)

            return token_count

        except Exception as error:
            span.set_attribute("success", False)
            span.set_attribute(
                "error_type",
                type(error).__name__
            )

            if isinstance(error, errors.APIError):
                span.set_attribute("error_code", error.code)

            raise



def format_block(block: DocumentBlock) -> str:
    """Convert a parsed document block into formatted Markdown."""

    if not isinstance(block, DocumentBlock):
        raise TypeError("Expected a DocumentBlock instance")

    # Headings are included through contextual enrichment.
    # Thematic breaks are used as structural boundaries.
    if block.block_type in ("heading", "thematic_break"):
        return ""

    # Reconstruct Markdown code fences.
    if block.block_type == "code":

        content = block.content
        language = block.language or ""

        # Identify consecutive backticks inside the code.
        matches = re.findall(r"`+", content)

        longest = max(
            (len(match) for match in matches),
            default=0
        )

        # Ensure the outer fence is longer than internal backticks.
        fence_length = max(3, longest + 1)

        fence = "`" * fence_length

        # Ensure the closing fence starts on a new line.
        if content and not content.endswith("\n"):
            content += "\n"

        return f"{fence}{language}\n{content}{fence}"

    # These blocks already contain their required formatting.
    if block.block_type in (
        "paragraph",
        "list",
        "blockquote",
        "html"
    ):
        return block.content

    raise ValueError(
        f"Unsupported block type: {block.block_type}"
    )


