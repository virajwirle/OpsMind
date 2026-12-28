"""Local planning and opt-in remote verification. No network at import."""
import math
import time
from collections import deque
from functools import lru_cache
from threading import Lock
import logfire
from ..schemas.document import DocumentBlock

MODEL = "gemini-embedding-2"
RATIOS = dict(paragraph=4, heading=3, code=2.5, list=3,
              blockquote=3.5, html=2.5, thematic_break=2)


def estimate_tokens(block: DocumentBlock) -> int:
    if not isinstance(block, DocumentBlock):
        raise TypeError("Expected DocumentBlock")
    ratio = RATIOS.get(block.block_type, 3)
    if ratio <= 0:
        raise ValueError("Invalid ratio")
    return math.ceil(len(block.content) / ratio) if block.content.strip() else 0


class RequestWindow:
    """One process, rolling 60 seconds. Share one instance across workers."""
    def __init__(self, rpm, tpm, clock=time.monotonic, sleep=time.sleep):
        if any(type(x) is not int or x <= 0 for x in (rpm, tpm)):
            raise ValueError("Supply positive integer RPM and TPM")
        self.rpm, self.tpm = rpm, tpm
        self.clock, self.sleep = clock, sleep
        self.events = deque()
        self.lock = Lock()

    def reserve(self, units):
        if not 0 < units <= self.tpm:
            raise ValueError("Request exceeds local minute budget")
        while True:
            with self.lock:
                now = self.clock()
                while self.events and now - self.events[0][0] >= 60:
                    self.events.popleft()
                used = sum(n for _, n in self.events)
                if len(self.events) < self.rpm and used + units <= self.tpm:
                    self.events.append((now, units))
                    return
                wait = 60 - (now - self.events[0][0])
            self.sleep(max(0.001, wait))


def make_counter(client, window):
    """Build a dedicated cached counter per configured client."""
    @lru_cache(maxsize=1000)
    def count_tokens(text: str, model_name: str) -> int:
        if not isinstance(text, str) or not isinstance(model_name, str):
            raise TypeError("Expected text and model name strings")
        if not model_name.strip():
            raise ValueError("Empty model name")
        if not text:
            return 0
        with logfire.span("Count Gemini tokens", model_name=model_name,
                          character_count=len(text)) as span:
            try:
                # Conservative local reservation, not a provider quota reading.
                window.reserve(len(text.encode("utf-8")) + 16)
                response = client.models.count_tokens(model=model_name, contents=text)
                n = response.total_tokens
                if type(n) is not int or n <= 0:
                    raise ValueError("Invalid token count")
                span.set_attribute("token_count", n)
                return n
            except Exception as exc:
                span.set_attribute("error_type", type(exc).__name__)
                raise
    return count_tokens
