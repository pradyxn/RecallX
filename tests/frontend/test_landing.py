"""Regression checks for the embedded Overview page interactions."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LANDING_SOURCE = (ROOT / "frontend" / "components" / "landing.py").read_text(encoding="utf-8")


def test_dashboard_sidebar_unicode_label_regex_is_valid_js():
    # LANDING_HTML is a Python raw string: JavaScript Unicode property escapes
    # must contain one backslash in the emitted HTML, not two.
    assert r"replace(/^[^\p{L}\p{N}]*/u" in LANDING_SOURCE
    assert r"replace(/^[^\\p{L}\\p{N}]*/u" not in LANDING_SOURCE


def test_overview_keeps_scroll_reveal_and_pointer_interactions():
    assert "new IntersectionObserver" in LANDING_SOURCE
    assert "e.target.classList.add('visible')" in LANDING_SOURCE
    assert "stage.addEventListener('pointermove'" in LANDING_SOURCE
    assert "prefers-reduced-motion: reduce" in LANDING_SOURCE


def test_overview_workspace_actions_target_real_streamlit_pages():
    for route in ("/Submit_Incident", "/AI_Investigation", "/Memory_Explorer"):
        assert f'href="{route}" target="_top"' in LANDING_SOURCE
