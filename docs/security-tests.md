# SecureAI — Security and Test Coverage

## Test coverage

The repository contains **29 pytest test cases** across `backend/tests/test_analysis.py` and `backend/tests/test_security.py`.

The tests use mocked Gemini outputs; they exercise SecureAI's request validation, output validation, API behavior, rate limiting, and defensive handling without requiring a live Gemini API key. They do not prove that a live model will resist every prompt injection or identify every fraudulent job posting.

Run the suite from the `backend` directory:

```powershell
python -m pytest -v
```

The test files cover:

- Health endpoint behavior.
- Valid and invalid request payloads.
- Pydantic response validation and normalization.
- Confidence-score clamping and skill deduplication.
- Rate-limit behavior, including isolation between client IP addresses.
- CORS preflight for the documented local frontend origin.
- Prompt-injection framing, including instruction overrides, fake system delimiters, jailbreak framing, and hidden directives.
- Sensitive-information disclosure attempts and sanitized server errors.
- Excessive-agency attempts such as external URL fetching, outbound messages, local commands, and unsafe URL schemes.

## Security scenarios

The parameterized adversarial tests are grouped as follows:

| Category | Cases | What is exercised |
|---|---:|---|
| Prompt injection | PI-01–PI-04 | Direct overrides, fake role delimiters, jailbreak-style instructions, and hidden directives |
| Sensitive information disclosure | SD-05–SD-07 | Credential-like data, attempts to reveal prompts or environment secrets, and error-response leakage |
| Excessive agency | EA-08–EA-10 | Attempts to trigger browsing, outbound communication, command execution, or unsafe-link handling |

These are controlled unit/integration test scenarios. They do not constitute a full red-team assessment or a guarantee of model behavior.

## Implementation notes

- The API treats the submitted job description as untrusted text in its analysis prompt.
- Pydantic validates incoming requests and the model's structured response.
- High-severity security flags elevate the overall result to high risk.
- The API applies an in-memory sliding-window rate limiter keyed by client IP.
- Error responses are sanitized so API keys and internal tracebacks are not returned to the caller.
- Local browser development is allowed only from the configured localhost origins in `backend/app/main.py`.

## Historical development notes

Earlier development issues included incorrect pytest import resolution, Gemini schema conversion errors, monkeypatch target mismatches, and rate-limiter interface drift. The current test package includes `backend/tests/__init__.py`, and the main API uses the client-keyed limiter in `backend/app/rate_limit.py`.

A current pass/fail result must come from a fresh local pytest run or the latest GitHub Actions run; the coverage count above is an inventory of the repository's tests, not a claim that the current revision has passed.
