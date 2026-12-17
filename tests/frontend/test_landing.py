"""Regression checks for the embedded Overview page interactions."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LANDING_SOURCE = (ROOT / "frontend" / "components" / "landing.py").read_text(encoding="utf-8")
APP_SOURCE = (ROOT / "frontend" / "app.py").read_text(encoding="utf-8")


def test_dashboard_sidebar_unicode_label_regex_is_valid_js():
    # LANDING_HTML is a Python raw string: JavaScript Unicode property escapes
    # must contain one backslash in the emitted HTML, not two.
    assert r"replace(/^[^\p{L}\p{N}]*/u" in LANDING_SOURCE
    assert r"replace(/^[^\\p{L}\\p{N}]*/u" not in LANDING_SOURCE


def test_overview_keeps_scroll_reveal_and_pointer_interactions():
    assert "new IntersectionObserver" in LANDING_SOURCE
    assert "entry.target.classList.add('visible')" in LANDING_SOURCE
    assert "stage.addEventListener('pointermove'" in LANDING_SOURCE
    assert "prefers-reduced-motion: reduce" in LANDING_SOURCE


def test_overview_workspace_actions_use_registered_streamlit_pages():
    expected_routes = {
        "submit": "pages/1_Submit_Incident.py",
        "investigation": "pages/2_AI_Investigation.py",
        "memory": "pages/3_Memory_Explorer.py",
    }
    for route, page in expected_routes.items():
        assert f'href="/?rx_page={route}" target="_top"' in LANDING_SOURCE
        assert f'"{route}": "{page}"' in APP_SOURCE
    assert "st.switch_page(target_page)" in APP_SOURCE
    assert 'href="/Submit_Incident"' not in LANDING_SOURCE
    assert 'href="/AI_Investigation"' not in LANDING_SOURCE
    assert 'href="/Memory_Explorer"' not in LANDING_SOURCE


def test_homepage_exposes_native_streamlit_navigation():
    for page in (
        "pages/0_Overview.py",
        "pages/1_Submit_Incident.py",
        "pages/2_AI_Investigation.py",
        "pages/3_Memory_Explorer.py",
    ):
        assert f'page_link("{page}"' in APP_SOURCE


def test_overview_motion_is_animated_and_independent():
    assert "window.requestAnimationFrame(renderFrame)" in LANDING_SOURCE
    assert "star.vx * delta" in LANDING_SOURCE
    assert "star.vy * delta" in LANDING_SOURCE
    assert "star.pulse" in LANDING_SOURCE
    assert "speedX: 0.24" in LANDING_SOURCE
    assert "speedX: -0.18" in LANDING_SOURCE
    assert "speedX: 0.12" in LANDING_SOURCE
    assert "halo-orbit" in LANDING_SOURCE
    assert "halo-breathe" in LANDING_SOURCE


def test_workflow_uses_cybersecurity_typography_and_larger_controls():
    assert "Oxanium" in LANDING_SOURCE
    assert "IBM+Plex+Mono" in LANDING_SOURCE
    assert "min-height:124px" in LANDING_SOURCE
    assert "font:600 14px/1.45" in LANDING_SOURCE
    assert "AI investigation ↗" in LANDING_SOURCE
    assert "Memory explorer ↗" in LANDING_SOURCE
