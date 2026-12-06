from dataclasses import dataclass
import os
from pathlib import Path
from collections import deque
from threading import Lock
from time import monotonic

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_RATE_LIMIT_REQUESTS = 10
DEFAULT_RATE_LIMIT_WINDOW_SECONDS = 60


def _load_dotenv_if_present() -> None:
    """Load key=value pairs from .env into os.environ without overwriting existing vars."""
    # Checks backend/.env first, then project-root .env (secureAI/.env)
    candidate_paths = [
        Path(__file__).resolve().parents[1] / ".env",
        Path(__file__).resolve().parents[2] / ".env",
    ]
    for env_path in candidate_paths:
        if not env_path.is_file():
            continue
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
        break


def _parse_positive_int(raw_value: str | None, fallback: int) -> int:
    if raw_value is None:
        return fallback
    try:
        parsed = int(raw_value.strip())
    except ValueError:
        return fallback
    return parsed if parsed >= 1 else fallback


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables or .env."""

    gemini_api_key: str | None
    gemini_model: str
    rate_limit_requests: int
    rate_limit_window_seconds: int


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window request limiter."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._request_times: deque[float] = deque()
        self._lock = Lock()

    '''def is_allowed(self) -> bool:
        now = monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            while self._request_times and self._request_times[0] <= cutoff:
                self._request_times.popleft()
            if len(self._request_times) >= self.max_requests:
                return False
            self._request_times.append(now)
            return True'''
    def is_allowed(self) -> bool:
        now = monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            while self._request_times and self._request_times[0] <= cutoff:
                self._request_times.popleft()
            if len(self._request_times) >= self.max_requests:
                return False
            self._request_times.append(now)
            return True


def get_settings() -> Settings:
    """Return current runtime settings from environment variables and .env."""
    _load_dotenv_if_present()
    api_key = os.getenv("GEMINI_API_KEY")
    
    GEMINI_MODEL = os.getenv("DEFAULT_GEMINI_MODEL")
    RATE_LIMIT_REQUESTS=os.getenv("RATE_LIMIT_REQUESTS")
    RATE_LIMIT_WINDOW_SECONDS=os.getenv("RATE_LIMIT_WINDOW_SECONDS")
    
    cleaned_key = api_key.strip() if api_key and api_key.strip() else None

    model_env = os.getenv("GEMINI_MODEL")
    resolved_model = (
        model_env.strip()
        if model_env and model_env.strip()
        else DEFAULT_GEMINI_MODEL
    )

    return Settings(
        gemini_api_key=cleaned_key,
        gemini_model=resolved_model,
        rate_limit_requests=_parse_positive_int(
            os.getenv("RATE_LIMIT_REQUESTS"),
            DEFAULT_RATE_LIMIT_REQUESTS,
        ),
        rate_limit_window_seconds=_parse_positive_int(
            os.getenv("RATE_LIMIT_WINDOW_SECONDS"),
            DEFAULT_RATE_LIMIT_WINDOW_SECONDS,
        ),
    )




def build_rate_limiter_from_env() -> SlidingWindowRateLimiter:
    """Create a rate limiter from centralized application settings."""
    settings = get_settings()
    return SlidingWindowRateLimiter(
        max_requests=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )