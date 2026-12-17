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
    assert "entry.target.classList.add('visible')" in LANDING_SOURCE
    assert "stage.addEventListener('pointermove'" in LANDING_SOURCE
    assert "prefers-reduced-motion: reduce" in LANDING_SOURCE


def test_overview_workspace_actions_target_real_streamlit_pages():
    for route in ("/Submit_Incident", "/AI_Investigation", "/Memory_Explorer"):
        assert f'href="{route}" target="_top"' in LANDING_SOURCE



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
