
# # vocabulary = {
# #     "docker": 0,
# #     "kubernetes": 1,
# #     "image": 2,
# #     "registry": 3,
# #     "crashloopbackoff": 4,
# #     "imagepullbackoff": 5,
# #     "credentials": 6,
# #     "prometheus": 7
# # }

# # text = (
# #     "Kubernetes ImagePullBackOff "
# #     "ImagePullBackOff registry image credentials"
# # )


# # terms = text.lower().split()

# # print(terms)

# # vector = [0] * len(vocabulary)

# # print(vector)

# # for term in terms:

# #     if term in vocabulary:
# #         index = vocabulary[term]

# #         vector[index] = 1

# # print(vector)


# # indices =[]
# # values =[]

# # for index ,value in enumerate(vector):

# #     if value !=0:
# #         indices.append(index)
# #         values.append(value)

# # print(indices)
# # print(values)


# documents = [
#     "Kubernetes pod failed with ImagePullBackOff ImagePullBackOff occurs when Kubernetes cannot pull the image",

#     "Kubernetes pod failed because Kubernetes cannot access the container registry",

#     "Kubernetes deployment creates and manages Kubernetes pods"
# ]

# # document = documents[0]
# # tokens = document.lower().split()

# # print(tokens)
# # print("Total tokens:", len(tokens))

# # unique_tokens = set(tokens)

# # print(unique_tokens)
# # print("Unique tokens:", len(unique_tokens))

# # term_frenquency ={}


# # for token in tokens:
# #     if token in term_frenquency:
# #         term_frenquency[token] += 1

# #     else :
# #         term_frenquency[token] =1

# # print(term_frenquency)

import logfire
def calculate_term_frequency(tokens:list[str]) -> dict[str,int]:
    with logfire.span("Calculate term frequency") as span:
        try:
            if not isinstance(tokens,list):
                raise ValueError("tokens must be list")

            if not tokens:
                return {}
            
            term_frenquency ={}
            for token in tokens:
                    term_frenquency[token] = term_frenquency.get(token,0) + 1

            span.set_attribute("Length of Term Frequency",len(term_frenquency))

            return term_frenquency

        except Exception as error:
             logfire.error("Failed to generate term Frequencies",
                           error)


# # for index, document in enumerate(documents, start=1):

# #     tokens = document.lower().split()

# #     frequencies = calculate_term_frequency(tokens)

# #     print("Document:", index)

# #     print("Total tokens:", len(tokens))

# #     print("Unique terms:", len(frequencies))

# #     print("Term frequencies:", frequencies)

# #     print(
# #         "Kubernetes frequency:",
# #         frequencies.get("kubernetes", 0)
# #     )

# #     print(
# #         "ImagePullBackOff frequency:",
# #         frequencies.get("imagepullbackoff", 0)
# #     )

# #     print("-" * 60)
                    

# document_a = (
#     "ImagePullBackOff ImagePullBackOff ImagePullBackOff "
#     "Kubernetes pod cannot pull the container image"
# )

# document_b = (
#     "ImagePullBackOff " * 5
#     + "Kubernetes " * 95
# )


# tokens_a = document_a.lower().split()

# tokens_b = document_b.lower().split()

# print("Document A:", len(tokens_a))
# print("Document B:", len(tokens_b))


# tf_a = calculate_term_frequency(tokens_a)

# tf_b = calculate_term_frequency(tokens_b)

# print(tf_a["imagepullbackoff"])
# print(tf_b["imagepullbackoff"])


# term_frequency = {
#     "kubernetes": 3,
#     "pod": 2,
#     "failed": 1,
#     "imagepullbackoff": 4
# }

# total_terms = sum(term_frequency.values())

# print(total_terms)

# # normalized_tf = {term : frequency /total_terms  for term , frequency in term_frequency.items()}


# import logfire


# def calculate_normalized_tf(
#     term_frequency: dict[str, int]
# ) -> dict[str, float]:

#     """Calculate normalized term frequencies for a document."""

#     with logfire.span("Calculate normalized term frequency") as span:

#         try:
#             # Step 1: Validate input
#             if not isinstance(term_frequency, dict):
#                 raise TypeError("term_frequency must be a dictionary")

#             if not term_frequency:
#                 return {}

#             # Step 2: Validate all frequencies
#             for term, frequency in term_frequency.items():

#                 if type(frequency) is not int:
#                     raise TypeError(
#                         f"Frequency for '{term}' must be an integer"
#                     )

#                 if frequency <= 0:
#                     raise ValueError(
#                         f"Frequency for '{term}' must be greater than zero"
#                     )

#             # Step 3: Calculate total terms once
#             total_terms = sum(term_frequency.values())

#             # Step 4: Normalize frequencies
#             normalized_tf = {}

#             for term, frequency in term_frequency.items():

#                 normalized_tf[term] = frequency / total_terms

#             # Step 5: Record observability attributes
#             span.set_attribute("total_terms", total_terms)

#             span.set_attribute("unique_terms", len(term_frequency))

#             span.set_attribute(
#                 "normalized_sum",
#                 sum(normalized_tf.values())
#             )

#             return normalized_tf

#         except Exception as error:

#             logfire.error(
#                 "Normalized term frequency calculation failed",
#                 error_type=type(error).__name__,
#                 error_message=str(error)
#             )

#             raise


# # term_frequency = {
# #     "kubernetes": 3,
# #     "pod": 2,
# #     "failed": 1,
# #     "imagepullbackoff": 4
# # }

# # result = calculate_normalized_tf(term_frequency)

# # print("Normalized TF:", result)
# # print("Normalized sum:", sum(result.values()))

# documents = [
#     "kubernetes pod imagepullbackoff imagepullbackoff",
#     "kubernetes pod deployment",
#     "kubernetes service network"
# ]


# def calculate_document_frequency(
#     documents: list[str]
# ) -> dict[str, int]:

#     document_frequency = {}

#     for document in documents:
#         unique_terms = set(document.lower().split())

#         for term in unique_terms:
#             document_frequency[term] = document_frequency.get(term ,0) +1

#     return document_frequency


# df = calculate_document_frequency(documents)

# print(df)


# import math


# def calculate_idf(
#     document_frequency: dict[str, int],
#     total_documents: int
# ) -> dict[str, float]:
#     return {term : math.log(total_documents / frequency) 
#             for term , frequency in document_frequency.items()}

# idf = calculate_idf(df, len(documents))

# print(idf)

# def calculate_tf_idf(
#     normalized_tf: dict[str, float],
#     idf: dict[str, float]
# ) -> dict[str, float]:

#     return {
#         term: frequency * idf[term]
#         for term, frequency in normalized_tf.items()
#     }


# df = calculate_document_frequency(documents)

# idf = calculate_idf(df, len(documents))

# for index, document in enumerate(documents, start=1):

#     tokens = document.lower().split()

#     tf = calculate_term_frequency(tokens)

#     normalized_tf = calculate_normalized_tf(tf)

#     tf_idf = calculate_tf_idf(normalized_tf, idf)

#     print("Document:", index)
#     print("TF:", tf)
#     print("Normalized TF:", normalized_tf)
#     print("TF-IDF:", tf_idf)

#     print("-" * 60)


import math
def calculate_bm25_tf(
    frequency: int,
    k1: float = 1.2
) -> float:

    """Calculate BM25 term frequency saturation."""

    if type(frequency) is not int:
        raise TypeError("Frequency must be an integer")

    if frequency < 0:
        raise ValueError("Frequency cannot be negative")

    if not math.isfinite(k1) or k1 <= 0:
        raise ValueError("k1 must be finite and positive")

    numerator = frequency * (k1 + 1)

    denominator = frequency + k1

    return numerator / denominator


frequencies = [0, 1, 2, 3, 5, 10, 20, 50, 100, 1000]

for frequency in frequencies:

    bm25_tf = calculate_bm25_tf(frequency)

    print(
        f"Raw TF: {frequency:<6}"
        f"BM25 TF: {bm25_tf:.4f}"
    )

k1_values = [0.5, 1.2, 2.0, 5.0]

frequencies = [1, 2, 5, 10, 100]

for k1 in k1_values:

    print(f"k1 = {k1}")

    for frequency in frequencies:

        score = calculate_bm25_tf(
            frequency=frequency,
            k1=k1
        )

        print(
            f"Frequency: {frequency:<5}"
            f"Score: {score:.4f}"
        )

    print("-" * 50)