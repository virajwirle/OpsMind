"""Models for section-aware Markdown chunks."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .document import DocumentBlock


class Piece(BaseModel):
    """Offsets refer to parsed content, including its original whitespace."""
    number: int = Field(ge=1)
    block: DocumentBlock
    begin: int = Field(default=0, ge=0)
    stop: int = Field(ge=0)
    prefix: str = ""  # repeated table header, never counted as new source
    overlap: bool = False

    @property
    def text(self):
        return self.block.content[self.begin:self.stop]


class Section(BaseModel):
    path: list[str]
    pieces: list[Piece]


class Citation(BaseModel):
    block: int = Field(ge=1)
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    begin: int = Field(ge=0)
    stop: int = Field(ge=0)
    overlap: bool
    repeated_header: bool
    fragment: bool


class DocumentChunk(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chunk_id: str
    document_id: str
    dataset: str
    source_url: str
    source_path: str
    content_hash: str
    sequence: int = Field(ge=1)
    heading_path: list[str]
    embedding_text: str = Field(min_length=1)
    model_name: str
    token_count: int = Field(gt=0)
    count_method: Literal["estimate", "gemini", "test"]
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    citations: list[Citation] = Field(min_length=1)
    block_types: list[str]
    languages: list[str]
    boundary: str

    @model_validator(mode="after")
    def check_ranges(self):
        if not any(not c.overlap for c in self.citations):
            raise ValueError("A chunk needs new evidence")
        for c in self.citations:
            if not self.start_line <= c.start_line <= c.end_line <= self.end_line:
                raise ValueError("Invalid source range")
            if c.stop < c.begin:
                raise ValueError("Invalid content offsets")
        return self
