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
