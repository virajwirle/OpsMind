from typing import Any
from pydantic import BaseModel,ConfigDict, Field , field_validator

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

