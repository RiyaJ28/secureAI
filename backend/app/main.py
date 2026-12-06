import logging

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.rate_limit import build_rate_limiter_from_env, get_client_key
from app.schemas import JobAnalysisResponse, JobDescriptionRequest
from app.services.analyzer import analyze_job_description

logger = logging.getLogger(__name__)

# Initialize settings early so .env values are loaded into the environment.
get_settings()

app = FastAPI(
    title="SecureAI",
    description="Secure AI-powered job description analysis",
    version="0.1.0",
)

# Local development origins for the static frontend served with python -m http.server.
# Update this allowlist when deploying the frontend to another origin.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

rate_limiter = build_rate_limiter_from_env()


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint to verify the API service is running."""
    return {"status": "healthy"}


@app.post("/analyze", response_model=JobAnalysisResponse)
async def analyze_job(
    request: Request,
    request_body: JobDescriptionRequest,
) -> JobAnalysisResponse:
    """Analyze a job description with per-client rate limiting and safe errors."""
    decision = rate_limiter.check(get_client_key(request))
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait before submitting another request.",
            headers={"Retry-After": str(decision.retry_after_seconds)},
        )

    try:
        return analyze_job_description(request_body)
    except RuntimeError as exc:
        logger.error("Configuration error during job analysis: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Service configuration error. Please contact the administrator.",
        ) from exc
    except Exception:
        logger.exception("Unexpected failure during job analysis")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to complete job description analysis right now.",
        )
