"""Start the FastAPI backend and Streamlit frontend as isolated processes."""

from __future__ import annotations

import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
PROVIDER_PREFIXES = ("GROQ_", "HINDSIGHT_")


def _load_backend_environment() -> dict[str, str]:
    """Load root dotenv values only into the backend process environment."""
    environment = os.environ.copy()
    dotenv_path = ROOT / ".env.backend"
    if not dotenv_path.exists():
        dotenv_path = ROOT / ".env"
    if dotenv_path.exists():
        for key, value in dotenv_values(dotenv_path).items():
            if value is not None:
                environment.setdefault(key, value)
    environment["RECALLX_API_MODE"] = "live"
    environment.setdefault("BACKEND_HOST", "127.0.0.1")
    environment.setdefault("BACKEND_PORT", "8000")
    return environment


def _frontend_environment(backend_environment: dict[str, str]) -> dict[str, str]:
    """Create a provider-secret-free environment for the Streamlit process."""
    environment = os.environ.copy()
    for key in tuple(environment):
        if key.startswith(PROVIDER_PREFIXES):
            environment.pop(key, None)
    frontend_env_path = ROOT / ".env.frontend"
    if frontend_env_path.exists():
        allowed = {
            "RECALLX_API_MODE",
            "FRONTEND_BACKEND_URL",
            "RECALLX_SHARED_ACCESS_TOKEN",
            "RECALLX_ENABLE_DEMO_SEED",
        }
        for key, value in dotenv_values(frontend_env_path).items():
            if key in allowed and value is not None:
                environment[key] = value
    environment["RECALLX_API_MODE"] = "real"
    port = backend_environment["BACKEND_PORT"]
    environment["FRONTEND_BACKEND_URL"] = (
        f"http://127.0.0.1:{port}"
    )
    shared_token = backend_environment.get("RECALLX_SHARED_ACCESS_TOKEN", "")
    if shared_token:
        environment["RECALLX_SHARED_ACCESS_TOKEN"] = shared_token
    else:
        environment.pop("RECALLX_SHARED_ACCESS_TOKEN", None)
    return environment


def main() -> int:
    backend_environment = _load_backend_environment()
    frontend_environment = _frontend_environment(backend_environment)
    port = backend_environment["BACKEND_PORT"]
    backend_command = [
        sys.executable,
        "-m",
        "uvicorn",
        "backend.app.main:app",
        "--host",
        backend_environment["BACKEND_HOST"],
        "--port",
        port,
        "--reload",
    ]
    frontend_command = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        "frontend/app.py",
        "--server.address=127.0.0.1",
        "--server.port=8501",
    ]

    backend = None
    frontend = None
    try:
        print("Starting RecallX FastAPI backend…", flush=True)
        backend = subprocess.Popen(backend_command, cwd=ROOT, env=backend_environment)
        time.sleep(1.0)
        if backend.poll() is not None:
            return int(backend.returncode or 1)

        print("Starting Streamlit with a provider-secret-free environment…", flush=True)
        frontend = subprocess.Popen(frontend_command, cwd=ROOT, env=frontend_environment)
        print("RecallX frontend: http://127.0.0.1:8501", flush=True)
        print("FastAPI health:   http://127.0.0.1:" + port + "/healthz", flush=True)

        while True:
            backend_code = backend.poll()
            frontend_code = frontend.poll()
            if backend_code is not None or frontend_code is not None:
                return int(backend_code if backend_code is not None else frontend_code or 0)
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping RecallX services…", flush=True)
        return 130
    finally:
        for process in (frontend, backend):
            if process is not None and process.poll() is None:
                process.terminate()
        for process in (frontend, backend):
            if process is not None:
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()


if __name__ == "__main__":
    raise SystemExit(main())
