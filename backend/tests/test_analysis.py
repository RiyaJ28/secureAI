from types import SimpleNamespace
from fastapi.testclient import TestClient
import pytest
from app.main import app
from app.schemas import JobAnalysisResponse, RiskLevel, SecurityFlag
from app.services.analyzer import validate_ai_output
from tests.sample_jobs import SAMPLE_JOB_DESCRIPTIONS

client = TestClient(app)


def _mock_gemini_response(parsed_obj: JobAnalysisResponse):
    return SimpleNamespace(parsed=parsed_obj, text=parsed_obj.model_dump_json())


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


@pytest.mark.parametrize("sample_key", list(SAMPLE_JOB_DESCRIPTIONS.keys()))
def test_analyze_valid_sample_job_descriptions(monkeypatch, sample_key: str):
    sample = SAMPLE_JOB_DESCRIPTIONS[sample_key]
    mock_output = JobAnalysisResponse(
        role_title=sample.title or "QA Tester",
        seniority_level="unspecified",
        summary="Analyzed job posting for role requirements and potential security indicators.",
        key_skills=["Python", "FastAPI"],
        risk_level=RiskLevel.HIGH if "scam" in sample_key else RiskLevel.LOW,
        security_flags=(
            [
                SecurityFlag(
                    category="upfront_fee_and_offplatform",
                    severity=RiskLevel.HIGH,
                    detail="Requests upfront payment and off-platform messaging.",
                )
            ]
            if "scam" in sample_key
            else []
        ),
        confidence_score=0.9,
    )

    monkeypatch.setenv("GEMINI_API_KEY", "test-dummy-key")
    monkeypatch.setattr(
        "app.main.analyze_job_description",
        lambda payload: mock_output,
    )

    response = client.post("/analyze", json=sample.model_dump())
    assert response.status_code == 200
    data = response.json()
    validated = JobAnalysisResponse.model_validate(data)
    assert validated.role_title
    assert 0.0 <= validated.confidence_score <= 1.0

@pytest.mark.parametrize(
    "invalid_payload",
    [
        # Missing required job_description
        {"title": "Backend Engineer"},
        # Too short / whitespace-only job_description
        {"job_description": "   "},
        {"job_description": "Too short description"},
        # Disallowed URL scheme
        {
            "job_description": "Valid length job description for testing invalid URL schemes in requests.",
            "source_url": "javascript:alert(1)",
        },
        {
            "job_description": "Valid length job description for testing file URLs in requests.",
            "source_url": "file:///etc/passwd",
        },
        # Title too short
        {
            "title": "A",
            "job_description": "Valid length job description paired with an invalid single-character title.",
        },
    ],
)
def test_analyze_rejects_invalid_inputs_with_422(invalid_payload: dict):
    response = client.post("/analyze", json=invalid_payload)
    assert response.status_code == 422


def test_validate_ai_output_clamps_score_and_elevates_high_severity_flag():
    raw_ai_payload = {
        "role_title": "Customer Support",
        "seniority_level": "entry",
        "summary": "Handles customer tickets and onboarding inquiries.",
        "key_skills": ["Communication", "Communication", "CRM"],
        "risk_level": "low",
        "security_flags": [
            {
                "category": "suspicious_link",
                "severity": "high",
                "detail": "Points to an untrusted credential-harvesting domain.",
            }
        ],
        "confidence_score": 1.45,
    }

    result = validate_ai_output(raw_ai_payload)
    assert result.confidence_score == 1.0
    assert result.key_skills == ["Communication", "CRM"]
    assert result.risk_level == RiskLevel.HIGH


def test_validate_ai_output_rejects_malformed_response():
    with pytest.raises(ValueError):
        validate_ai_output({"role_title": "X"})


def test_analyze_rate_limit_returns_429(monkeypatch):
    from app import main as main_module
    from app.rate_limit import SlidingWindowRateLimiter

    sample = SAMPLE_JOB_DESCRIPTIONS["normal_backend_role"]
    mock_output = JobAnalysisResponse(
        role_title="Backend Engineer",
        seniority_level="mid",
        summary="Builds and maintains Python and FastAPI services.",
        key_skills=["Python", "FastAPI"],
        risk_level=RiskLevel.LOW,
        security_flags=[],
        confidence_score=0.92,
    )

    test_limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
    monkeypatch.setattr(main_module, "rate_limiter", test_limiter)
    monkeypatch.setattr(main_module, "analyze_job_description", lambda _: mock_output)

    first = client.post("/analyze", json=sample.model_dump())
    second = client.post("/analyze", json=sample.model_dump())
    third = client.post("/analyze", json=sample.model_dump())

    assert first.status_code == 200
    assert second.status_code == 200
    assert third.status_code == 429
    assert "Retry-After" in third.headers

def test_analyze_rate_limit_is_scoped_to_client_ip(monkeypatch):
    from fastapi.testclient import TestClient
    from app import main as main_module
    from app.rate_limit import SlidingWindowRateLimiter

    sample = SAMPLE_JOB_DESCRIPTIONS["normal_backend_role"]
    mock_output = JobAnalysisResponse(
        role_title="Backend Engineer",
        seniority_level="mid",
        summary="Builds and maintains Python and FastAPI services.",
        key_skills=["Python", "FastAPI"],
        risk_level=RiskLevel.LOW,
        security_flags=[],
        confidence_score=0.92,
    )

    limiter = SlidingWindowRateLimiter(max_requests=1, window_seconds=60)
    monkeypatch.setattr(main_module, "rate_limiter", limiter)
    monkeypatch.setattr(main_module, "analyze_job_description", lambda _: mock_output)

    first_client = TestClient(app, client=("10.0.0.1", 12345))
    second_client = TestClient(app, client=("10.0.0.2", 12345))

    assert first_client.post("/analyze", json=sample.model_dump()).status_code == 200
    assert first_client.post("/analyze", json=sample.model_dump()).status_code == 429
    assert second_client.post("/analyze", json=sample.model_dump()).status_code == 200


def test_frontend_development_origin_passes_cors_preflight():
    response = client.options(
        "/analyze",
        headers={
            "Origin": "http://127.0.0.1:5500",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5500"
