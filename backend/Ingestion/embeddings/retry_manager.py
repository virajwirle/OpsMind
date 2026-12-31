import time
import random
import httpx
import logfire

from typing import Callable, TypeVar

from google.genai import errors

from Ingestion.embeddings.config import EmbeddingConfig

from Ingestion.embeddings.rate_limiter import (
    EmbeddingRateLimiter,
    DailyQuotaExceededError
)


T = TypeVar("T")


RETRYABLE_STATUS_CODES = {
    408,
    429,
    500,
    502,
    503,
    504
}


def execute_with_retry(
    operation: Callable[[], T],
    config: EmbeddingConfig,
    rate_limiter: EmbeddingRateLimiter,
    token_count: int,
    request_units: int = 1
) -> T:

    """Execute an API operation with bounded retries."""

    with logfire.span(
        "Execute embedding operation with retry",
        max_retries=config.max_retries
    ) as span:

        for attempt in range(config.max_retries + 1):
            # Reserve quota before every attempt
            rate_limiter.acquire(
                token_count=token_count,
                request_units=request_units
            )

            try:

                result = operation()

                span.set_attribute(
                    "successful_attempt",
                    attempt + 1
                )

                return result

            except (
                errors.APIError,
                httpx.TransportError
            ) as error:

                status_code = getattr(
                    error,
                    "code",
                    None
                )

                # Reject permanent API errors

                if (
                    isinstance(error, errors.APIError)
                    and status_code not in RETRYABLE_STATUS_CODES
                ):

                    logfire.error(
                        "Non-retryable Gemini API failure",
                        status_code=status_code
                    )

                    raise

                error_text = str(error).lower()

                # Recognize explicit daily quota errors

                if status_code == 429 and any(
                    keyword in error_text
                    for keyword in (
                        "perday",
                        "per_day",
                        "per day",
                        "daily"
                    )
                ):

                    raise DailyQuotaExceededError(
                        "Gemini daily quota exhausted"
                    ) from error

                # Stop after the configured retry limit

                if attempt >= config.max_retries:

                    logfire.error(
                        "Embedding retry limit exhausted",
                        total_attempts=attempt + 1,
                        error_type=type(error).__name__
                    )

                    raise

                # Calculate exponential backoff
                maximum_delay = min(
                    config.initial_retry_delay * (2 ** attempt),
                    config.max_retry_delay
                )

                # Add jitter

                delay = random.uniform(
                    maximum_delay / 2,
                    maximum_delay
                )

                # Wait longer when rate limited

                if status_code == 429:
                    delay = max(delay, 60.0)

                # Respect numeric Retry-After when available

                response = getattr(error, "response", None)

                headers = getattr(response, "headers", {})

                retry_after = headers.get("retry-after", "")

                if retry_after.isdigit():

                    delay = max(
                        delay,
                        float(retry_after)
                    )

                logfire.warn(
                    "Retrying embedding operation",
                    retry_number=attempt + 1,
                    delay_seconds=delay,
                    status_code=status_code,
                    error_type=type(error).__name__
                )

                time.sleep(delay)

    raise RuntimeError("Unexpected retry termination")