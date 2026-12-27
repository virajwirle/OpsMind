from typing import Any ,Literal
from pydantic import BaseModel,ConfigDict, Field , field_validator , model_validator

class RawDocuments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Document identification
    document_id: str
    dataset: str

    # Document metadata
    title: str | None = None
    category: str | None = None

    # Source information
    source_url: str
    source_path: str
    file_type: str

    # Version information
    version: str | None = None
    revision: str | None = None
    repo: str | None = None

    # Document integrity
    content_hash: str = Field(
        pattern=r"^[a-f0-9]{64}$"
    )

    # Original document content
    content: str

    # Original source metadata
    metadata: dict[str, Any]

    @field_validator(
        "document_id",
        "dataset",
        "source_url",
        "source_path",
        "file_type",
        "content"
    )

    @classmethod
    def validate_non_empty(cls, value:str)->str:
        if not value.strip():
            raise ValueError("Field cannot be blank")
        return value



class DocumentBlock(BaseModel):

    model_config = ConfigDict(extra="forbid")
    
    block_type:	Literal["heading","paragraph","code","list","blockquote","html","thematic_break"]	   #Restrict supported block types
    content: str	                   #Extracted document content
    heading_path : list[str] = Field(default_factory=list)	#Contextual hierarchy
    heading_level: int | None =  Field(default=None,ge=1,le=6)	#Heading depth for structural chunking
    language: str | None = None 	#Code language
    start_line:	int = Field(ge=1)	#Citation starting position
    end_line : int = Field(ge=1)

    @model_validator(mode="after")
    def validate_line_range(self):
        if self.end_line < self.start_line:
            raise ValueError("end_line must be greater than or equal to start_line")
        return self 


class ParsedDocument(BaseModel):

    model_config = ConfigDict(extra="forbid")

    # Document identity
    document_id: str = Field(min_length=1)
    dataset: str = Field(min_length=1)

    # Source information
    source_url: str = Field(min_length=1)
    source_path: str = Field(min_length=1)
    content_hash: str = Field(pattern=r"^[a-f0-9]{64}$")

    # Metadata
    metadata: dict[str, Any] = Field(default_factory=dict)
    front_matter: dict[str, Any] = Field(default_factory=dict)

    # Parsing information
    line_offset: int = Field(ge=0)

    # Structured document blocks
    blocks: list[DocumentBlock] = Field(min_length=1)

