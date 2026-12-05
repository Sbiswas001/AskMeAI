from collections import defaultdict, deque
import threading
import time

from fastapi import HTTPException, Request

from app.core.config import get_settings


class SlidingWindowRateLimiter:
    """Simple per-key sliding-window rate limiter."""

    def __init__(self, window_seconds: int = 60) -> None:
        self._window_seconds = window_seconds
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int) -> None:
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                raise HTTPException(
                    status_code=429,
                    detail="Rate limit exceeded. Please wait a moment and try again.",
                )
            bucket.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()


def enforce_rate_limit(request: Request) -> None:
    """FastAPI dependency enforcing the configured per-minute request limit."""
    limit = get_settings().rate_limit_per_minute
    client_ip = request.client.host if request.client else "unknown"
    rate_limiter.check(client_ip, limit)
