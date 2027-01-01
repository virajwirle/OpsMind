import os
import time
import sqlite3
import logfire

import numpy as np

from pathlib import Path
from contextlib import closing
from dotenv import load_dotenv

from google import genai
from google.genai import types

from Ingestion.loaders.loader import (
    load_document,
    load_manifest
)

from Ingestion.parsers.markdown_parser import (
    parse_markdown
)

from Ingestion.chunking.markdown_chunker import (
    chunk_document
)

from Ingestion.embeddings.config import (
    EmbeddingConfig
)

from Ingestion.embeddings.embedding_cache import (
    initialize_cache
)

from Ingestion.embeddings.rate_limiter import (
    EmbeddingRateLimiter,
    DailyQuotaExceededError
)

from Ingestion.embeddings.dense_embedding import (
    generate_dense_embeddings
)


load_dotenv()


logfire.configure(
    send_to_logfire=False,
    console=logfire.ConsoleOptions(verbose=True)
)


def main():

    config = EmbeddingConfig()

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:

        raise ValueError(
            "Gemini API key is missing"
        )

    initialize_cache(config)

    rate_limiter = EmbeddingRateLimiter(config)

    # Load Docker document

    dataset_dir = Path("data/raw/OpsMind_Docker")

    manifest = load_manifest(dataset_dir)

    document = load_document(
        dataset_dir,
        manifest[0]
    )

    parsed_document = parse_markdown(document)

    chunks = chunk_document(parsed_document)

    print("Total chunks:", len(chunks))

    # Start with 10 real chunks

    selected_chunks = chunks[:10]

    # Disable SDK-level retries because our own
    # retry manager handles retry attempts.

    http_options = types.HttpOptions(
        timeout=60000,
        retry_options=types.HttpRetryOptions(
            attempts=1
        )
    )

    with genai.Client(
        api_key=api_key,
        http_options=http_options
    ) as client:

        try:

            # --------------------------------------
            # First execution
            # --------------------------------------

            print("\\nFIRST EXECUTION")
            print("=" * 60)

            start_time = time.perf_counter()

            first_result = generate_dense_embeddings(
                chunks=selected_chunks,
                client=client,
                config=config,
                rate_limiter=rate_limiter
            )

            first_latency = (
                time.perf_counter() - start_time
            ) * 1000

            print("Embeddings:", len(first_result))

            print(
                "First execution latency:",
                round(first_latency, 2),
                "ms"
            )

            # --------------------------------------
            # Second execution
            # --------------------------------------

            print("\\nSECOND EXECUTION")
            print("=" * 60)

            start_time = time.perf_counter()

            second_result = generate_dense_embeddings(
                chunks=selected_chunks,
                client=client,
                config=config,
                rate_limiter=rate_limiter
            )

            second_latency = (
                time.perf_counter() - start_time
            ) * 1000

            print("Embeddings:", len(second_result))

            print(
                "Second execution latency:",
                round(second_latency, 2),
                "ms"
            )

            # --------------------------------------
            # Validate cached vectors
            # --------------------------------------

            vectors_match = all(

                np.allclose(
                    first.dense_vector,
                    second.dense_vector
                )

                for first, second in zip(
                    first_result,
                    second_result,
                    strict=True
                )
            )

            original_ids = [
                chunk.chunk_id
                for chunk in selected_chunks
            ]

            restored_ids = [
                item.chunk.chunk_id
                for item in second_result
            ]

            print("\\nVERIFICATION")
            print("=" * 60)

            print("Vectors preserved:", vectors_match)

            print(
                "Original order preserved:",
                original_ids == restored_ids
            )

            print(
                "All dimensions valid:",
                all(
                    len(item.dense_vector)
                    == config.dimensions
                    for item in second_result
                )
            )

            if first_latency > 0:

                improvement = (
                    (first_latency - second_latency)
                    / first_latency
                ) * 100

                print(
                    "Observed latency reduction:",
                    round(improvement, 2),
                    "%"
                )

            # --------------------------------------
            # Inspect persistent SQLite database
            # --------------------------------------

            with closing(
                sqlite3.connect(config.cache_path)
            ) as connection:

                total_records = connection.execute(
                    """
                    SELECT COUNT(*)
                    FROM embeddings
                    """
                ).fetchone()[0]

                total_bytes = connection.execute(
                    """
                    SELECT COALESCE(
                        SUM(length(embedding)), 0
                    )
                    FROM embeddings
                    """
                ).fetchone()[0]

                usage = connection.execute(
                    """
                    SELECT
                        COALESCE(SUM(request_units), 0),
                        COALESCE(SUM(token_count), 0)
                    FROM embedding_usage
                    """
                ).fetchone()

                print("\\nCACHE INFORMATION")
                print("=" * 60)

                print(
                    "Cached embeddings:",
                    total_records
                )

                print(
                    "Raw embedding storage:",
                    total_bytes,
                    "bytes"
                )

                print(
                    "Recorded request units:",
                    usage[0]
                )

                print(
                    "Recorded token reservations:",
                    usage[1]
                )

        except DailyQuotaExceededError as error:

            print("Ingestion paused:", error)

            print(
                "Previously generated embeddings "
                "are preserved in SQLite."
            )


if __name__ == "__main__":

    main()