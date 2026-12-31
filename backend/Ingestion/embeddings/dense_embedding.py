import time
import logfire

from google import genai
from google.genai import types, errors
from pydantic import ValidationError

from Ingestion.schemas.chunk import DocumentChunk
from Ingestion.schemas.embedding import EmbeddedChunk
from Ingestion.embeddings.config import EmbeddingConfig
from Ingestion.embeddings.batch_processor import create_batches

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
                start_time = time.pref_counter()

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
                              config: EmbeddingConfig) -> list[EmbeddedChunk]:
    with logfire.span("Generate dense embeddings",total_chunks=len(chunks),
                      model_name=config.model_name) as span:
        try:
            if not chunks:
                return []
            
            batches = create_batches(chunks,config)

            span.set_attribute("total_batches", len(batches))

            all_embedded_chunks: list[EmbeddedChunk] = []

            for index, batch in enumerate(batches, start=1):
                with logfire.span("Process embedding batch",
                    batch_number=index,
                    batch_size=len(batch)
                ):
                    embedded_chunks = generate_batch_embeddings(
                        chunks = batch,
                        client=client,
                        config=config
                    )

                    all_embedded_chunks.extend(embedded_chunks)

            if len(all_embedded_chunks) != len(chunks):
                raise ValueError("Total Embedding Count Mismatch")

            span.set_attribute("Total_embeddings",len(all_embedded_chunks))

            return all_embedded_chunks

        except Exception as error:
            logfire.error(
                "Dense embedding pipeline failed",
                error_type=type(error).__name__
            )
            raise


