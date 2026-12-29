# tokens = [100, 200, 300, 400, 150, 250, 350]

# max_batch_size = 3

# max_batch_tokens = 600

# batches = []

# current_batch = []

# current_tokens = 0


# for token in tokens:
#     if token < 0:
#         print("token cant be negative")

#     if (len(current_batch) > max_batch_size or current_tokens +  token> max_batch_tokens ):
#         batches.append(current_batch)
#         current_batch = []

#         current_tokens = 0

    
#     current_batch.append(token)
#     current_tokens += token


# if current_batch:

#     batches.append(current_batch)


# print(batches)
        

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
from Ingestion.chunking.markdown_chunker import chunk_document
from Ingestion.parsers.markdown_parser import parse_markdown
from Ingestion.embeddings.config import EmbeddingConfig
from Ingestion.schemas.chunk import DocumentChunk


config = EmbeddingConfig()

dataset_dir = Path("data/raw/OpsMind_Docker")

manifest = load_manifest(dataset_dir)

document = load_document(
    dataset_dir,
    manifest[0]
)

parsed_document = parse_markdown(document)

chunks = chunk_document(parsed_document)

print("Total chunks:", len(chunks))

for index, chunk in enumerate(chunks ,start=1):
    print(f"chunk {index}:{chunk.token_count} token")

total_tokens = sum(chunk.token_count for chunk in chunks)
print("Total estimated tokens:", total_tokens)


batches: list[list[DocumentChunk]] =[]
current_batch :list[DocumentChunk] =[]
current_tokens:int =0

for chunk in chunks:
    if not chunk.embedding_text.strip():
        raise ValueError("Chunk content cannot be empty")

    if chunk.token_count <= 0:
        raise ValueError("Token can't be 0 or Empty")

    if chunk.token_count > config.max_chunk_tokens:
        raise ValueError("Chunk exceeds maximum token limit")

    exceed_batch_size = ( len(current_batch)+1 > config.max_batch_size)

    exceed_token_budget = (current_tokens + chunk.token_count > config.max_batch_tokens)

    if exceed_batch_size or exceed_token_budget:
        batches.append(current_batch)

        current_batch = []

        current_tokens = 0

    current_batch.append(chunk)

    current_tokens += chunk.token_count

if current_batch:
        batches.append(current_batch)


for index, batch in enumerate(batches, start=1):

    batch_tokens = sum(
        chunk.token_count for chunk in batch
    )

    print("Batch:", index)

    print("Total chunks:", len(batch))

    print("Total tokens:", batch_tokens)

    print(
        "Individual token counts:",
        [chunk.token_count for chunk in batch]
    )

    print("-" * 60)

processed_chunks = sum(
    len(batch) for batch in batches
)

print("Original chunks:", len(chunks))

print("Processed chunks:", processed_chunks)

print("Total batches:", len(batches))

print("All chunks counted:", len(chunks) == processed_chunks)


original_ids = [
    chunk.chunk_id for chunk in chunks
]

batched_ids = [
    chunk.chunk_id
    for batch in batches
    for chunk in batch
]

print("Order preserved:", original_ids == batched_ids)