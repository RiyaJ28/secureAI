import logging
from fastapi import FastAPI, HTTPException, status
from app.config import get_settings
from app.rate_limit import build_rate_limiter_from_env
from app.schemas import JobAnalysisResponse, JobDescriptionRequest
from app.services.analyzer import analyze_job_description

logger = logging.getLogger(__name__)

# Initialize settings early so .env values are loaded into the environment
get_settings()

app = FastAPI(
    title="SecureAI",
    description="Secure AI-powered job description analysis",
    version="0.1.0",
)

rate_limiter = build_rate_limiter_from_env()


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint to verify the API service is running."""
    return {"status": "healthy"}


@app.post("/analyze", response_model=JobAnalysisResponse)
async def analyze_job(request_body: JobDescriptionRequest) -> JobAnalysisResponse:
    """Analyze a job description with rate limiting and safe error handling."""
    if not rate_limiter.is_allowed():
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait before submitting another request.",
            headers={"Retry-After": str(rate_limiter.window_seconds)},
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