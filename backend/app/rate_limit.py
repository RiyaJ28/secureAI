from collections import defaultdict, deque
from dataclasses import dataclass
import math
from threading import Lock
import time
from fastapi import Request
from app.config import get_settings


@dataclass(frozen=True)
class RateLimitDecision:
    """Result of checking a client against the rate limiter."""

    allowed: bool
    retry_after_seconds: int
    limit: int
    remaining: int


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window rate limiter keyed by client identifier."""

    def __init__(self, max_requests: int = 10, window_seconds: int = 60) -> None:
        if max_requests < 1:
            raise ValueError("max_requests must be at least 1.")
        if window_seconds < 1:
            raise ValueError("window_seconds must be at least 1.")
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def reset(self) -> None:
        """Clear recorded request timestamps (useful in tests)."""
        with self._lock:
            self._requests.clear()

    def check(self, key: str = "default", now: float | None = None) -> RateLimitDecision:
        """Record a hit for `key` if under limit, or return retry metadata."""
        timestamp = time.monotonic() if now is None else now
        with self._lock:
            bucket = self._requests[key]

            cutoff = timestamp - self.window_seconds
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                oldest = bucket[0]
                retry_after = max(1, math.ceil((oldest + self.window_seconds) - timestamp))
                return RateLimitDecision(
                    allowed=False,
                    retry_after_seconds=retry_after,
                    limit=self.max_requests,
                    remaining=0,
                )

            bucket.append(timestamp)
            remaining = max(0, self.max_requests - len(bucket))
            return RateLimitDecision(
                allowed=True,
                retry_after_seconds=0,
                limit=self.max_requests,
                remaining=remaining,
            )

    def is_allowed(self, key: str = "default") -> bool:
        """Return True if a request is allowed under the sliding window."""
        return self.check(key).allowed


def get_client_key(request: Request) -> str:
    """Derive a rate-limit key from client IP."""
    if request.client and request.client.host:
        return request.client.host
    return "unknown-client"


def build_rate_limiter_from_env() -> SlidingWindowRateLimiter:
    """Create a rate limiter from centralized application settings."""
    settings = get_settings()
    return SlidingWindowRateLimiter(
        max_requests=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )