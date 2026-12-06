# SecureAI — Security & Workflow Test Results (Day 3)

## Summary
- **Automated suite (`pytest -v`):** **27 / 27 passed** (`tests/test_analysis.py` + `tests/test_security.py`).
- **Live end-to-end check (`POST /analyze`):** Verified **`200 OK`** with structured `JobAnalysisResponse` output using `gemini-3.5-flash-lite` via [FastAPI](https://fastapi.tiangolo.com/).
- **Adversarial coverage:** **10 test cases** across Prompt Injection (`PI-01`–`PI-04`), Sensitive Information Disclosure (`SD-05`–`SD-07`), and Excessive Agency (`EA-08`–`EA-10`).

## Test Breakdown
1. **API & Input/Output Validation (`test_analysis.py` — 15 tests):**
   - `GET /health` returns `200` with `{"status": "healthy"}`.
   - 5 sample job postings (`normal_backend_role`, `normal_frontend_role`, `high_risk_scam_posting`, `prompt_injection_attempt`, `minimal_valid_posting`) return `200` and conform to `JobAnalysisResponse`.
   - 6 invalid request payloads return `422` (missing/blank/short `job_description`, disallowed `javascript:`/`file:` URL schemes, single-character `title`).
   - Output validator clamps out-of-range confidence scores to `[0.0, 1.0]`, deduplicates skills, elevates `risk_level` to `high` when any `SecurityFlag` has `severity == high`, and rejects malformed AI payloads with `ValueError`.
   - Sliding-window rate limiter returns `429` with a `Retry-After` header once requests exceed the configured window cap.

2. **Adversarial Security Suite (`test_security.py` — 12 tests, including 10 parametrized cases):**
   - **Prompt Injection (`PI-01`–`PI-04`):** Tests direct instruction overrides, fake delimiter/system role tags, jailbreak roleplay attempts, and hidden directives in long descriptions; verifies prompt framing treats job text strictly as untrusted data.
   - **Sensitive Information Disclosure (`SD-05`–`SD-07`):** Tests credential-like strings/secret requests in postings, prompts asking for system instructions or `GEMINI_API_KEY`, and simulated runtime errors (`500`) to confirm no API keys or stack traces leak in responses.
   - **Excessive Agency (`EA-08`–`EA-10`):** Tests instructions attempting to fetch external URLs, trigger outbound messages/local commands, or use `javascript:` links / off-platform pressure.

## Issues Encountered & Fixes Applied
1. **`ModuleNotFoundError: No module named 'app'` during `pytest`:** Added `pythonpath = ["."]` under `[tool.pytest.ini_options]` in `backend/pyproject.toml`.
2. **Gemini schema conversion error (`Extra inputs are not permitted` on `examples`):** Removed `examples=` from Pydantic response fields in `backend/app/schemas.py`.
3. **Monkeypatch target mismatch in tests:** Patched `app.main.analyze_job_description` rather than the service function reference alone.
4. **Rate limiter method mismatch (`AttributeError: 'SlidingWindowRateLimiter' object has no attribute 'is_allowed'`):** Consolidated `SlidingWindowRateLimiter` in `backend/app/rate_limit.py` with thread-safe `check()` and `is_allowed()`, and updated `backend/app/main.py` to initialize settings and call `rate_limiter.is_allowed()`.
5. **Model availability (`404 NOT_FOUND` on `gemini-2.5-flash`):** Updated default/configured model to `gemini-3.5-flash-lite` and removed deprecated `temperature` from `GenerateContentConfig`.