"""Capture RecallX pages at desktop, tablet and mobile viewports.

Run with: python scripts/screenshot_pages.py
The script starts FastAPI and Streamlit in mock mode, captures full-page and
above-the-fold images, records browser console errors, and writes a JSON audit.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import urlopen
from urllib.error import URLError

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "screens" / "after"
VIEWPORTS = {
    "1920x1080": (1920, 1080),
    "1440x900": (1440, 900),
    "1024x768": (1024, 768),
    "390x844": (390, 844),
}
BASE_URL = "http://127.0.0.1:8501"
PAGES = {
    "landing": f"{BASE_URL}/",
    "overview": f"{BASE_URL}/?rx_page=overview",
    "submit": f"{BASE_URL}/?rx_page=submit",
    "investigation": f"{BASE_URL}/?rx_page=investigation",
    "memory": f"{BASE_URL}/?rx_page=memory",
}
EXPECTED_HEADINGS = {
    "landing": "Every incident leaves",
    "overview": "Know what needs attention.",
    "submit": "Bring the signal into focus.",
    "investigation": "Investigate with context.",
    "memory": "Find what your teams have learned.",
}


def wait_http(url: str, process: subprocess.Popen, timeout: float = 45) -> None:
    deadline = time.monotonic() + timeout
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Streamlit exited early with code {process.returncode}")
        try:
            with urlopen(url, timeout=2) as response:
                if response.status < 500:
                    return
        except (URLError, TimeoutError, OSError) as exc:
            last_error = exc
        time.sleep(.5)
    raise TimeoutError(f"Streamlit did not become ready: {last_error}")


def free_port(port: int) -> bool:
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def main() -> int:
    if not free_port(8501) or not free_port(8000):
        print("Ports 8501 or 8000 are already in use. Stop RecallX before running captures.")
        return 2

    OUT.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    backend_env = env.copy()
    backend_env.update({
        "RECALLX_API_MODE": "mock",
        "PYTHONUNBUFFERED": "1",
    })
    backend_env.pop("GROQ_API_KEY", None)
    backend_env.pop("HINDSIGHT_API_KEY", None)
    backend_env.pop("RECALLX_SHARED_ACCESS_TOKEN", None)
    frontend_env = os.environ.copy()
    frontend_env.update({
        "RECALLX_API_MODE": "real",
        "FRONTEND_BACKEND_URL": "http://127.0.0.1:8000",
        "PYTHONUNBUFFERED": "1",
    })
    frontend_env.pop("GROQ_API_KEY", None)
    frontend_env.pop("HINDSIGHT_API_KEY", None)
    frontend_env.pop("RECALLX_SHARED_ACCESS_TOKEN", None)
    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=ROOT, env=backend_env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
    )
    frontend = None
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    captured: list[str] = []
    try:
        time.sleep(1)
        if backend.poll() is not None:
            raise RuntimeError(f"FastAPI exited early with code {backend.returncode}")
        frontend = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "frontend/app.py",
             "--server.address=127.0.0.1", "--server.port=8501",
             "--server.headless=true", "--browser.gatherUsageStats=false"],
            cwd=ROOT, env=frontend_env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
        )
        wait_http(PAGES["landing"], frontend)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            for viewport_name, (width, height) in VIEWPORTS.items():
                for page_name, url in PAGES.items():
                    page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
                    def collect_console(message, vn=viewport_name, pn=page_name):
                        entry = {"viewport": vn, "page": pn, "type": message.type, "text": message.text}
                        if message.type == "error":
                            errors.append(entry)
                        elif message.type == "warning":
                            warnings.append(entry)
                    page.on("console", collect_console)
                    page.on("pageerror", lambda error, vn=viewport_name, pn=page_name:
                            errors.append({"viewport": vn, "page": pn, "type": "pageerror", "text": str(error)}))
                    page.goto(url, wait_until="domcontentloaded", timeout=45000)
                    expected_heading = EXPECTED_HEADINGS[page_name]
                    heading = page.locator("h1").first
                    try:
                        heading.wait_for(state="visible", timeout=15000)
                        actual_heading = heading.inner_text()
                        if expected_heading.casefold() not in actual_heading.casefold():
                            errors.append({
                                "viewport": viewport_name,
                                "page": page_name,
                                "type": "route-render-mismatch",
                                "text": f"Expected heading containing {expected_heading!r}; got {actual_heading!r}",
                            })
                    except Exception as exc:
                        errors.append({
                            "viewport": viewport_name,
                            "page": page_name,
                            "type": "route-render-timeout",
                            "text": str(exc),
                        })
                    if page.get_by_text("Page not found", exact=False).count():
                        errors.append({
                            "viewport": viewport_name,
                            "page": page_name,
                            "type": "streamlit-page-not-found",
                            "text": "Streamlit displayed its Page not found fallback.",
                        })
                    page.wait_for_timeout(1800)
                    if page_name == "landing":
                        page.evaluate("window.scrollTo(0, 0)")
                    if page_name != "landing":
                        page.wait_for_timeout(250)
                    overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                    if overflow:
                        errors.append({"viewport": viewport_name, "page": page_name, "type": "horizontal-overflow", "text": "document width exceeds viewport"})

                    safe_name = f"{page_name}-{viewport_name}"
                    above = OUT / f"{safe_name}-viewport.png"
                    full = OUT / f"{safe_name}-full.png"
                    page.screenshot(path=str(above), full_page=False, animations="disabled")
                    page.screenshot(path=str(full), full_page=True, animations="disabled")
                    captured.extend([str(above.relative_to(ROOT)), str(full.relative_to(ROOT))])
                    page.close()
            browser.close()
        audit = {
            "captured": captured,
            "console_errors": errors,
            "console_warnings": warnings,
            "viewport_count": len(VIEWPORTS),
            "page_count": len(PAGES),
            "screenshot_count": len(captured),
            "zero_horizontal_overflow": "Requires inspection of captured responsive screenshots.",
            "note": "Browser screenshots are real Playwright captures. Review all pairs before marking visual acceptance complete.",
        }
        (OUT / "browser-audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
        print(json.dumps(audit, indent=2))
        return 1 if errors else 0
    finally:
        for process in (frontend, backend):
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=6)
                except subprocess.TimeoutExpired:
                    process.kill()


if __name__ == "__main__":
    raise SystemExit(main())
