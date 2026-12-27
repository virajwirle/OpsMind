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

# import yaml
# print(yaml.safe_load(""))
# print(yaml.safe_load("- Docker\n- Kubernetes"))
# print(yaml.safe_load("Hello World"))



    





# front_matter = lines[1:16]

# markdown_body = lines[17:]

# front_matter_text ="".join(front_matter)
# markdown_text = "".join(markdown_body)

# print(front_matter_text)
# print("------------------------")
# print(markdown_text)


from Ingestion.loaders.loader import load_documents
from Ingestion.parsers.markdown_parser import extract_front_matter
from markdown_it import MarkdownIt
parser = MarkdownIt()
from pathlib import Path


raw_dir = Path("data/raw")

for document in load_documents(raw_dir):

    if document.file_type == ".md":

        metadata, body, offset = extract_front_matter(
            document.content
        )

        tokens = parser.parse(body)

        

        heading_stack = []
        blocks = []

        for index, token in enumerate(tokens):
            if token.type not in (
                "heading_open",
                "paragraph_open",
                "fence",
                "code_block"
            ):
                continue

            if token.map is None:
                continue

            start_line = token.map[0] + offset + 1
            end_line = token.map[1] + offset

            language = None

            if token.type == "heading_open":

                level = int(token.tag[1:])
                content = tokens[index + 1].content

                while heading_stack and heading_stack[-1][0] >= level:
                    heading_stack.pop()

                heading_stack.append((level, content))

                block_type = "heading"

            elif token.type == "paragraph_open":

                content = tokens[index + 1].content
                block_type = "paragraph"

            else:

                content = token.content
                language = token.info.split()[0] if token.info.strip() else None

                block_type = "code"

            blocks.append({
                "block_type": block_type,
                "content": content,
                "language": language,
                "heading_path": [
                    title for level, title in heading_stack
                ],
                "start_line": start_line,
                "end_line": end_line
            })

        for block in blocks[:10]:
            print("Type:", block["block_type"])
            print("Content:", repr(block["content"][:150]))
            print("Language:", block["language"])
            print("Hierarchy:", block["heading_path"])
            print("Lines:", block["start_line"], block["end_line"])
            print("-" * 60)



#         for token in tokens[:10]:
#             print("Type:", token.type)
#             print("Tag:", token.tag)
#             print("Content:", repr(token.content[:100]))
#             print("Map:", token.map)
#             print("-------------------")

# from markdown_it import MarkdownIt

# parser = MarkdownIt()

# content = """
# # Kubernetes Troubleshooting

# ## CrashLoopBackOff

# ### Diagnosis

# Check the previous container logs.

# ## ImagePullBackOff

# ### Resolution

# Verify image credentials.
# """

# tokens = parser.parse(content)

# for index,token in enumerate(tokens):
#     if token.type == "heading_open":
#         heading_level = int(token.tag[1:])
#         heading_text = tokens[index + 1].content
#         print(heading_level, heading_text)

# items = ["Docker", "Kubernetes", "Prometheus"]

# index = 0

# print(items[index])
# print(items[index + 1])


# stack = [
#     (1, "Kubernetes"),
#     (2, "CrashLoopBackOff"),
#     (3, "Diagnosis")
# ]

# new_level = 2
# new_heading = "ImagePullBackOff"

# while stack and stack[-1][0] >= new_level:
#     removed = stack.pop()
#     print(removed)
#     print(stack)

# stack.append((new_level,new_heading))

# print(stack)


# from markdown_it import MarkdownIt

# parser = MarkdownIt()

# content = """
# # Kubernetes

# ## CrashLoopBackOff

# ### Diagnosis

# Check previous container logs.

# ### Resolution

# Correct application configuration.

# ## ImagePullBackOff

# ### Diagnosis

# Verify image credentials.
# """

# tokens = parser.parse(content)

# heading_stack = []

# blocks = []

# for index,token in enumerate(tokens):
#     if token.type == "heading_open":
#         heading_level = int(token.tag[1:])
#         heading_text = tokens[index+1].content

#         while heading_stack and heading_stack[-1][0] >= heading_level:
#             heading_stack.pop()

#         heading_stack.append((heading_level,heading_text))
#         print(heading_stack)

#     elif token.type =="paragraph_open":
#         paragraph_text = tokens[index+1].content

#         heading_path = [title for level, title in heading_stack]


#         block = {
#             "block_type": "paragraph",
#             "content": paragraph_text,
#             "heading_path": heading_path
#         }
#         blocks.append(block)


#     for block in blocks:
#         print("Type:", block["block_type"])
#         print("Content:", block["content"])
#         print("Hierarchy:", " > ".join(block["heading_path"]))
#         print("--------------------")
          