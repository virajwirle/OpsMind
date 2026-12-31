import time
import sqlite3
import logfire

from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from contextlib import closing

from Ingestion.embeddings.config import EmbeddingConfig

PACIFIC_TIMEZONE = ZoneInfo("America/Los_Angeles")

class DailyQuotaExceededError(RuntimeError):
    """Raised when the daily ingestion budget is exhausted."""


class EmbeddingRateLimiter:
    def __init__(self, config: EmbeddingConfig):
        self.config = config
        self.database_path = Path(config.cache_path)
        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )
        self._initialize_usage_table()


    def _initialize_usage_table(self) -> None:
        with logfire.span("Initialize rate limiter"):
            try:
                with closing(
                    sqlite3.connect(
                        self.database_path,
                        timeout=30
                    )
                ) as connection:

                    with connection:

                        connection.execute("""

                            CREATE TABLE IF NOT EXISTS
                            embedding_usage (

                                request_time REAL NOT NULL,

                                request_date TEXT NOT NULL,

                                request_units INTEGER NOT NULL
                                    CHECK (request_units > 0),

                                token_count INTEGER NOT NULL
                                    CHECK (token_count > 0)

                            )

                        """)

                        connection.execute("""

                            CREATE INDEX IF NOT EXISTS
                            idx_embedding_usage_time

                            ON embedding_usage(request_time)

                        """)

                        connection.execute("""

                            CREATE INDEX IF NOT EXISTS
                            idx_embedding_usage_date

                            ON embedding_usage(request_date)

                        """)

            except sqlite3.Error as error:

                logfire.error(
                    "Rate limiter initialization failed",
                    error_message=str(error)
                )

                raise


    def acquire(self,token_count: int,request_units: int = 1) -> None:

        with logfire.span(
            "Acquire embedding quota",
            requested_tokens=token_count,
            request_units=request_units
        ) as span:

            if token_count <= 0:

                raise ValueError(
                    "Token count must be positive"
                )

            if request_units <= 0:

                raise ValueError(
                    "Request units must be positive"
                )

            if token_count > self.config.tokens_per_minute:

                raise ValueError(
                    "Request exceeds entire TPM budget"
                )

            if request_units > self.config.requests_per_minute:

                raise ValueError(
                    "Request exceeds entire RPM budget"
                )

            try:

                with closing(
                    sqlite3.connect(
                        self.database_path,
                        timeout=30
                    )
                ) as connection:

                    while True:

                        with connection:

                            # Prevent concurrent quota reservations
                            # from reading the same available budget.

                            connection.execute(
                                "BEGIN IMMEDIATE"
                            )

                            now = time.time()

                            current_date = datetime.fromtimestamp(
                                now,
                                PACIFIC_TIMEZONE
                            ).date().isoformat()

                            window_start = now - 60

                            # Remove expired historical records

                            connection.execute(
                                """
                                DELETE FROM embedding_usage
                                WHERE request_date < ?
                                AND request_time <= ?
                                """,
                                (
                                    current_date,
                                    window_start
                                )
                            )

                            # Calculate daily usage

                            daily_requests = connection.execute(
                                """
                                SELECT COALESCE(
                                    SUM(request_units), 0
                                )

                                FROM embedding_usage

                                WHERE request_date = ?
                                """,
                                (current_date,)
                            ).fetchone()[0]

                            if (
                                daily_requests + request_units
                                > self.config.requests_per_day
                            ):

                                span.set_attribute(
                                    "daily_budget_exhausted",
                                    True
                                )

                                raise DailyQuotaExceededError(
                                    "Daily embedding budget exhausted. "
                                    "Resume after Pacific midnight."
                                )

                            # Calculate rolling minute usage

                            row = connection.execute(
                                """
                                SELECT
                                    COALESCE(SUM(request_units), 0),
                                    COALESCE(SUM(token_count), 0),
                                    MIN(request_time)

                                FROM embedding_usage

                                WHERE request_time > ?
                                """,
                                (window_start,)
                            ).fetchone()

                            used_requests = row[0]

                            used_tokens = row[1]

                            oldest_request = row[2]

                            rpm_available = (
                                used_requests + request_units
                                <= self.config.requests_per_minute
                            )

                            tpm_available = (
                                used_tokens + token_count
                                <= self.config.tokens_per_minute
                            )

                            if rpm_available and tpm_available:

                                connection.execute(
                                    """
                                    INSERT INTO embedding_usage (

                                        request_time,
                                        request_date,
                                        request_units,
                                        token_count

                                    )

                                    VALUES (?, ?, ?, ?)
                                    """,
                                    (
                                        now,
                                        current_date,
                                        request_units,
                                        token_count
                                    )
                                )

                                span.set_attribute(
                                    "minute_requests",
                                    used_requests + request_units
                                )

                                span.set_attribute(
                                    "minute_tokens",
                                    used_tokens + token_count
                                )

                                span.set_attribute(
                                    "daily_requests",
                                    daily_requests + request_units
                                )

                                return

                            wait_seconds = max(
                                0.1,
                                oldest_request + 60.1 - now
                            )

                        # Sleep after releasing transaction lock

                        logfire.info(
                            "Waiting for embedding quota",
                            wait_seconds=wait_seconds
                        )

                        time.sleep(wait_seconds)

            except sqlite3.Error as error:

                logfire.error(
                    "Rate limiter database operation failed",
                    error_message=str(error)
                )

                raise