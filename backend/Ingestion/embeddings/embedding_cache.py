import json
import hashlib
import logfire

from Ingestion.embeddings.config import EmbeddingConfig
import numpy as np

EMBEDDING_DTYPE = np.dtype("<f4")
config = EmbeddingConfig

def generate_cache_key(text: str,config: EmbeddingConfig) -> str:
    """Generate a deterministic embedding cache identifier."""
    with logfire.span("Generate embedding cache key",
                      model_name =config.model_name,
                      dimensons = config.dimensions,
                      cache_version=config.cache_version) as span:
        try:
            # Validating input
            if not isinstance(text , str):
                raise TypeError("text must be String")

            if not text.strip():
                raise ValueError("text can't be Empty")

            # Prepare cache identity
            payload = {
                "text": text,
                "model_name": config.model_name,
                "dimensions": config.dimensions,
                "version": config.cache_version
            }

            # Deterministic serialization
            serialized_payload = json.dumps(
                payload,
                sort_keys=True,
                ensure_ascii=False,
                separators=(",", ":")
            )

            # Encode Payload
            encoded_payload = serialized_payload.encode("utf-8")

            #Generate cache identifier
            cache_key = hashlib.sha256(encoded_payload).hexdigest()

            # record tracing Attributes
            span.set_attribute("Length of Texts",len(text))

            span.set_attribute("cache_key_prefix", cache_key[:12])

            return cache_key

        except Exception as error:
            logfire.error(
                "Embedding cache key generation failed",
                error_type=type(error).__name__,
                error_message=str(error)
            )
            raise

