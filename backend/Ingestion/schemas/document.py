from typing import Any
from pydantic import BaseModel, ConfigDict, Field, field_validator

class RawDocuments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str
    dataset: str
    title: str | None = None
    category: str | None = None
    source_url: str
    source_path: str
    file_type: str
    version: str | None = None
    revision: str | None = None
    repo: str | None = None
    content_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    content: str
    metadata: dict[str, Any]

    @field_validator(
        "document_id", "dataset", "source_url",
        "source_path", "file_type", "content"
    )
    @classmethod
    def validate_non_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Field cannot be blank")
        return value

from typing import Literal
from pydantic import model_validator

class DocumentBlock(BaseModel):
    block_type: Literal["heading", "paragraph", "code", "list",
                        "blockquote", "html", "thematic_break"]
    content: str
    heading_path: list[str] = Field(default_factory=list)
    heading_level: int | None = Field(default=None, ge=1, le=6)
    language: str | None = None
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)

    @model_validator(mode="after")
    def check_block(self):
        if self.end_line < self.start_line:
            raise ValueError("Reversed source range")
        if (self.block_type == "heading") != (self.heading_level is not None):
            raise ValueError("Only headings require a heading level")
        if self.block_type != "code" and self.language is not None:
            raise ValueError("Language requires a code block")
        return self

class ParsedDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_id: str = Field(min_length=1)
    dataset: str = Field(min_length=1)
    source_url: str = Field(min_length=1)
    source_path: str = Field(min_length=1)
    content_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    metadata: dict[str, Any] = Field(default_factory=dict)
    front_matter: dict[str, Any] = Field(default_factory=dict)
    line_offset: int = Field(ge=0)
    blocks: list[DocumentBlock] = Field(min_length=1)
