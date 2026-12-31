import time
import logfire

from google import genai
from google.genai import types, errors
from pydantic import ValidationError

from Ingestion.schemas.chunk import DocumentChunk
from Ingestion.schemas.embedding import EmbeddedChunk
from Ingestion.embeddings.config import EmbeddingConfig
from Ingestion.embeddings.batch_processor import create_batches
from Ingestion.embeddings.embedding_cache import (
    initialize_cache,
    generate_cache_key,
    get_cached_embeddings,
    save_embeddings
)

from Ingestion.embeddings.rate_limiter import (
    EmbeddingRateLimiter,
    DailyQuotaExceededError
)

from Ingestion.embeddings.retry_manager import (
    execute_with_retry
)

def generate_batch_embeddings(chunks:list[DocumentChunk],client:genai.Client,
                              config:EmbeddingConfig)->list[EmbeddedChunk]:
    """Generate and validate dense embeddings for one batch."""
    with logfire.span("Generate dense batch embeddings",
        model_name=config.model_name,
        dimensions=config.dimensions,
        batch_size=len(chunks)) as span:
        try:
             # Step 1 — Handle empty batch
            if not chunks:
                span.set_attribute("returned_embeddings", 0)
                return []

            # Step 2 — Validate batch size
            if len(chunks) > config.max_batch_size:
                raise ValueError(
                    "Batch exceeds maximum chunk count"
                )
            # Step 3 — Validate individual chunks
            for chunk in chunks:
                if not isinstance(chunk, DocumentChunk):
                    raise TypeError(
                        "Expected DocumentChunk object"
                    )

                if not chunk.embedding_text.strip():
                    raise ValueError(
                        f"Empty embedding text: {chunk.chunk_id}"
                    )

                if not 0 < chunk.token_count <= config.max_chunk_tokens:
                    raise ValueError(
                        f"Invalid token count: {chunk.chunk_id}"
                    )

                if chunk.model_name != config.model_name:
                    raise ValueError(
                        f"Model mismatch: {chunk.chunk_id}"
                    )

                # Step 4 — Validate token budget

                total_tokens = sum(chunk.token_count for chunk in chunks)

                if total_tokens > config.max_batch_tokens:
                    raise ValueError(
                        "Batch exceeds maximum token budget"
                    )
                
                span.set_attribute("total_tokens", total_tokens)

                span.set_attribute("tokens_verified",
                    all(
                        chunk.count_method == "gemini"
                        for chunk in chunks
                    )
                )
                #step-5
                contents = [
                    types.Content(
                        parts=[
                            types.Part.from_text(
                                text=chunk.embedding_text
                            )
                        ]
                    )
                    for chunk in chunks
                ]

                # Step-06 Generate Embeddings
                start_time = time.perf_counter()

                response = client.models.embed_content(
                    model = config.model_name,
                    contents = contents,
                    config = types.EmbedContentConfig(
                        output_dimensionality=config.dimensions
                    )
                )

                latency_ms = (
                time.perf_counter() - start_time
                ) * 1000

                # Step 7 — Record latency
                span.set_attribute(
                    "latency_ms", latency_ms
                )

                span.set_attribute(
                    "average_latency_per_chunk_ms",
                    latency_ms / len(chunks)
                )

                # Step 8 — Validate API response

                if not response.embeddings:
                    raise ValueError(
                        "Gemini returned no embeddings"
                    )

                if len(response.embeddings) != len(chunks):
                    raise ValueError(
                        f"Expected {len(chunks)} embeddings, "
                        f"received {len(response.embeddings)}"
                    )

                # Step 9 — Associate vectors with original chunks
                embedded_chunks:list[EmbeddedChunk] =[] 

                for chunk, result in zip(chunks , response.embeddings, strict = True):
                    embedded_chunk = EmbeddedChunk(
                         chunk=chunk,
                         dense_vector=result.values,
                         embedding_model=config.model_name,
                         dimensions=config.dimensions
                    )

                    embedded_chunks.append(embedded_chunk)
                
                # Step 10 — Record successful processing

                span.set_attribute(
                    "returned_embeddings",
                    len(embedded_chunks)
                )

                return embedded_chunks
            
        except errors.APIError as error:
            span.set_attribute("error_code", error.code)

            logfire.error("Gemini batch embedding request failed",
                error_code=error.code
            )
            raise

        except ValidationError as error:
            logfire.error(
                "Embedding schema validation failed",
                error_count=error.error_count(),
                error_type=type(error).__name__
            )
            raise

        except Exception as error:
            logfire.error(
                "Dense embedding generation failed",
                error_type=type(error).__name__
            )
            raise




def generate_dense_embeddings(chunks: list[DocumentChunk],client: genai.Client,
                              config: EmbeddingConfig,
                              rate_limiter: EmbeddingRateLimiter
                              ) -> list[EmbeddedChunk]:

    """Generate dense embeddings with persistent cache recovery."""
    with logfire.span("Generate dense embeddings",model_name=config.model_name,
        total_chunks=len(chunks)
    ) as span:
        try:
            if not chunks:
                return []

            # ------------------------------------------
            # 1. Initialize persistent cache
            # ------------------------------------------

            initialize_cache(config)

            # ------------------------------------------
            # 2. Generate cache keys
            # ------------------------------------------

            ordered_keys: list[str] = []

            unique_chunks: dict[str, DocumentChunk] = {}

            for chunk in chunks:

                if not isinstance(chunk, DocumentChunk):

                    raise TypeError(
                        "Expected DocumentChunk object"
                    )

                if chunk.model_name != config.model_name:

                    raise ValueError(
                        "Chunk model configuration mismatch"
                    )

                if chunk.count_method not in (
                    "estimate",
                    "gemini"
                ):

                    raise ValueError(
                        "Unsupported production token count method"
                    )

                cache_key = generate_cache_key(
                    text=chunk.embedding_text,
                    config=config
                )

                ordered_keys.append(cache_key)

                # Deduplicate identical embedding inputs.
                # Prefer verified counts when available.

                if (
                    cache_key not in unique_chunks
                    or chunk.count_method == "gemini"
                ):

                    unique_chunks[cache_key] = chunk

            # ------------------------------------------
            # 3. Retrieve cached embeddings
            # ------------------------------------------

            embedding_lookup = get_cached_embeddings(
                cache_keys=list(unique_chunks.keys()),
                config=config
            )

            cache_hits = len(embedding_lookup)

            # ------------------------------------------
            # 4. Identify missing embeddings
            # ------------------------------------------

            missing_chunks = [

                chunk

                for cache_key, chunk in unique_chunks.items()

                if cache_key not in embedding_lookup

            ]

            span.set_attribute(
                "unique_inputs",
                len(unique_chunks)
            )

            span.set_attribute(
                "cache_hits",
                cache_hits
            )

            span.set_attribute(
                "cache_misses",
                len(missing_chunks)
            )

            span.set_attribute(
                "duplicate_inputs",
                len(chunks) - len(unique_chunks)
            )

            span.set_attribute(
                "cache_hit_percentage",
                round(
                    cache_hits / len(unique_chunks) * 100,
                    2
                )
            )

            logfire.info(
                "Embedding cache lookup completed",
                cache_hits=cache_hits,
                cache_misses=len(missing_chunks)
            )

            # ------------------------------------------
            # 5. Batch only uncached chunks
            # ------------------------------------------

            batches = create_batches(
                chunks=missing_chunks,
                config=config
            )

            span.set_attribute(
                "total_batches", len(batches)
            )

            # ------------------------------------------
            # 6. Process individual batches
            # ------------------------------------------

            for index, batch in enumerate(
                batches,
                start=1
            ):

                with logfire.span(
                    "Process uncached embedding batch",
                    batch_number=index,
                    batch_size=len(batch)
                ) as batch_span:

                    # Conservative TPM reservation for
                    # chunks without verified token counts.

                    reserved_tokens = sum(

                        chunk.token_count

                        if chunk.count_method == "gemini"

                        else config.max_chunk_tokens

                        for chunk in batch
                    )

                    request_units = (
                        len(batch)
                        if config.quota_per_input
                        else 1
                    )

                    batch_span.set_attribute(
                        "reserved_tokens",
                        reserved_tokens
                    )

                    batch_span.set_attribute(
                        "request_units",
                        request_units
                    )

                    # Generate with quota checks and retries

                    embedded_batch = execute_with_retry(

                        operation=lambda batch=batch:
                            generate_batch_embeddings(
                                chunks=batch,
                                client=client,
                                config=config
                            ),

                        config=config,

                        rate_limiter=rate_limiter,

                        token_count=reserved_tokens,

                        request_units=request_units
                    )

                    # Validate original chunk mapping

                    original_ids = [
                        chunk.chunk_id
                        for chunk in batch
                    ]

                    embedded_ids = [
                        item.chunk.chunk_id
                        for item in embedded_batch
                    ]

                    if original_ids != embedded_ids:

                        raise ValueError(
                            "Embedding batch order mismatch"
                        )

                    # ----------------------------------
                    # 7. Immediately persist this batch
                    # ----------------------------------

                    save_embeddings(
                        embedded_chunks=embedded_batch,
                        config=config
                    )

                    # ----------------------------------
                    # 8. Update in-memory lookup
                    # ----------------------------------

                    for item in embedded_batch:

                        key = generate_cache_key(
                            item.chunk.embedding_text,
                            config
                        )

                        embedding_lookup[key] = (
                            item.dense_vector,
                            item.chunk.token_count,
                            item.chunk.count_method
                        )

                    batch_span.set_attribute(
                        "saved_embeddings",
                        len(embedded_batch)
                    )

            # ------------------------------------------
            # 9. Restore original chunk order
            # ------------------------------------------

            all_embedded_chunks: list[EmbeddedChunk] = []

            for cache_key, chunk in zip(
                ordered_keys,
                chunks,
                strict=True
            ):

                if cache_key not in embedding_lookup:

                    raise RuntimeError(
                        f"Missing embedding for chunk "
                        f"{chunk.chunk_id}"
                    )

                vector, token_count, count_method = (
                    embedding_lookup[cache_key]
                )

                # Restore previously verified token counts

                if (
                    count_method == "gemini"
                    and chunk.count_method != "gemini"
                ):

                    chunk = chunk.model_copy(
                        update={
                            "token_count": token_count,
                            "count_method": count_method
                        }
                    )

                embedded_chunk = EmbeddedChunk(
                    chunk=chunk,
                    dense_vector=vector,
                    embedding_model=config.model_name,
                    dimensions=config.dimensions
                )

                all_embedded_chunks.append(
                    embedded_chunk
                )

            # ------------------------------------------
            # 10. Final verification
            # ------------------------------------------

            if len(all_embedded_chunks) != len(chunks):

                raise RuntimeError(
                    "Final embedding count mismatch"
                )

            span.set_attribute(
                "total_embeddings",
                len(all_embedded_chunks)
            )

            return all_embedded_chunks

        except DailyQuotaExceededError:

            logfire.warn(
                "Daily quota exhausted. "
                "Completed batches remain cached."
            )

            raise

        except Exception as error:

            logfire.error(
                "Dense embedding pipeline failed",
                error_type=type(error).__name__
            )

            raise