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
import json
import numpy as np

embedding = [
    0.04894369,
    -0.028033623,
    0.03270556,
    -0.015916469,
    -0.016532024
]

json_embedding = json.dumps(embedding)

binary_embedding = np.asarray(
    embedding,
    dtype=np.float32
).tobytes()

json_size = len(json_embedding.encode("utf-8"))

binary_size = len(binary_embedding)

reduction = (
    (json_size - binary_size) / json_size
) * 100

print("JSON size:", json_size)

print("Binary size:", binary_size)

print("Storage reduction:", round(reduction, 2), "%")