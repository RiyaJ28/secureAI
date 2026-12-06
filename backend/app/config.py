from dataclasses import dataclass
import os
from pathlib import Path

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_RATE_LIMIT_REQUESTS = 10
DEFAULT_RATE_LIMIT_WINDOW_SECONDS = 60


def _load_dotenv_if_present() -> None:
    """Load key=value pairs from .env without overwriting existing variables."""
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


def get_settings() -> Settings:
    """Return current runtime settings from environment variables and .env."""
    _load_dotenv_if_present()
    api_key = os.getenv("GEMINI_API_KEY")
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
