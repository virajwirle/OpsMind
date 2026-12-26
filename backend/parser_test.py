# # # from markdown_it import MarkdownIt

# # # parser = MarkdownIt()

# # # content = """
# # # # Kubernetes

# # # ## Pods

# # # A Pod is the smallest deployable unit.
# # # """
# # # tokens = parser.parse(content)

# # # print(type(tokens))
# # # print(len(tokens))

# # # for token in tokens:

# # #     print("Type:", token.type)
# # #     print("Tag:", token.tag)
# # #     print("Content:", repr(token.content))
# # #     print("----------------------")



# # # content = """
# # # # Kubernetes Troubleshooting

# # # ## CrashLoopBackOff

# # # The container repeatedly crashes.

# # # ### Diagnosis

# # # ```bash
# # # # Check previous logs
# # # kubectl logs my-pod --previous
# # # ```
# # # """

# # # tokens = parser.parse(content)

# # # for token in tokens:
# # #     print(token.type , token.tag , repr(token.content))

# # # from markdown_it import MarkdownIt

# # # parser = MarkdownIt()

# # # content = """
# # # ## Kubernetes Deployment

# # # ```yaml
# # # apiVersion: apps/v1
# # # kind: Deployment
# # # ```

# # # ## Check Pods

# # # ```bash
# # # kubectl get pods
# # # ```
# # # """

# # # tokens = parser.parse(content)

# # # for token in tokens:
# # #     if token.type == "fence":

# # #         print(token.type)
# # #         print(token.tag)
# # #         print(token.content)


# from pathlib import Path
# from Ingestion.loaders.loader import load_manifest , load_document
# from markdown_it import MarkdownIt
# import yaml

# parser = MarkdownIt()

# dataset_dir = Path("data/raw/OpsMind_Docker")

# manifest = load_manifest(dataset_dir)

# metadata = load_document(dataset_dir , manifest[0])

# # parser = MarkdownIt()

# # tokens = parser.parse(metadata.content)

# # for token in tokens[:25]:
# #     print("Type:", token.type)
# #     print("Tag:", token.tag)
# #     print("Info:", token.info)
# #     print("Map:", token.map)
# #     print("Level:", token.level)
# #     print("Content:", repr(token.content[:100]))
# #     print("-----------------------")


# # content = metadata.content

# # lines = content.splitlines()

# # for index, line in enumerate(lines[:30]):
# #     print(index, repr(line))




# lines =  metadata.content.splitlines(keepends=True)
# closing_index = None
# if lines and lines[0].rstrip("\r\n") == "---":
#     for index, line in enumerate(lines[1:],start=1):
#         if line.rstrip("\r\n") =="---":
#             closing_index = index
#             print(closing_index)
#             break

# if closing_index is not None:
#     front_matter_text = "".join(lines[1:closing_index])

#     markdown_text = "".join(lines[closing_index + 1:])

#     print(front_matter_text)
#     print(markdown_text[:300])

#front_matter_metadata# f = yaml.safe_load(front_matter_text)
# print(type(front_matter_metadata))

# for key, value in front_matter_metadata.items():
#     print("Key:", key)
#     print("Value:", value)
#     print("Type:", type(value))
#     print("---------------------")
#     print(front_matter_metadata["title"])

# print(front_matter_metadata["weight"])

# print(front_matter_metadata["tags"])

# print(front_matter_metadata["aliases"][0])

import yaml
print(yaml.safe_load(""))
print(yaml.safe_load("- Docker\n- Kubernetes"))
print(yaml.safe_load("Hello World"))



    





# front_matter = lines[1:16]

# markdown_body = lines[17:]

# front_matter_text ="".join(front_matter)
# markdown_text = "".join(markdown_body)

# print(front_matter_text)
# print("------------------------")
# print(markdown_text)