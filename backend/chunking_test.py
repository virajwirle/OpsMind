# from pathlib import Path
# from collections import Counter

# import logfire

# from Ingestion.loaders.loader import load_manifest, load_document
# from Ingestion.parsers.markdown_parser import parse_markdown

# dataset_dir = Path("data/raw/OpsMind_Docker")

# manifest = load_manifest(dataset_dir)
# document = load_document(dataset_dir, manifest[0])

# parse_document = parse_markdown(document)

# with logfire.span("Analysing Data",document_id = parse_document.document_id,
#                   dataset = parse_document.dataset) as span:

#     try:
#         block_counts = Counter()
#         block_lengths = []

#         for block in parse_document.blocks:
#             block_counts[block.block_type] +=1
#             block_lengths.append(len(block.content))

#         if not block_lengths:
#             raise ValueError("No blocks available for analysis")

#         span.set_attribute("block_count", len(block_lengths))

#         span.set_attribute("largest_block", max(block_lengths))

#         span.set_attribute("smallest_block", min(block_lengths))

#         print("Block distribution:", block_counts)

#         print("Total blocks:", len(block_lengths))

#         print("Largest block:", max(block_lengths))

#         print("Smallest block:", min(block_lengths))

#         print("Average block length:",sum(block_lengths) / len(block_lengths))

#     except Exception as error:
#         span.set_attribute(
#             "error_type",
#             type(error).__name__
#         )

#         raise


# blocks = parse_document.blocks
# for block in blocks:
#     sorted_data = sorted(
#         block,
#         key =lambda block : len(block.content),
#         reverse = True
#         )


# largest_block = sorted_data[0]
    
# print(sorted_data)

# import logfire
# chunk_tokens = [
#     400,
#     350,
#     500,
#     450,
#     300
# ]

# token_limit = 1500
# used_tokens = 0
# RPM_LIMIT = 4
# used_requests = 0

# with logfire.span("Writing token management logic",token_limit = token_limit,
#                    req_limit = RPM_LIMIT) as span:
#     try:
#         for tokens in chunk_tokens:
#             if tokens <= 0:
#                 raise ValueError(
#                     "Token count must be positive"
#                 )

#             if tokens > token_limit:
#                 raise ValueError("single Request Exceeds token limit")

#             if used_requests >= RPM_LIMIT:
#                  print("Request limit reached")
#                  break

#             used_tokens += tokens

#             used_requests += 1

#             print("Request:", used_requests)

#             print("Tokens consumed:", used_tokens)

#             print("Remaining:", token_limit - used_tokens)

#             print("-" * 40)

#     except Exception as error:
#         span.set_attribute("error_type",type(error).__name__)

#     finally:
#         span.set_attribute("used_tokens",used_tokens)
#         span.set_attribute("used_requests",used_requests)

# import os
# from google import genai
# from dotenv import load_dotenv
# load_dotenv()


# api_key = os.getenv("GEMINI_API_KEY")
# model_name = os.getenv("GEMINI_EMBEDDING_MODEL")

# if not api_key:
#     raise ValueError("Gemini API key is missing")

# if not model_name:
#     raise ValueError("Embedding model is missing")

# client = genai.Client(
#     api_key = api_key,
# )

# # print(client.get())
# # print(client.count_token())

# import logfire
# with logfire.span(
#     "Inspect Gemini embedding model",
#     model_name=model_name
# ) as span:

#     try:

#         model_info = client.models.get(
#             model=model_name
#         )

#         print("Model:", model_info.name)

#         print("Input token limit:", model_info.input_token_limit)

#         print("Supported actions:", model_info.supported_actions)

#         span.set_attribute(
#             "input_token_limit",
#             model_info.input_token_limit
#         )

#         span.set_attribute(
#             "supported_actions",
#             model_info.supported_actions or []
#         )

#     except Exception as error:

#         span.set_attribute(
#             "error_type",
#             type(error).__name__
#         )

#         raise


# cache = {}

# def calculate_square(number:int)-> int:
#     for number in cache:
#         print("Returning cache results")

#         return cache[number]

#     print("performing calculations")
#     result = number * number
#     cache[number] = result
#     return result

# calculate_square(5)
# calculate_square(5)
# calculate_square(5)
# print(cache)


import math 
from pathlib import Path
from Ingestion.loaders.loader import load_document ,load_manifest
from Ingestion.parsers.markdown_parser import parse_markdown
from functools import lru_cache

from google import genai
import os
from dotenv import load_dotenv
import logfire
from google.genai import errors

load_dotenv()

# api_key = os.getenv("GEMINI_BACKUP_API_KEY")
# model_name = os.getenv("GEMINI_EMBEDDING_MODEL")
# client = genai.Client(
#      api_key = api_key,
#  )
# @lru_cache(maxsize=1000)
# def count_tokens(text: str) -> int:

    # if not isinstance(text, str):
    #     raise TypeError("Text must be a string")

    # if not text:
    #     return 0

    # with logfire.span(
    #     "Count Gemini tokens",
    #     character_count=len(text),
    #     model_name=model_name
    # ) as span:

    #     try:

    #         response = client.models.count_tokens(
    #             model=model_name,
    #             contents=text
    #         )

    #         if response.total_tokens is None:
    #             raise ValueError("Gemini returned no token count")

    #         span.set_attribute(
    #             "token_count",
    #             response.total_tokens
    #         )

    #         return response.total_tokens

    #     except errors.APIError as error:

    #         span.set_attribute(
    #             "error_code",
    #             error.code
    #         )

    #         raise


dataset_dir = Path("data/raw/OpsMind_Docker")

manifest = load_manifest(dataset_dir)
document = load_document(dataset_dir, manifest[0])

parse_document = parse_markdown(document)
# block = parse_document.blocks[24]

# text = block.content

# count_tokens.cache_clear()


# print(count_tokens(text))
# print(count_tokens(text))
# print(count_tokens(text))

# print(count_tokens.cache_info())

# ode": 2.5,
#     "list": 3.0,
#     "blockquote": 3.5,
#     "html": 2.5,
#     "thematic_break": 2.0
# }
# for block in parse_document.blocks[23:26]:

#     ratio = CHARS_PER_TOKEN.get(block.block_type, 3.0)

#     estimated_tokens = math.ceil(CHARS_PER_TOKEN = {
#     "paragraph": 4.0,
#     "heading": 3.0,
#     "c
#         len(block.content) / ratio
#     )

#     actual_tokens = count_tokens(block.content)

#     print("Block type:", block.block_type)
#     print("Characters:", len(block.content))
#     print("Divisor:", ratio)
#     print("Estimated tokens:", estimated_tokens)
#     print("Actual tokens:", actual_tokens)

#     print("-" * 50)




# print("Block type:", block.block_type)

# print("Language:", block.language)

# print("Content:", repr(block.content))

# language = block.language or ""

# formatted_content = f"```{language}\n{block.content}```"

# print(formatted_content)


# contents = [
#     "kubectl get pods",
#     "kubectl get pods\n",
#     "kubectl get pods\n\n"
# ]

# for content in contents:
#     if not content.endswith("\n"):
#         content += "\n"

#     formatted = f"```bash\n{content}```"
#     print(repr(formatted))


selected_blocks = parse_document.blocks[23:26]

# for block in selected_block:
#     print("Type:", block.block_type)

#     print("Heading:", block.heading_path)

#     print("Content:", repr(block.content))

#     print("-" * 50)

heading_path = selected_blocks[0].heading_path

heading_text = " > ".join(heading_path) or "none"