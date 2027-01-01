from fastembed import  SparseTextEmbedding

# models = SparseTextEmbedding.list_supported_models()

# for model in models:
#     print(model["model"])
#     print("-" * 50)


sparse_model = SparseTextEmbedding(
      model_name="Qdrant/bm25")


documents = [
    "Kubernetes",
    "Kubernetes Kubernetes",
    "Kubernetes Kubernetes Kubernetes",
    "Kubernetes Kubernetes Kubernetes Kubernetes Kubernetes"
]

embeddings = list(sparse_model.embed(documents))

for document, embedding in zip(documents, embeddings):

    print("Document:", document)

    print("Indices:", embedding.indices)

    print("Values:", embedding.values)

    print("Dimensions:", len(embedding.indices))

    print("-" * 60)