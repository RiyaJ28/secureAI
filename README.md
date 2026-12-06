# SecureAI

SecureAI is a [FastAPI](https://fastapi.tiangolo.com/) and [Pydantic](https://docs.pydantic.dev/) backend service with a lightweight browser UI that extracts structured role information from job descriptions and flags potential hiring, scam, or prompt-injection risks using the [Google Gen AI SDK](https://ai.google.dev/gemini-api/docs/sdks).

## Key Features

- **Structured Role & Risk Analysis (`POST /analyze`):** Validates incoming job posting payloads and returns typed `JobAnalysisResponse` fields (`role_title`, `seniority_level`, `summary`, `key_skills`, `risk_level`, `security_flags`, `confidence_score`).
- **Untrusted Input & Output Guardrails:** Frames job description text strictly as untrusted data to reduce prompt-injection risk, normalizes/clamps model outputs, elevates `risk_level` to `high` when any `SecurityFlag` has `high` severity, and rejects malformed model output.
- **Rate Limiting & Safe Error Handling:** Applies an in-memory sliding-window rate limiter (`429` with `Retry-After`) and returns sanitized `422`, `500`, and `502` responses without exposing internal stack traces or secret values.
- **Adversarial Test Suite:** Includes automated [pytest](https://docs.pytest.org/) tests covering API contracts, validation, rate limiting, prompt injection, sensitive information disclosure, and excessive agency scenarios.
- **Browser UI (`frontend/index.html`):** Provides a simple interface to test sample or custom job postings and inspect risk badges, confidence scores, skills, and security flags.

## Project Structure

```text
secureAI/
├── backend/
│   ├── app/
│   │   ├── config.py
│   │   ├── main.py
│   │   ├── rate_limit.py
│   │   ├── schemas.py
│   │   └── services/
│   │       └── analyzer.py
│   └── tests/
│       ├── test_analysis.py
│       └── test_security.py
├── docs/
│   └── security-tests.md
├── frontend/
│   └── index.html
├── .env.example
├── .gitignore
└── README.md