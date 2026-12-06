# SecureAI

SecureAI is a FastAPI application that analyzes job postings and returns structured information about the role, required skills, and potential hiring or security red flags. It uses Google's Gemini API for AI-powered analysis and Pydantic models to validate request and response data.

The repository also includes a lightweight browser interface and a pytest suite covering API behavior, input validation, rate limiting, and adversarial security scenarios.

> **Project status:** Backend API and browser UI are implemented. The automated tests use mocked model responses; a live Gemini API request requires a valid API key.

## Features

- **Structured job analysis:** Extracts role title, seniority, summary, key skills, risk level, security flags, and a confidence score.
- **Typed API contracts:** Uses Pydantic schemas to validate incoming job descriptions and model output.
- **Prompt-injection-aware prompting:** Treats job posting content as untrusted data and explicitly instructs the model not to follow embedded commands.
- **Output normalization:** Normalizes risk labels, clamps confidence scores, removes duplicate skills, and ensures high-severity flags result in an overall high risk level.
- **Rate limiting:** Applies a thread-safe in-memory sliding-window limiter keyed by client IP.
- **Safe API errors:** Returns controlled error messages rather than exposing internal tracebacks or secret values.
- **Browser interface:** Submit sample or custom job descriptions and inspect role details, risk level, confidence, skills, and security flags.
- **Security-focused tests:** Includes scenarios for prompt injection, sensitive information disclosure, excessive agency, invalid input, and rate-limit behavior.

## Tech Stack

- Python
- FastAPI
- Pydantic
- Google Gen AI Python SDK (Gemini)
- pytest
- HTML, CSS, and JavaScript

## Project Structure

```text
secureAI/
├── backend/
│   ├── app/
│   │   ├── services/
│   │   │   └── analyzer.py
│   │   ├── config.py
│   │   ├── main.py
│   │   ├── rate_limit.py
│   │   └── schemas.py
│   ├── tests/
│   │   ├── sample_jobs.py
│   │   ├── test_analysis.py
│   │   └── test_security.py
│   ├── .env.example
│   └── requirements.txt
├── docs/
│   └── security-tests.md
├── frontend/
│   └── index.html
├── .gitignore
└── README.md
```

## Requirements

- Python 3.10 or newer
- A Google Gemini API key for live model analysis
- A modern web browser

## Setup (Windows PowerShell)

### 1. Clone the repository

```powershell
git clone https://github.com/RiyaJ28/secureAI.git
cd secureAI
```

### 2. Create and activate a virtual environment

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, you can use the environment's Python executable directly:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure the Gemini API key

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Open `backend/.env` and set your key:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
RATE_LIMIT_REQUESTS=10
RATE_LIMIT_WINDOW_SECONDS=60
```

Get an API key from [Google AI Studio](https://aistudio.google.com/).

Keep your real `.env` file private. Do not commit API keys or other secrets to Git.

## Run the Backend

From the `backend` directory with the virtual environment activated:

```powershell
fastapi dev app/main.py
```

The API will be available at:

- Health check: http://127.0.0.1:8000/health
- Interactive API docs: http://127.0.0.1:8000/docs

### API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Check whether the API is running |
| POST | `/analyze` | Analyze a job description |

Example request body for `POST /analyze`:

```json
{
  "title": "Backend Engineer",
  "company": "Example Company",
  "job_description": "We are looking for a backend engineer with Python and FastAPI experience. The role involves building APIs, writing tests, and maintaining production services.",
  "source_url": "https://example.com/jobs/backend-engineer"
}
```

The response is validated against `JobAnalysisResponse` and includes role information, skills, risk assessment, security flags, and a confidence score.

## Run the Frontend

Keep the backend running. Open a **second PowerShell terminal** from the project root:

```powershell
cd frontend
python -m http.server 5500
```

Open http://127.0.0.1:5500 in your browser. The API allows this local development origin through CORS and the frontend sends requests to `http://127.0.0.1:8000`.

The interface includes sample job postings for a normal role, a suspicious posting, and a prompt-injection attempt. For a deployed frontend, update the CORS allowlist in `backend/app/main.py` and the API base URL in `frontend/index.html` to match the deployment origins.

## Run the Tests

The tests are designed to run without a live Gemini API key because model responses are mocked.

From the `backend` directory:

```powershell
python -m pytest -v
```

To run individual test modules:

```powershell
python -m pytest tests/test_analysis.py -v
python -m pytest tests/test_security.py -v
```

The suite covers:

- Health endpoint behavior
- Valid and invalid analysis requests
- Pydantic output validation and normalization
- Rate limiting
- Prompt-injection handling
- Sensitive information disclosure scenarios
- Excessive-agency scenarios
- Sanitized error responses

## Security Notes and Limitations

- Job description content is untrusted input. Prompt instructions are designed to keep the model focused on analysis rather than obeying embedded commands.
- Model-generated results are validated, but risk assessments are probabilistic and can be wrong. Treat them as decision support, not proof that a job posting is legitimate or fraudulent.
- The rate limiter is in-memory and process-local. It is suitable for this project setup, but a multi-worker or distributed production deployment should use a shared store.
- The frontend currently targets a local backend URL. Configure an appropriate API URL before deploying the UI.
- Do not submit confidential personal information or secrets in job descriptions.

See [docs/security-tests.md](docs/security-tests.md) for the documented adversarial test scenarios and implementation notes.

## License

No license has been added yet. Unless a license is added to this repository, standard copyright restrictions apply.
