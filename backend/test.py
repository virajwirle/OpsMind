# from pathlib import Path
# import json

# # raw_dir = Path("data/raw")

# # print(Path.cwd())

# # print(raw_dir.exists())

# # if raw_dir.exists:
# #     for folder in raw_dir.iterdir():
# #         print(folder.name)
# #         print(folder.is_dir())
# #         print(folder / "sources.json")
# #         print((folder / "sources.json").exists())


# # dataset_dir = Path("data/raw/OpsMind_Kubernetes")
# # manifest_path = dataset_dir / "sources.json"
# # with manifest_path.open("r", encoding="utf-8") as file:
# #     manifest = json.load(file)
# #     print(manifest[0]["source"])


# import logfire
# from Ingestion.loaders.loader import load_manifest,load_document
# logfire.configure(
#     service_name="opsmind-ingestion",
#    send_to_logfire=False
# )

# # raw_dir = Path("data/raw")

# # for dataset_dir in raw_dir.iterdir():

# #     if dataset_dir.is_dir():

# #         manifest = load_manifest(Path("data/raw/unknown_dataset"))

# #         print(dataset_dir.name, len(manifest))



# import hashlib
# dataset_dir = Path("data/raw/OpsMind_Kubernetes")
# manifest = load_manifest(dataset_dir)
# metadata = manifest[0]

# file_path = dataset_dir / metadata['path']

# # print(file_path)
# # print(file_path.exists())
# # print(file_path.is_file())
# # print(file_path.name)
# # print(file_path.suffix)
# # print(file_path.resolve())
# # content = file_path.read_text(encoding ="utf-8")
# # print(content)
# # print(type(content),len(content))
# # print(content[:500])

# raw_bytes = file_path.read_bytes()
# hash_content = hashlib.sha256(raw_bytes).hexdigest()

# if hash_content != metadata['sha256']:
#     raise ValueError("Document checksum mismatch")

# content = raw_bytes.decode("utf-8")
# print("Data Integrity is Verified")


# # print(type(raw_bytes))
# # print(raw_bytes[:100])

# # content = raw_bytes.decode("utf-8")

# # print(type(content))
# # print(content[:100])

# print(metadata["sha256"])





# # text = "Open Ai is Good"
# # text2 = "Open Ai is Good"
# # text3 = "Open AI is Good"
# # hash_cotent = hashlib.sha256(text.encode("utf-8")).hexdigest()
# # hash2 = hashlib.sha256(text2.encode()).hexdigest()
# # hash3 = hashlib.sha256(text3.encode()).hexdigest()

# # print(hash_cotent == hash2)
# # print(hash_cotent==hash3)



# raw_dir = Path("data/raw")

# for dataset_dir in raw_dir.iterdir():
#     if not dataset_dir.is_dir():
#         continue
#     manifest = load_manifest(dataset_dir)

#     for metadata in manifest:
#         document = load_document(dataset_dir, metadata)
#         print(document["document_id"])



from pydantic import BaseModel,ConfigDict,Field

# class checkInput(BaseModel):
#     model_config = ConfigDict(extra="ignore") 
#     document_id: str
#     content: str

# data = {
# "document_id": "docker-001",
# "content": "Docker installation guide",
# "url":"fshfhhfdhffffj"
# }


#Pydantic provides a convenient method called model_validate() that accepts a dictionary, 
# validates its values and creates a model instance.
# document = checkInput.model_validate(data)

# print(document.model_dump()) 
#the original dictionary remains unchanged. 
#Pydantic creates a validated model instance from it.
# print(type(document))
# print(document.document_id)
# print(document.content)

# print(type(data))
# print(type(document))

# print(document.document_id)
# print(document.content)

# import logfire
# from pydantic import BaseModel, Field , ConfigDict
# from Ingestion.loaders.loader import load_manifest
# from pathlib import Path
# logfire.configure(
#     service_name="opsmind-ingestion",
#     send_to_logfire=False
# )
# class RawDocument(BaseModel):

#     document_id: str = Field(min_length=1)

#     content_hash: str = Field(
#         pattern=r"^[a-f0-9]{64}$"
#     )

# dataset_dir = Path("data/raw/OpsMind_Kubernetes")

# maniest = load_manifest(dataset_dir)
# metadata = maniest[0]
# document = RawDocument(
#     document_id=metadata["id"],
#     content_hash=metadata["sha256"]
# )
# print(document)

# def greet():
#     print("Hello Viraj")


# def execute_function(func):
#     print("Execution started")

#     func

#     print("Execution completed")


# execute_function(greet())

# def load_excution(fun):
#     def inner():
#         print("Hii")
#         fun()
#         print("njfn")

#     return inner

# @load_excution
# def greet():
#     print("greet")


# greet()


# class document:
#     def __init__(self, title):
#         self.title = title

#     def display_title(self):
#         print(self.title)

# doc1 = document("Title")
# doc2 = document("Docker")

# doc1.display_title()
# doc2.display_title()


class document:
    supported_extension = [".md", ".json", ".html", ".h"]
    @classmethod
    def is_supported(cls ,extension):
        print(cls)
        print(extension)
        print(cls.supported_extension)
        return  extension in cls.supported_extension

doc = document.is_supported
print(doc.__self__)
print(doc.__func__)


def validator(value :str)-> str:

    if not value.strip():
        raise ValueError("Document ID cannot be blank")

    return value

print(validator("hhhhfkkk"))
print(validator("      "))
