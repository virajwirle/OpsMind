# import logfire

# from pathlib import Path
# from collections import Counter

# from Ingestion.loaders.loader import load_documents


# logfire.configure(
#     service_name="opsmind-ingestion",
#     send_to_logfire=False
# )


# raw_dir = Path("data/raw")

# dataset_counts = Counter()
# file_counts = Counter()

# document_ids = set()

# total_documents = 0


# with logfire.span("Document loader integration test") as span:

#     for document in load_documents(raw_dir):

#         # Validate document content
#         assert document["content"].strip()

#         # Validate citation metadata
#         assert document["source_url"]

#         # Validate content hash
#         assert len(document["content_hash"]) == 64

#         # Check duplicate document IDs
#         assert document["document_id"] not in document_ids

#         document_ids.add(document["document_id"])

#         # Collect statistics
#         dataset_counts[document["dataset"]] += 1
#         file_counts[document["file_type"]] += 1

#         total_documents += 1

#     span.set_attribute("total_documents", total_documents)


# print("Dataset counts:", dataset_counts)
# print("File counts:", file_counts)
# print("Total documents:", total_documents)
# print("Unique documents:", len(document_ids))


# assert total_documents == 185

# assert dataset_counts == {
#     "OpsMind_Kubernetes": 78,
#     "OpsMind_Docker": 49,
#     "OpsMind_Prometheus": 58
# }

# assert file_counts == {
#     ".md": 173,
#     ".json": 10,
#     ".html": 1,
#     ".h": 1
# }

# print("All loader tests passed!")

from pathlib import Path
from collections import Counter

import logfire

from Ingestion.loaders.loader import load_documents
from Ingestion.schemas.document import RawDocuments


logfire.configure(
    service_name="opsmind-ingestion",
    send_to_logfire=False
)


raw_dir = Path("data/raw")

dataset_counts = Counter()
file_counts = Counter()

document_ids = set()

total_documents = 0


with logfire.span("Pydantic document validation test") as span:

    for document in load_documents(raw_dir):

        assert isinstance(document, RawDocuments)

        assert document.document_id not in document_ids

        document_ids.add(document.document_id)

        dataset_counts[document.dataset] += 1

        file_counts[document.file_type] += 1

        total_documents += 1

    span.set_attribute("total_documents", total_documents)


print("Dataset counts:", dataset_counts)
print("File counts:", file_counts)
print("Total documents:", total_documents)
print("Unique documents:", len(document_ids))


assert total_documents == 185

assert dataset_counts == {
    "OpsMind_Kubernetes": 78,
    "OpsMind_Docker": 49,
    "OpsMind_Prometheus": 58
}

assert file_counts == {
    ".md": 173,
    ".json": 10,
    ".html": 1,
    ".h": 1
}

print("All Pydantic integration tests passed!")

content = document.content
lines = content.splitlines()

print(type(lines))
print(len(lines))

for line in lines[:30]:
    print(repr(line))


for line in lines:
    if line.startswith("#"):
        print(line)