# # chunks = [
# #     "Docker build",
# #     "Kubernetes deployment",
# #     "Prometheus alerts"
# # ]
# # embeddings = [
# #     [0.1, 0.2, 0.3],
# #     [0.4, 0.5, 0.6],
# #     [0.7, 0.8, 0.9]
# # ]

# # embedded_chunks =[]

# # if (len(chunks) != len(embeddings)):
# #     raise ValueError("Chunks and Embedding count mismatch")

# # for chunk , embedding in zip(chunks , embeddings):

# #     record = {
# #         "chunk": chunk,
# #         "dense_vector": embedding,
# #         "embedding_model": "gemini-embedding-2",
# #         "dimensions": len(embedding)
# #     }

# #     embedded_chunks.append(record)

# # from pprint import pprint

# # pprint(embedded_chunks)


# from Ingestion.schemas.embedding import EmbeddedChunk
# from Ingestion.embeddings.config import EmbeddingConfig
# from pathlib import Path
# from pydantic import ValidationError
# from Ingestion.loaders.loader import load_document , load_manifest
# from Ingestion.chunking.markdown_chunker import chunk_document
# from Ingestion.parsers.markdown_parser import parse_markdown
# from Ingestion.embeddings.config import EmbeddingConfig
# from Ingestion.schemas.chunk import DocumentChunk

# config = EmbeddingConfig()

# dataset_dir = Path("data/raw/OpsMind_Docker")

# manifest = load_manifest(dataset_dir)

# document = load_document(
#     dataset_dir,
#     manifest[0]
# )

# parsed_document = parse_markdown(document)

# chunks = chunk_document(parsed_document)

# chunk = chunks[6]

# dummy_embedding = [0.1] * 768

# embedded_chunk = EmbeddedChunk(
#     chunk=chunk,
#     dense_vector=dummy_embedding,
#     embedding_model=config.model_name,
#     dimensions=config.dimensions
# )


# print("Chunk ID:", embedded_chunk.chunk.chunk_id)

# print("Heading:", embedded_chunk.chunk.heading_path)

# print("Model:", embedded_chunk.embedding_model)

# print("Dimensions:", embedded_chunk.dimensions)

# print("Start line:", embedded_chunk.chunk.start_line)

# print("End line:", embedded_chunk.chunk.end_line)

# print("Vector length:", len(embedded_chunk.dense_vector))


# invalid_embeddings = {

#     "Empty vector": [],

#     "Zero vector": [0.0] * 768,

#     "Wrong dimensions": [0.1] * 100,

#     "NaN values": [float("nan")] * 768,

#     "Infinity values": [float("inf")] * 768
# }


# for test_name, vector in invalid_embeddings.items():

#     try:

#         embedded_chunk = EmbeddedChunk(
#             chunk=chunk,
#             dense_vector=vector,
#             embedding_model=config.model_name,
#             dimensions=config.dimensions
#         )

#         print(test_name, "FAILED: Invalid input accepted")

#     except ValidationError as error:

#         print("Test:", test_name)

#         print("Error:", error.errors()[0]["msg"])

#         print("-" * 50)



