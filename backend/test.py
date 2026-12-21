from pathlib import Path
import json

# raw_dir = Path("data/raw")

# print(Path.cwd())

# print(raw_dir.exists())

# if raw_dir.exists:
#     for folder in raw_dir.iterdir():
#         print(folder.name)
#         print(folder.is_dir())
#         print(folder / "sources.json")
#         print((folder / "sources.json").exists())


# dataset_dir = Path("data/raw/OpsMind_Kubernetes")
# manifest_path = dataset_dir / "sources.json"
# with manifest_path.open("r", encoding="utf-8") as file:
#     manifest = json.load(file)
#     print(manifest[0]["source"])


import logfire
from Ingestion.loaders.loader import load_manifest,load_document
logfire.configure(
    service_name="opsmind-ingestion",
   send_to_logfire=False
)

# raw_dir = Path("data/raw")

# for dataset_dir in raw_dir.iterdir():

#     if dataset_dir.is_dir():

#         manifest = load_manifest(Path("data/raw/unknown_dataset"))

#         print(dataset_dir.name, len(manifest))



import hashlib
dataset_dir = Path("data/raw/OpsMind_Kubernetes")
manifest = load_manifest(dataset_dir)
metadata = manifest[0]

file_path = dataset_dir / metadata['path']

# print(file_path)
# print(file_path.exists())
# print(file_path.is_file())
# print(file_path.name)
# print(file_path.suffix)
# print(file_path.resolve())
# content = file_path.read_text(encoding ="utf-8")
# print(content)
# print(type(content),len(content))
# print(content[:500])

raw_bytes = file_path.read_bytes()
hash_content = hashlib.sha256(raw_bytes).hexdigest()

if hash_content != metadata['sha256']:
    raise ValueError("Document checksum mismatch")

content = raw_bytes.decode("utf-8")
print("Data Integrity is Verified")


# print(type(raw_bytes))
# print(raw_bytes[:100])

# content = raw_bytes.decode("utf-8")

# print(type(content))
# print(content[:100])

print(metadata["sha256"])





# text = "Open Ai is Good"
# text2 = "Open Ai is Good"
# text3 = "Open AI is Good"
# hash_cotent = hashlib.sha256(text.encode("utf-8")).hexdigest()
# hash2 = hashlib.sha256(text2.encode()).hexdigest()
# hash3 = hashlib.sha256(text3.encode()).hexdigest()

# print(hash_cotent == hash2)
# print(hash_cotent==hash3)



raw_dir = Path("data/raw")

for dataset_dir in raw_dir.iterdir():
    if not dataset_dir.is_dir():
        continue
    manifest = load_manifest(dataset_dir)

    for metadata in manifest:
        document = load_document(dataset_dir, metadata)
        print(document["document_id"])
