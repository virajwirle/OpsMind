import json
import hashlib
import logfire

from Ingestion.embeddings.config import EmbeddingConfig
import numpy as np
import sqlite3
from Ingestion.schemas.embedding  import EmbeddedChunk
from pathlib import Path
from contextlib import closing

EMBEDDING_DTYPE = np.dtype("<f4")
config = EmbeddingConfig

def generate_cache_key(text: str,config: EmbeddingConfig) -> str:
    """Generate a deterministic embedding cache identifier."""
    with logfire.span("Generate embedding cache key",
                      model_name =config.model_name,
                      dimensons = config.dimensions,
                      cache_version=config.cache_version) as span:
        try:
            # Validating input
            if not isinstance(text , str):
                raise TypeError("text must be String")

            if not text.strip():
                raise ValueError("text can't be Empty")

            # Prepare cache identity
            payload = {
                "text": text,
                "model_name": config.model_name,
                "dimensions": config.dimensions,
                "version": config.cache_version
            }

            # Deterministic serialization
            serialized_payload = json.dumps(
                payload,
                sort_keys=True,
                ensure_ascii=False,
                separators=(",", ":")
            )

            # Encode Payload
            encoded_payload = serialized_payload.encode("utf-8")

            #Generate cache identifier
            cache_key = hashlib.sha256(encoded_payload).hexdigest()

            # record tracing Attributes
            span.set_attribute("Length of Texts",len(text))

            span.set_attribute("cache_key_prefix", cache_key[:12])

            return cache_key

        except Exception as error:
            logfire.error(
                "Embedding cache key generation failed",
                error_type=type(error).__name__,
                error_message=str(error)
            )
            raise


def serialize_embedding(embedding: list[float]) -> bytes:
    with logfire.span("Serializing Embedding") as span:
        try :
            if not isinstance(embedding , list):
                raise TypeError("Embedding should be type of list")

            if not embedding:
                raise ValueError("Embedding cant be empty")

            embedding_array =  np.asarray(
                embedding,
                dtype = EMBEDDING_DTYPE 
            )

            if embedding_array.ndim != 1:
                raise ValueError("Array dimension should one")

            if not np.isfinite(embedding_array).all():
                raise ValueError("Embedding contains NaN or infinity")

            if not np.any(embedding_array):
                raise ValueError("Embedding cannot be a zero vector")

            binary_embedding = embedding_array.tobytes()

            span.set_attribute("dimensions",embedding_array.size)
            span.set_attribute("binary_size_bytes",len(binary_embedding))

            return binary_embedding


        except Exception as error:
            logfire.error(
                "Embedding serialization failed",
                error_type=type(error).__name__,
                error_message=str(error)
            )
            raise


def deserialize_embedding(binary_data: bytes,dimensions: int) -> list[float]:
    """Deserializing Embeddings"""
    with logfire.span("Deserializing Embeddings") as span:
        try:
            if not isinstance(binary_data,bytes):
                raise TypeError(f"Binary must be byte")
            
            if not binary_data:
                raise ValueError("Binary data cannot be empty")

            if type(dimensions) is not int:
                raise TypeError("Dimensions must be an integer")

            if dimensions <= 0:
                raise ValueError("Dimensions must be positive")

            expected_bytes = dimensions * EMBEDDING_DTYPE.itemsize

            if len(binary_data) != expected_bytes:
                raise ValueError(
                    f"Expected {expected_bytes} bytes, "
                    f"received {len(binary_data)} bytes"
                )

            embedding_array = np.frombuffer(
                binary_data,
                dtype=EMBEDDING_DTYPE)
            if not np.isfinite(embedding_array).all():
                raise ValueError(
                    "Cached embedding contains NaN or infinity"
                )

            if not np.any(embedding_array):
                raise ValueError(
                    "Cached embedding cannot be a zero vector"
                )

            embedding = embedding_array.tolist()


            span.set_attribute(
            "dimensions", dimensions
            )

            span.set_attribute(
                "binary_size_bytes", len(binary_data)
            )

            return embedding

        except Exception as error:
            logfire.error(
                "Embedding deserialization failed",
                error_type=type(error).__name__,
                error_message=str(error)
            )
            raise

def initialize_cache(config: EmbeddingConfig) -> None:
    """Initialize the SQLite embedding cache."""
    with logfire.span("Initialize embedding cache",cache_path=config.cache_path) as span:
        try:
            # Prepare database path
            cache_path = Path(config.cache_path)
            # Create missing directories
            cache_path.parent.mkdir(
                parents=True,
                exist_ok=True
            )
            # Open database connection
            with closing(sqlite3.connect(cache_path)) as connection:
                with connection:
                    # Create embedding table
                    connection.execute("""
                        CREATE TABLE IF NOT EXISTS embeddings (

                            cache_key TEXT PRIMARY KEY NOT NULL,

                            model_name TEXT NOT NULL,

                            dimensions INTEGER NOT NULL
                                CHECK (dimensions > 0),

                            token_count INTEGER NOT NULL
                                CHECK (token_count > 0),

                            count_method TEXT NOT NULL
                                CHECK (
                                    count_method IN (
                                        'estimate',
                                        'gemini'
                                    )
                                ),

                            embedding BLOB NOT NULL,

                            cache_version INTEGER NOT NULL
                                CHECK (cache_version >= 1),

                            created_at TEXT NOT NULL
                                DEFAULT CURRENT_TIMESTAMP,

                            CHECK (
                                length(embedding) = dimensions * 4
                            )
                        )

                    """)

            # Record successful initialization

            span.set_attribute(
                "cache_initialized", True
            )

            span.set_attribute(
                "database_size_bytes",
                cache_path.stat().st_size
            )

        except sqlite3.Error as error:

            logfire.error(
                "SQLite cache initialization failed",
                error_type=type(error).__name__,
                error_message=str(error)
            )

            raise

        except OSError as error:

            logfire.error(
                "Cache filesystem operation failed",
                error_type=type(error).__name__,
                error_message=str(error)
            )

            raise

UPSERT_EMBEDDINGS_SQL = """

    INSERT INTO embeddings (
        cache_key,
        model_name,
        dimensions,
        token_count,
        count_method,
        embedding,
        cache_version
        )

    VALUES (?, ?, ?, ?, ?, ?, ?)

    ON CONFLICT(cache_key) DO UPDATE SET

        embedding = excluded.embedding,

        model_name = excluded.model_name,

        dimensions = excluded.dimensions,

        cache_version = excluded.cache_version,

        token_count = CASE

            WHEN embeddings.count_method = 'gemini'
                 AND excluded.count_method = 'estimate'

            THEN embeddings.token_count

            ELSE excluded.token_count

        END,

        count_method = CASE

            WHEN embeddings.count_method = 'gemini'
                 AND excluded.count_method = 'estimate'

            THEN embeddings.count_method

            ELSE excluded.count_method

        END

"""


def save_embeddings(
    embedded_chunks: list[EmbeddedChunk],
    config: EmbeddingConfig
) -> None:

    """Persist a batch of dense embeddings into SQLite."""

    with logfire.span(
        "Save embeddings to SQLite",
        model_name=config.model_name,
        cache_version=config.cache_version
    ) as span:

        try:

            # Step 1 — Validate input

            if not isinstance(embedded_chunks, list):
                raise TypeError(
                    "Expected a list of EmbeddedChunk objects"
                )

            if not embedded_chunks:

                span.set_attribute("records_processed", 0)

                return

            span.set_attribute(
                "batch_size", len(embedded_chunks)
            )

            # Step 2 — Prepare database records

            records = []

            total_binary_size = 0

            for item in embedded_chunks:

                if not isinstance(item, EmbeddedChunk):

                    raise TypeError(
                        "Expected EmbeddedChunk object"
                    )

                if item.embedding_model != config.model_name:

                    raise ValueError(
                        "Embedding model mismatch"
                    )

                if item.dimensions != config.dimensions:

                    raise ValueError(
                        "Embedding dimension mismatch"
                    )

                # Generate deterministic cache key

                cache_key = generate_cache_key(
                    text=item.chunk.embedding_text,
                    config=config
                )

                # Convert vector into binary data

                binary_embedding = serialize_embedding(
                    item.dense_vector
                )

                total_binary_size += len(binary_embedding)

                # Prepare SQLite row

                record = (
                    cache_key,
                    item.embedding_model,
                    item.dimensions,
                    item.chunk.token_count,
                    item.chunk.count_method,
                    binary_embedding,
                    config.cache_version
                )

                records.append(record)

            # Step 3 — Open database connection

            cache_path = Path(config.cache_path)

            with closing(
                sqlite3.connect(cache_path)
            ) as connection:

                # Step 4 — Atomic batch insertion

                with connection:

                    connection.executemany(
                        UPSERT_EMBEDDINGS_SQL,
                        records
                    )

            # Step 5 — Record successful operation

            span.set_attribute(
                "records_processed", len(records)
            )

            span.set_attribute(
                "total_binary_size_bytes",
                total_binary_size
            )

        except sqlite3.Error as error:

            logfire.error(
                "SQLite embedding insertion failed",
                error_type=type(error).__name__,
                error_message=str(error)
            )

            raise

        except Exception as error:

            logfire.error(
                "Embedding cache preparation failed",
                error_type=type(error).__name__,
                error_message=str(error)
            )

            raise

def get_cached_embeddings(
    cache_keys: list[str],
    config: EmbeddingConfig
) -> dict[str, tuple[list[float], int, str]]:

    """Retrieve previously generated embeddings from SQLite."""

    with logfire.span(
        "Retrieve cached embeddings"
    ) as span:

        try:

            if not cache_keys:
                return {}

            unique_keys = list(dict.fromkeys(cache_keys))

            cached_embeddings = {}

            span.set_attribute(
                "requested_keys", len(unique_keys)
            )

            with closing(
                sqlite3.connect(config.cache_path)
            ) as connection:

                for start in range(0, len(unique_keys), 400):

                    group = unique_keys[start:start + 400]

                    placeholders = ",".join(
                        "?" for _ in group
                    )

                    query = f"""
                        SELECT
                            cache_key,
                            embedding,
                            token_count,
                            count_method

                        FROM embeddings

                        WHERE cache_key IN ({placeholders})

                        AND model_name = ?
                        AND dimensions = ?
                        AND cache_version = ?
                    """

                    parameters = (
                        *group,
                        config.model_name,
                        config.dimensions,
                        config.cache_version
                    )

                    rows = connection.execute(
                        query,
                        parameters
                    ).fetchall()

                    for row in rows:

                        (
                            cache_key,
                            binary_data,
                            token_count,
                            count_method
                        ) = row

                        try:

                            embedding = deserialize_embedding(
                                binary_data,
                                config.dimensions
                            )

                        except (ValueError, TypeError):

                            logfire.warn(
                                "Invalid cached embedding",
                                cache_key_prefix=cache_key[:12]
                            )

                            continue

                        cached_embeddings[cache_key] = (
                            embedding,
                            token_count,
                            count_method
                        )

            span.set_attribute(
                "cache_hits",
                len(cached_embeddings)
            )

            span.set_attribute(
                "cache_misses",
                len(unique_keys) - len(cached_embeddings)
            )

            return cached_embeddings

        except sqlite3.Error as error:

            logfire.error(
                "SQLite cache retrieval failed",
                error_message=str(error)
            )

            raise

        except Exception as error:

            logfire.error(
                "Embedding retrieval failed",
                error_type=type(error).__name__
            )

            raise