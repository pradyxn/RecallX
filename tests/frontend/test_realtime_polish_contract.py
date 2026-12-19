"""Regression tests for RecallX's realtime-ready frontend contracts and assets."""

from pathlib import Path
import re

from frontend.components.pdf_export import markdown_to_pdf

ROOT = Path(__file__).resolve().parents[2]


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_frontend_python_never_imports_backend_modules_or_provider_secrets():
    for path in (ROOT / "frontend").rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "from backend." not in source
        assert "import backend." not in source
        assert "GROQ_API_KEY" not in source
        assert "HINDSIGHT_API_KEY" not in source
        assert "HINDSIGHT_TECHNOVA_BANK_ID" not in source
        assert "HINDSIGHT_CLOUDWORKS_BANK_ID" not in source


def test_api_contract_and_both_adapters_expose_additive_investigation_jobs():
    contract = read("contracts/api_contract.md")
    live = read("frontend/services/api_client.py")
    mock = read("frontend/services/mock_api.py")
    for endpoint in (
        "/incidents/{incident_id}/investigate/jobs",
        "/investigations/{job_id}",
        "/investigations/{job_id}/cancel",
    ):
        assert endpoint in contract
    for method in (
        "start_investigation_job",
        "get_investigation_job",
        "cancel_investigation_job",
    ):
        assert method in live
        assert method in mock


def test_http_client_pools_connections_and_caches_rerun_metadata():
    client = read("frontend/services/api_client.py")
    theme = read("frontend/components/theme.py")
    assert "@st.cache_resource" in client
    assert "max_keepalive_connections" in client
    assert "investigate_timeout" in client
    assert "attempts = 3 if method == \"GET\" else 1" in client
    assert "ttl=60" in client
    assert "get_companies_cached" in theme
    assert "_read_css" in theme


def test_shared_visual_system_is_green_responsive_and_reduced_motion_safe():
    css = read("frontend/assets/recallx.css")
    particles = read("frontend/assets/fx/particles.js")
    landing = read("frontend/assets/fx/landing.js")
    palette = read("frontend/assets/fx/palette.js")
    for token in (
        "--bg: #020A06",
        "--surface: #07140C",
        "--surface-2: #0B1D12",
        "--accent: #7CE35A",
        "--accent-2: #22C55E",
        "--text: #E8F5EA",
    ):
        assert token in css
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert "prefers-reduced-motion: reduce" in particles
    assert "prefers-reduced-motion: reduce" in landing
    assert "window.__rxParticles" in particles
    assert "rx-particle-canvas" in particles
    assert "const count = 120" in particles
    assert "scroll" in particles
    assert "pointermove" in particles
    assert "rx-global-nav" in css
    assert "rx-nav-indicator" in css
    assert "updateIndicator()" in palette
    assert "animateRouteChange()" in palette
    assert "window.__rxLandingRoot" not in landing
    assert "drawTorus" not in landing
    assert "rotatePoint" not in landing


def test_optional_shared_token_is_opt_in_and_provider_keys_stay_backend_only():
    main = read("backend/app/main.py")
    frontend = read("frontend/services/api_client.py")
    assert "RECALLX_SHARED_ACCESS_TOKEN" in main
    assert "X-RecallX-Token" in main
    assert "X-RecallX-Token" in frontend
    assert "GROQ_API_KEY" not in frontend
    assert "HINDSIGHT_API_KEY" not in frontend


def test_markdown_export_produces_valid_multipage_pdf():
    report = "# Incident postmortem\n\n" + ("A verified fact with evidence. " * 700)
    pdf = markdown_to_pdf(report)
    assert pdf.startswith(b"%PDF-1.4")
    assert b"/Type /Pages" in pdf
    page_count = re.search(rb"/Count (\d+)", pdf)
    assert page_count and int(page_count.group(1)) > 1
    assert pdf.rstrip().endswith(b"%%EOF")
