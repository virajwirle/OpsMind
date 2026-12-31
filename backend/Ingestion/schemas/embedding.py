from pydantic import BaseModel, ConfigDict, Field ,field_validator,model_validator
from Ingestion.schemas.chunk import DocumentChunk
import math

class EmbeddedChunk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk: DocumentChunk

    dense_vector: list[float] = Field(min_length=1)

    embedding_model: str = Field(min_length=1)

    dimensions: int = Field(gt=0)

    @field_validator("dense_vector")
    @classmethod
    def validate_dense_vector(cls, vector : list[float]) ->list[float]:
        if not all(math.isfinite(value) for value in vector):
            raise ValueError("Embedding contains NaN or infinity")

        if not any(vector):
            raise ValueError("Embedding cannot be a zero vector")

        return vector

    @model_validator(mode="after")
    def validate_embedding(self):

        if(len(self.dense_vector) != self.dimensions):
            raise ValueError(
                f"Expected{self.dimensions} dimensions",
                f"recived{len(self.dense_vector)}"
            )

        if self.embedding_model != self.chunk.model_name:
            raise ValueError(
                "Chunk and embedding model mismatch"
            )

        return self

