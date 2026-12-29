import time
from collections import defaultdict, deque

from fastapi import HTTPException


class RateLimiter:
    """Allows `limit` actions per `window` seconds for each key (kept in memory)."""

    def __init__(self, limit: int, window: float = 60) -> None:
        self._limit = limit
        self._window = window
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        hits = self._hits[key]
        while hits and now - hits[0] > self._window:
            hits.popleft()
        if len(hits) >= self._limit:
            raise HTTPException(429, "Too many requests. Wait a minute.")
        hits.append(now)
