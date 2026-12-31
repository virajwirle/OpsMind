# import logfire

# from Ingestion.embeddings.config import EmbeddingConfig

# from Ingestion.embeddings.embedding_cache import (
#     generate_cache_key
# )


# logfire.configure(
#     send_to_logfire=False,
#     console=logfire.ConsoleOptions(verbose=True)
# )


# config = EmbeddingConfig()

# text = "Docker --no-cache disables build caching"


# # Same input and configuration

# key_1 = generate_cache_key(text, config)

# key_2 = generate_cache_key(text, config)


# # Different content

# key_3 = generate_cache_key(
#     "Docker --pull downloads a fresh base image",
#     config
# )


# # Different dimensions

# key_4 = generate_cache_key(
#     text,
#     EmbeddingConfig(dimensions=1536)
# )


# # Different cache version

# key_5 = generate_cache_key(
#     text,
#     EmbeddingConfig(cache_version=2)
# )


# # Different batch size

# key_6 = generate_cache_key(
#     text,
#     EmbeddingConfig(max_batch_size=20)
# )


# print("Cache key:", key_1)

# print("Key length:", len(key_1))

# print("Same input:", key_1 == key_2)

# print("Different content:", key_1 != key_3)

# print("Different dimensions:", key_1 != key_4)

# print("Different version:", key_1 != key_5)

# print("Batch size independent:", key_1 == key_6)
# import json
# import numpy as np

# embedding = [
#     0.04894369,
#     -0.028033623,
#     0.03270556,
#     -0.015916469,
#     -0.016532024
# ]

# json_embedding = json.dumps(embedding)

# binary_embedding = np.asarray(
#     embedding,
#     dtype=np.float32
# ).tobytes()

# json_size = len(json_embedding.encode("utf-8"))

# binary_size = len(binary_embedding)

# reduction = (
#     (json_size - binary_size) / json_size
# ) * 100

# print("JSON size:", json_size)

# print("Binary size:", binary_size)

# print("Storage reduction:", round(reduction, 2), "%")


# array = np.asarray(
#     embedding,
#     dtype=np.float32
# )
# print(array.ndim)

# import numpy as np
# import logfire

# from Ingestion.embeddings.embedding_cache import (
#     serialize_embedding,
#     deserialize_embedding
# )

# logfire.configure(
#     send_to_logfire=False,
#     console=logfire.ConsoleOptions(verbose=True)
# )

# rng = np.random.default_rng(42)

# embedding = rng.uniform(
#     -0.1,
#     0.1,
#     size=768
# ).tolist()

# binary_data = serialize_embedding(embedding)

# restored = deserialize_embedding(
#     binary_data,
#     dimensions=768
# )

# print("Original dimensions:", len(embedding))

# print("Binary size:", len(binary_data))

# print("Restored dimensions:", len(restored))

# print(
#     "Values preserved:",
#     np.allclose(embedding, restored)
# )

# print(
#     "Maximum difference:",
#     np.max(
#         np.abs(
#             np.asarray(embedding)
#             - np.asarray(restored)
#         )
#     )
# )


# import sqlite3
# import logfire

# from pathlib import Path
# from contextlib import closing

# from Ingestion.embeddings.config import EmbeddingConfig

# from Ingestion.embeddings.embedding_cache import (
#     initialize_cache
# )


# logfire.configure(
#     send_to_logfire=False,
#     console=logfire.ConsoleOptions(verbose=True)
# )


# config = EmbeddingConfig()

# initialize_cache(config)

# cache_path = Path(config.cache_path)

# print("Database exists:", cache_path.exists())

# print("Database path:", cache_path)

# print("Database size:", cache_path.stat().st_size)

# print("-" * 60)


# with closing(sqlite3.connect(cache_path)) as connection:

#     tables = connection.execute(
#         """
#         SELECT name
#         FROM sqlite_master
#         WHERE type = 'table'
#         """
#     ).fetchall()

#     print("Available tables:", tables)

#     print("-" * 60)

#     columns = connection.execute(
#         "PRAGMA table_info(embeddings)"
#     ).fetchall()

#     for column in columns:

#         print("Column name:", column[1])

#         print("Data type:", column[2])

#         print("Primary key:", bool(column[5]))

#         print("-" * 30)

#     total_records = connection.execute(
#         "SELECT COUNT(*) FROM embeddings"
#     ).fetchone()[0]

#     print("Total cached embeddings:", total_records)





import sqlite3

from contextlib import closing

records = [
    ("abc123", 768),
    ("def456", 768),
    ("ghi789", 768)
]


with closing(sqlite3.connect(":memory:")) as connection :
    with connection:
        connection.execute("""
            CREATE TABLE embeddings (
                cache_key TEXT PRIMARY KEY,
                dimensions INTEGER NOT NULL
            )
        """)

        connection.executemany("""
            INSERT INTO embeddings (
                cache_key,
                dimensions
            )
            VALUES (?, ?)
        """, records)

    results = connection.execute(
        "SELECT * FROM embeddings ORDER BY cache_key"
    ).fetchall()

    print(results)


    

