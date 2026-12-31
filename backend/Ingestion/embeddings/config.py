from pydantic import BaseModel, Field, model_validator


class EmbeddingConfig(BaseModel):

    # Embedding configuration

    model_name: str = "gemini-embedding-2"

    dimensions: int = Field(default=768, gt=0)

    max_chunk_tokens: int = Field(default=768, gt=0)

    # Batch configuration

    max_batch_size: int = Field(default=10, gt=0)

    max_batch_tokens: int = Field(default=6000, gt=0)

    # Rate limiting

    requests_per_minute: int = Field(default=80, gt=0)

    tokens_per_minute: int = Field(default=24000, gt=0)

    requests_per_day: int = Field(default=900, gt=0)

    # Retry configuration

    max_retries: int = Field(default=3, ge=0)

    initial_retry_delay: float = Field(default=1.0, gt=0)

    max_retry_delay: float = Field(default=60.0, gt=0)

    # Cache configuration

    cache_path: str = "data/cache/embeddings.db"

    cache_version: int = Field(default=1, ge=1)

    # Quota accounting

    quota_per_input: bool = True

    @model_validator(mode="after")
    def validate_configuration(self):

        if self.max_chunk_tokens > self.max_batch_tokens:

            raise ValueError(
                "Chunk token limit exceeds batch token limit"
            )

        if self.max_batch_tokens > self.tokens_per_minute:

            raise ValueError(
                "Batch token limit exceeds TPM"
            )

        if self.initial_retry_delay > self.max_retry_delay:

            raise ValueError(
                "Initial retry delay exceeds maximum delay"
            )

        if (
            self.max_batch_size * self.max_chunk_tokens
            > self.tokens_per_minute
        ):

            raise ValueError(
                "Maximum estimated batch reservation exceeds TPM"
            )

        if (
            self.quota_per_input
            and self.max_batch_size > self.requests_per_minute
        ):

            raise ValueError(
                "Batch size exceeds request budget"
            )

        return self