import os
import math
import logfire

from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

from Ingestion.loaders.loader import (
    load_document,
    load_manifest
)

from Ingestion.parsers.markdown_parser import parse_markdown

from Ingestion.chunking.markdown_chunker import chunk_document


# ==========================================================
# 1. Configuration
# ==========================================================

load_dotenv()

logfire.configure(
    send_to_logfire=False,
    console=logfire.ConsoleOptions(verbose=True)
)

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("Gemini API key is missing")

client = genai.Client(api_key=API_KEY)

MODEL_NAME = "gemini-embedding-2"

EMBEDDING_DIMENSION = 768

MAX_CHUNK_TOKENS = 768


# ==========================================================
# 2. Load and prepare document chunk
# ==========================================================

def get_test_chunk():

    with logfire.span("Prepare test chunk") as span:

        try:

            dataset_dir = Path("data/raw/OpsMind_Docker")

            manifest = load_manifest(dataset_dir)

            document = load_document(
                dataset_dir,
                manifest[0]
            )

            parsed_document = parse_markdown(document)

            chunks = chunk_document(parsed_document)

            if len(chunks) < 7:
                raise ValueError("Insufficient chunks")

            chunk = chunks[6]

            print("\nDOCUMENT INFORMATION")
            print("-" * 60)

            print("Total blocks:", len(parsed_document.blocks))
            print("Total chunks:", len(chunks))
            print("Heading path:", chunk.heading_path)
            print("Character count:", len(chunk.embedding_text))

            span.set_attribute("total_chunks", len(chunks))

            span.set_attribute("chunk_id", chunk.chunk_id)

            return chunk

        except Exception as error:

            logfire.error(
                "Failed to prepare test chunk",
                error_type=type(error).__name__,
                error_message=str(error)
            )

            raise


# ==========================================================
# 3. Verify Gemini token count
# ==========================================================

def verify_tokens(chunk) -> int:

    with logfire.span("Verify Gemini tokens") as span:

        try:

            if not chunk.embedding_text.strip():
                raise ValueError("Embedding text is empty")

            response = client.models.count_tokens(
                model=MODEL_NAME,
                contents=chunk.embedding_text
            )

            actual_tokens = response.total_tokens

            if actual_tokens is None or actual_tokens <= 0:
                raise ValueError("Invalid token count")

            estimated_tokens = chunk.token_count

            difference = actual_tokens - estimated_tokens

            error_percentage = (
                abs(difference) / actual_tokens
            ) * 100

            span.set_attribute(
                "actual_tokens", actual_tokens
            )

            span.set_attribute(
                "estimated_tokens", estimated_tokens
            )

            span.set_attribute(
                "error_percentage", error_percentage
            )

            print("\nTOKEN VERIFICATION")
            print("-" * 60)

            print("Estimated tokens:", estimated_tokens)
            print("Actual tokens:", actual_tokens)
            print("Difference:", difference)
            print("Error percentage:", round(error_percentage, 2), "%")

            if actual_tokens > MAX_CHUNK_TOKENS:
                raise ValueError("Chunk exceeds token limit")

            return actual_tokens

        except errors.APIError as error:

            span.set_attribute("error_code", error.code)

            logfire.error(
                "Gemini token verification failed",
                error_code=error.code
            )

            raise

        except Exception as error:

            logfire.error(
                "Token verification failed",
                error_message=str(error)
            )

            raise


# ==========================================================
# 4. Validate embedding
# ==========================================================

def validate_embedding(vector: list[float]) -> None:

    with logfire.span("Validate embedding") as span:

        if not isinstance(vector, list):
            raise TypeError("Embedding must be a list")

        if not vector:
            raise ValueError("Embedding cannot be empty")

        if len(vector) != EMBEDDING_DIMENSION:
            raise ValueError("Embedding dimension mismatch")

        if not all(math.isfinite(value) for value in vector):
            raise ValueError("Embedding contains NaN or Infinity")

        if not any(vector):
            raise ValueError("Embedding cannot be a zero vector")

        span.set_attribute(
            "vector_dimension", len(vector)
        )

        span.set_attribute("validation_successful", True)


# ==========================================================
# 5. Generate dense embedding
# ==========================================================

def generate_dense_embedding(
    text: str
) -> list[float]:

    if not isinstance(text, str):
        raise TypeError("Embedding input must be a string")

    if not text.strip():
        raise ValueError("Embedding input cannot be empty")

    with logfire.span(
        "Generate dense embedding",
        model_name=MODEL_NAME,
        character_count=len(text)
    ) as span:

        try:

            response = client.models.embed_content(
                model=MODEL_NAME,
                contents=text,
                config=types.EmbedContentConfig(
                    output_dimensionality=EMBEDDING_DIMENSION
                )
            )

            if not response.embeddings:
                raise ValueError("No embeddings returned")

            if len(response.embeddings) != 1:
                raise ValueError("Unexpected embedding count")

            embedding = response.embeddings[0].values

            validate_embedding(embedding)

            span.set_attribute(
                "embedding_dimension", len(embedding)
            )

            return embedding

        except errors.APIError as error:

            span.set_attribute("error_code", error.code)

            logfire.error(
                "Gemini embedding request failed",
                error_code=error.code
            )

            raise

        except Exception as error:

            logfire.error(
                "Dense embedding generation failed",
                error_message=str(error),
                error_type=type(error).__name__
            )

            raise


# ==========================================================
# 6. Generate query embedding
# ==========================================================

def generate_query_embedding(
    query: str
) -> list[float]:

    if not isinstance(query, str):
        raise TypeError("Query must be a string")

    if not query.strip():
        raise ValueError("Query cannot be empty")

    with logfire.span(
        "Generate query embedding",
        query_length=len(query)
    ):

        query_text = (
            f"task: question answering | query: {query}"
        )

        return generate_dense_embedding(query_text)


# ==========================================================
# 7. Calculate vector magnitude
# ==========================================================

def calculate_magnitude(
    vector: list[float]
) -> float:

    with logfire.span("Calculate vector magnitude") as span:

        try:

            if not isinstance(vector, list):
                raise TypeError("Vector must be a list")

            if not vector:
                raise ValueError("Vector cannot be empty")

            if not all(math.isfinite(value) for value in vector):
                raise ValueError("Invalid vector values")

            magnitude = math.sqrt(
                sum(value ** 2 for value in vector)
            )

            if not math.isfinite(magnitude):
                raise ValueError("Invalid magnitude")

            span.set_attribute(
                "vector_dimension", len(vector)
            )

            span.set_attribute(
                "magnitude", magnitude
            )

            return magnitude

        except Exception as error:

            logfire.error(
                "Magnitude calculation failed",
                error_message=str(error)
            )

            raise


# ==========================================================
# 8. Normalize vector
# ==========================================================

def normalize_vector(
    vector: list[float]
) -> list[float]:

    with logfire.span("Normalize vector") as span:

        try:

            magnitude = calculate_magnitude(vector)

            if magnitude == 0:
                raise ValueError(
                    "Cannot normalize a zero vector"
                )

            normalized_vector = [
                value / magnitude
                for value in vector
            ]

            normalized_magnitude = calculate_magnitude(
                normalized_vector
            )

            span.set_attribute(
                "original_magnitude", magnitude
            )

            span.set_attribute(
                "normalized_magnitude", normalized_magnitude
            )

            return normalized_vector

        except Exception as error:

            logfire.error(
                "Vector normalization failed",
                error_message=str(error)
            )

            raise


# ==========================================================
# 9. Calculate dot product
# ==========================================================

def dot_product(
    vector_a: list[float],
    vector_b: list[float]
) -> float:

    with logfire.span("Calculate dot product") as span:

        try:

            if not vector_a or not vector_b:
                raise ValueError("Vectors cannot be empty")

            if len(vector_a) != len(vector_b):
                raise ValueError(
                    "Vector dimensions must match"
                )

            result = sum(
                a * b
                for a, b in zip(vector_a, vector_b)
            )

            if not math.isfinite(result):
                raise ValueError("Invalid dot product")

            span.set_attribute(
                "vector_dimension", len(vector_a)
            )

            span.set_attribute(
                "dot_product", result
            )

            return result

        except Exception as error:

            logfire.error(
                "Dot product calculation failed",
                error_message=str(error)
            )

            raise


# ==========================================================
# 10. Calculate cosine similarity
# ==========================================================

def cosine_similarity(
    vector_a: list[float],
    vector_b: list[float]
) -> float:

    with logfire.span("Calculate cosine similarity") as span:

        try:

            product = dot_product(vector_a, vector_b)

            magnitude_a = calculate_magnitude(vector_a)

            magnitude_b = calculate_magnitude(vector_b)

            if magnitude_a == 0 or magnitude_b == 0:
                raise ValueError(
                    "Cannot compare zero vectors"
                )

            similarity = product / (
                magnitude_a * magnitude_b
            )

            if not math.isfinite(similarity):
                raise ValueError("Invalid similarity score")

            span.set_attribute(
                "magnitude_a", magnitude_a
            )

            span.set_attribute(
                "magnitude_b", magnitude_b
            )

            span.set_attribute(
                "similarity", similarity
            )

            return similarity

        except Exception as error:

            logfire.error(
                "Cosine similarity calculation failed",
                error_message=str(error)
            )

            raise


# ==========================================================
# 11. Test mathematical functions
# ==========================================================

def test_vector_math():

    print("\nMATHEMATICAL VERIFICATION")
    print("=" * 60)

    vector_a = [3, 4]

    vector_b = [6, 8]

    print("Vector A:", vector_a)
    print("Vector B:", vector_b)

    print("Magnitude A:", calculate_magnitude(vector_a))

    print("Magnitude B:", calculate_magnitude(vector_b))

    normalized_a = normalize_vector(vector_a)

    normalized_b = normalize_vector(vector_b)

    print("Normalized A:", normalized_a)

    print("Normalized B:", normalized_b)

    print(
        "Raw dot product:",
        dot_product(vector_a, vector_b)
    )

    print(
        "Normalized dot product:",
        dot_product(normalized_a, normalized_b)
    )

    print(
        "Cosine similarity:",
        cosine_similarity(vector_a, vector_b)
    )

    print(
        "Perpendicular vectors:",
        cosine_similarity([1, 0], [0, 1])
    )

    print(
        "Opposite vectors:",
        cosine_similarity([1, 0], [-1, 0])
    )


# ==========================================================
# 12. Test semantic similarity
# ==========================================================

def test_semantic_similarity():

    with logfire.span("Semantic similarity experiment") as span:

        try:

            chunk = get_test_chunk()

            actual_tokens = verify_tokens(chunk)

            document_embedding = generate_dense_embedding(
                chunk.embedding_text
            )

            original_magnitude = calculate_magnitude(
                document_embedding
            )

            normalized_embedding = normalize_vector(
                document_embedding
            )

            normalized_magnitude = calculate_magnitude(
                normalized_embedding
            )

            print("\nDOCUMENT EMBEDDING")
            print("=" * 60)

            print("Embedding type:", type(document_embedding))

            print("Embedding length:", len(document_embedding))

            print("Actual tokens:", actual_tokens)

            print("Original magnitude:", original_magnitude)

            print("Normalized magnitude:", normalized_magnitude)

            print(
                "Already normalized:",
                math.isclose(
                    original_magnitude,
                    1.0,
                    abs_tol=1e-6
                )
            )

            print(
                "Original first 5 values:",
                document_embedding[:5]
            )

            print(
                "Normalized first 5 values:",
                normalized_embedding[:5]
            )

            queries = [

                "How do I force Docker to download a fresh base image?",

                "How do I reduce Docker image size?",

                "How do I configure Prometheus alert rules?"
            ]

            results = []

            for query in queries:

                query_embedding = generate_query_embedding(
                    query
                )

                query_magnitude = calculate_magnitude(
                    query_embedding
                )

                normalized_query = normalize_vector(
                    query_embedding
                )

                raw_dot_product = dot_product(
                    document_embedding,
                    query_embedding
                )

                normalized_dot_product = dot_product(
                    normalized_embedding,
                    normalized_query
                )

                similarity = cosine_similarity(
                    document_embedding,
                    query_embedding
                )

                results.append({
                    "query": query,
                    "query_magnitude": query_magnitude,
                    "raw_dot_product": raw_dot_product,
                    "normalized_dot_product": normalized_dot_product,
                    "cosine_similarity": similarity,
                    "scores_match": math.isclose(
                        normalized_dot_product,
                        similarity,
                        abs_tol=1e-6
                    )
                })

            sorted_results = sorted(
                results,
                key=lambda result: result["cosine_similarity"],
                reverse=True
            )

            print("\nSEMANTIC SEARCH RESULTS")
            print("=" * 60)

            for rank, result in enumerate(
                sorted_results,
                start=1
            ):

                print("Rank:", rank)

                print("Query:", result["query"])

                print(
                    "Query magnitude:",
                    result["query_magnitude"]
                )

                print(
                    "Raw dot product:",
                    round(result["raw_dot_product"], 6)
                )

                print(
                    "Normalized dot product:",
                    round(result["normalized_dot_product"], 6)
                )

                print(
                    "Cosine similarity:",
                    round(result["cosine_similarity"], 6)
                )

                print(
                    "Scores match:",
                    result["scores_match"]
                )

                print("-" * 60)

            span.set_attribute(
                "total_queries", len(queries)
            )

            span.set_attribute(
                "highest_similarity",
                sorted_results[0]["cosine_similarity"]
            )

            return sorted_results

        except Exception as error:

            logfire.error(
                "Semantic similarity experiment failed",
                error_type=type(error).__name__,
                error_message=str(error)
            )

            raise


# ==========================================================
# 13. Execution
# ==========================================================

if __name__ == "__main__":

    test_vector_math()

    test_semantic_similarity()