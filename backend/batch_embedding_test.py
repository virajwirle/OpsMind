import os
import math
import time
import logfire

from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

from Ingestion.loaders.loader import (
    load_document,
    load_manifest
)

from Ingestion.parsers.markdown_parser import parse_markdown

from Ingestion.chunking.markdown_chunker import chunk_document

from Ingestion.embeddings.config import EmbeddingConfig


# ======================================================
# 1. Configuration
# ======================================================

load_dotenv()

logfire.configure(
    send_to_logfire=False,
    console=logfire.ConsoleOptions(verbose=True)
)

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("Gemini API key is missing")

client = genai.Client(api_key=API_KEY)

config = EmbeddingConfig()


# ======================================================
# 2. Prepare test chunks
# ======================================================

def get_test_chunks():

    with logfire.span("Prepare batch test chunks") as span:

        try:

            dataset_dir = Path("data/raw/OpsMind_Docker")

            manifest = load_manifest(dataset_dir)

            document = load_document(
                dataset_dir,
                manifest[0]
            )

            parsed_document = parse_markdown(document)

            chunks = chunk_document(parsed_document)

            if len(chunks) < 7:
                raise ValueError("Insufficient document chunks")

            selected_chunks = [
                chunks[0],
                chunks[5],
                chunks[6]
            ]

            span.set_attribute(
                "selected_chunks", len(selected_chunks)
            )

            print("\nSELECTED CHUNKS")
            print("=" * 60)

            for chunk in selected_chunks:

                print("Chunk ID:", chunk.chunk_id[:12])

                print("Heading:", chunk.heading_path)

                print("Estimated tokens:", chunk.token_count)

                print("-" * 60)

            return selected_chunks

        except Exception as error:

            logfire.error(
                "Failed to prepare batch chunks",
                error_message=str(error)
            )

            raise


# ======================================================
# 3. Validate individual embedding
# ======================================================

def validate_embedding(
    embedding: list[float]) -> None:

    if not isinstance(embedding, list):
        raise TypeError("Embedding must be a list")

    if not embedding:
        raise ValueError("Empty embedding")

    if len(embedding) != config.dimensions:
        raise ValueError("Embedding dimension mismatch")

    if not all(math.isfinite(v) for v in embedding):
        raise ValueError("Invalid embedding values")

    if not any(embedding):
        raise ValueError("Zero vector received")


# ======================================================
# 4. Generate batch embeddings
# ======================================================

def generate_batch_embeddings(
    chunks: list
) -> list[list[float]]:

    with logfire.span(
        "Generate batch embeddings",
        model_name=config.model_name
    ) as span:

        try:

            if not chunks:
                raise ValueError("Batch cannot be empty")

            if len(chunks) > config.max_batch_size:
                raise ValueError("Batch size exceeded")

            if any(
                not chunk.embedding_text.strip()
                for chunk in chunks
            ):
                raise ValueError("Empty chunk content")

            total_tokens = sum(
                chunk.token_count
                for chunk in chunks
            )

            if total_tokens > config.max_batch_tokens:
                raise ValueError("Batch token budget exceeded")

            span.set_attribute(
                "batch_size", len(chunks)
            )

            span.set_attribute(
                "estimated_tokens", total_tokens
            )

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

            print("\nBATCH INFORMATION")
            print("=" * 60)

            print("Input chunks:", len(chunks))
            print("Content objects:", len(contents))
            print("Estimated total tokens:", total_tokens)

            start_time = time.perf_counter()

            response = client.models.embed_content(
                model=config.model_name,
                contents=contents,
                config=types.EmbedContentConfig(
                    output_dimensionality=config.dimensions
                )
            )

            elapsed_time = time.perf_counter() - start_time

            if not response.embeddings:
                raise ValueError("No embeddings returned")

            if len(response.embeddings) != len(chunks):
                raise ValueError(
                    f"Expected {len(chunks)} embeddings, "
                    f"received {len(response.embeddings)}"
                )

            embeddings = []

            for result in response.embeddings:

                embedding = result.values

                validate_embedding(embedding)

                embeddings.append(embedding)

            span.set_attribute(
                "returned_embeddings", len(embeddings)
            )

            span.set_attribute(
                "latency_ms", elapsed_time * 1000
            )

            print("\nBATCH RESPONSE")
            print("=" * 60)

            print("Returned embeddings:", len(embeddings))

            print(
                "Total latency:",
                round(elapsed_time * 1000, 2),
                "ms"
            )

            print(
                "Average latency per chunk:",
                round(
                    elapsed_time * 1000 / len(chunks),
                    2
                ),
                "ms"
            )

            return embeddings

        except errors.APIError as error:

            span.set_attribute("error_code", error.code)

            logfire.error(
                "Gemini batch embedding failed",
                error_code=error.code
            )

            raise

        except Exception as error:

            logfire.error(
                "Batch embedding failed",
                error_type=type(error).__name__,
                error_message=str(error)
            )

            raise


# ======================================================
# 5. Verify batch results
# ======================================================

def verify_batch_results(chunks, embeddings):

    with logfire.span("Verify batch results") as span:

        if len(chunks) != len(embeddings):
            raise ValueError("Chunk and embedding count mismatch")

        print("\nINDIVIDUAL EMBEDDING DETAILS")
        print("=" * 60)

        for index, (chunk, embedding) in enumerate(
            zip(chunks, embeddings),
            start=1
        ):

            magnitude = math.sqrt(
                sum(value ** 2 for value in embedding)
            )

            print("Position:", index)

            print("Chunk ID:", chunk.chunk_id[:12])

            print("Heading:", chunk.heading_path)

            print("Dimensions:", len(embedding))

            print("Magnitude:", magnitude)

            print("First 5 values:", embedding[:5])

            print("-" * 60)

        unique_embeddings = len({
            tuple(embedding)
            for embedding in embeddings
        })

        span.set_attribute(
            "unique_embeddings", unique_embeddings
        )

        print("Total embeddings:", len(embeddings))

        print("Unique embeddings:", unique_embeddings)

        if unique_embeddings != len(chunks):
            raise ValueError(
                "Expected distinct vectors for these test chunks"
            )

        print("Batch shape validation successful")


# ======================================================
# 6. Compare against individual embedding
# ======================================================

def verify_individual_embedding(chunk, batch_vector):

    with logfire.span(
        "Compare batch and individual embedding"
    ) as span:

        response = client.models.embed_content(
            model=config.model_name,
            contents=chunk.embedding_text,
            config=types.EmbedContentConfig(
                output_dimensionality=config.dimensions
            )
        )

        if not response.embeddings or len(response.embeddings) != 1:
            raise ValueError("Invalid individual embedding response")

        individual_vector = response.embeddings[0].values

        validate_embedding(individual_vector)

        product = sum(
            a * b
            for a, b in zip(individual_vector, batch_vector)
        )

        magnitude_a = math.sqrt(
            sum(v ** 2 for v in individual_vector)
        )

        magnitude_b = math.sqrt(
            sum(v ** 2 for v in batch_vector)
        )

        similarity = product / (
            magnitude_a * magnitude_b
        )

        span.set_attribute(
            "cosine_similarity", similarity
        )

        print("\nBATCH VS INDIVIDUAL VERIFICATION")
        print("=" * 60)

        print("Individual vector:", individual_vector[:5])

        print("Batch vector:", batch_vector[:5])

        print("Cosine similarity:", similarity)

        if similarity < 0.9999:
            raise ValueError(
                "Batch and individual embedding differ significantly"
            )

        print("Individual embedding verification successful")


# ======================================================
# 7. Execution
# ======================================================

if __name__ == "__main__":

    chunks = get_test_chunks()

    embeddings = generate_batch_embeddings(chunks)

    verify_batch_results(chunks, embeddings)

    verify_individual_embedding(
        chunks[2],
        embeddings[2]
    )