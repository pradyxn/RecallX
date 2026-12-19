# Getting started

This guide starts with mock mode so the interface can be checked before configuring external services.

## 1. Prerequisites

- Python 3.11 or newer.
- Git.
- A terminal with permission to create a virtual environment.
- Optional for live mode: Groq credentials and a reachable Hindsight service with separate TechNova and CloudWorks bank IDs.
- Optional for container mode: Docker Engine and the Docker Compose plugin.

CI and both Dockerfiles use Python 3.11.

## 2. Clone and install

### Windows PowerShell

~~~powershell
git clone https://github.com/pradyxn/RecallX.git
cd RecallX
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
~~~

Expected result: pip completes installation without dependency errors and the virtual environment is active.

If PowerShell blocks activation, run this in the current PowerShell process and retry activation:

~~~powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
~~~

### macOS / Linux

~~~bash
git clone https://github.com/pradyxn/RecallX.git
cd RecallX
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
~~~

Expected result: the virtual environment is active and the combined requirement set is installed.

## 3. Start mock mode first

Mock mode is entirely frontend-side. It does not require FastAPI, Groq or Hindsight.

Windows PowerShell:

~~~powershell
$env:RECALLX_API_MODE = "mock"
python -m streamlit run frontend/app.py
~~~

macOS / Linux:

~~~bash
RECALLX_API_MODE=mock python -m streamlit run frontend/app.py
~~~

Expected result:

- Streamlit prints a local URL, usually http://localhost:8501.
- The Home page loads with the RecallX landing experience.
- The shared header indicates Mock data.
- Incident submission, simulated investigation, feedback and mock memory search use synthetic in-process state.

Do not describe mock analysis or mock memory retrieval as Groq or Hindsight output.

## 4. Configure live services

The backend requires GROQ_API_KEY when RECALLX_API_MODE=live. Hindsight settings are needed for persistent memory but missing Hindsight configuration does not prevent backend startup; it is reported as unavailable and investigations can proceed without recalled history.

Recommended local configuration for scripts/dev.py:

~~~powershell
Copy-Item .env.backend.example .env.backend
Copy-Item .env.frontend.example .env.frontend
~~~

Edit .env.backend with:

- GROQ_API_KEY
- GROQ_MODEL (optional; default is openai/gpt-oss-120b)
- HINDSIGHT_BASE_URL
- HINDSIGHT_API_KEY
- HINDSIGHT_TECHNOVA_BANK_ID
- HINDSIGHT_CLOUDWORKS_BANK_ID
- Optional DATABASE_PATH, BACKEND_HOST, BACKEND_PORT and RECALLX_SHARED_ACCESS_TOKEN

Keep provider keys and raw bank IDs out of .env.frontend.

## 5. Start both live processes

### Recommended: development launcher

~~~powershell
python scripts/dev.py
~~~

scripts/dev.py loads .env.backend (or root .env as fallback) for FastAPI. It loads only an allowlist of frontend settings from .env.frontend, strips provider-prefixed variables from Streamlit and starts both processes.

Expected output includes:

- RecallX FastAPI backend starting.
- Streamlit starting with a provider-secret-free environment.
- Frontend URL http://127.0.0.1:8501.
- FastAPI health URL http://127.0.0.1:8000/healthz.

The launcher stops both child processes when it receives Ctrl+C.

### Manual startup

Use two terminals.

Backend:

~~~powershell
$env:RECALLX_API_MODE = "live"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
~~~

Expected output includes Application startup complete. The backend initializes SQLite during startup.

Frontend:

~~~powershell
$env:RECALLX_API_MODE = "real"
$env:FRONTEND_BACKEND_URL = "http://127.0.0.1:8000"
python -m streamlit run frontend/app.py
~~~

Open http://localhost:8501. The shared status chip shows Live or Live · limited and provides provider/database configuration details.

### Verify backend readiness

Open http://127.0.0.1:8000/healthz. Check the JSON fields:

- status: ok when SQLite is available, otherwise degraded.
- db.status: ok or unavailable.
- groq.status: configured or missing.
- hindsight.status: configured or missing.
- mode: mock or live.

The endpoint checks SQLite and reports whether provider configuration fields exist. It does not make a test request to Groq or Hindsight, so configured does not mean remotely reachable.

## 6. Run checks

~~~bash
python -m pytest -q tests
python scripts/run_checks.py
~~~

Expected result: pytest reports passing tests and run_checks reports each quality stage as PASS. See [Testing](testing.md) for the exact checks and their scope.

## 7. Docker Compose

~~~bash
cp .env.backend.example .env.backend
cp .env.frontend.example .env.frontend
docker compose up --build
~~~

Expected result: backend becomes healthy according to its HTTP healthcheck, then frontend starts. Open http://localhost:8501. Persistent database files are stored in the named recallx-data volume.

Stop services with Ctrl+C, then docker compose down. Do not use docker compose down -v unless you intentionally want to remove the named volume and its SQLite data.

## Troubleshooting

### Streamlit shows Mock data in a live setup

Set frontend RECALLX_API_MODE=real. The backend uses RECALLX_API_MODE=live. Do not use the same mode word for both processes.

### Backend exits because Groq is missing

Set GROQ_API_KEY in the backend process environment or in root .env when starting the backend directly. For scripts/dev.py and Docker, set it in .env.backend.

### Memory search is unavailable

Check HINDSIGHT_BASE_URL, HINDSIGHT_API_KEY and the bank ID for the selected company. Confirm the Hindsight service is reachable from the backend host/container. Check API warnings; a successful Groq analysis does not imply memory retrieval succeeded.

### API responds with 401

When RECALLX_SHARED_ACCESS_TOKEN is configured, the frontend and backend values must match exactly. The frontend sends the value as X-RecallX-Token.

### Port is in use

Stop the process currently using port 8000 or 8501. The backend port can be changed with BACKEND_PORT when using scripts/dev.py; update FRONTEND_BACKEND_URL accordingly. Streamlit accepts a port argument, for example --server.port 8502.

### Windows environment activation fails

Use the process-scoped execution policy command shown above. It only affects the current PowerShell process.

### Docker data is missing

Confirm that the backend service is mounted to the recallx-data named volume. A new volume starts with a fresh database. Removing the volume deletes persisted incident/feedback records.
