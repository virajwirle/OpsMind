import logfire

from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

from Ingestion.loaders.loader import (
    load_document,
    load_manifest
)
from Ingestion.chunking.markdown_chunker import chunk_document
from Ingestion.parsers.markdown_parser import parse_markdown
from Ingestion.embeddings.config import EmbeddingConfig
from Ingestion.schemas.chunk import DocumentChunk


def create_batches(chunks: list[DocumentChunk],config: EmbeddingConfig) -> list[list[DocumentChunk]]:
    """Creats Batches of Chunks"""
    with logfire.span("Create embedding batches",total_chunks=len(chunks),
                      max_batch_size=config.max_batch_size,
                      max_batch_tokens=config.max_batch_tokens) as span:
        
        try:
            size_boundaries = 0
            token_boundaries = 0
            
            if not chunks:
                span.set_attribute("total_batches", 0)
                return []

            batches: list[list[DocumentChunk]] = []
            current_batch: list[DocumentChunk] = []
            current_tokens = 0
            size_boundaries = 0
            token_boundaries = 0

            for chunk in chunks:
                if not isinstance(chunk ,DocumentChunk):
                    raise TypeError("Expected a DocumentChunk object")

                if not chunk.embedding_text.strip():
                    raise ValueError(f"Empty embedding text: {chunk.chunk_id}" )

                if chunk.token_count <= 0:
                    raise ValueError(f"Invalid token count: {chunk.chunk_id}")

                if chunk.token_count > config.max_chunk_tokens:
                    raise ValueError(f"Chunk exceeds token limit: {chunk.chunk_id}")

                # Calculate batch boundaries

                exceeds_batch_size = (
                    len(current_batch) + 1
                    > config.max_batch_size
                )

                exceeds_token_budget = (
                    current_tokens + chunk.token_count
                    > config.max_batch_tokens
                )

                # Complete current batch

                if exceeds_batch_size or exceeds_token_budget:

                    if exceeds_batch_size:
                        size_boundaries += 1

                    if exceeds_token_budget:
                        token_boundaries += 1

                    batches.append(current_batch)

                    current_batch = []

                    current_tokens = 0

                # Add incoming chunk

                current_batch.append(chunk)

                current_tokens += chunk.token_count

            # Preserve final batch

            if current_batch:
                batches.append(current_batch)

            # Calculate batch statistics
            batch_token_counts = [
                sum(chunk.token_count for chunk in batch)
                for batch in batches
            ]

            # Record tracing attributes
            span.set_attribute(
                "total_batches", len(batches)
            )

            span.set_attribute(
                "total_tokens", sum(batch_token_counts)
            )

            span.set_attribute(
                "largest_batch_size",
                max(len(batch) for batch in batches)
            )

            span.set_attribute(
                "largest_batch_tokens",
                max(batch_token_counts)
            )

            span.set_attribute(
                "size_boundaries", size_boundaries
            )

            span.set_attribute(
                "token_boundaries", token_boundaries
            )

            return batches

        except Exception as error:
            logfire.error(
                "Failed to create embedding batches",
                error_type=type(error).__name__,
                error_message=str(error)
            )
            raise





