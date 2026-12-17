"""Regression checks for the embedded RecallX landing experience."""

from pathlib import Path

from frontend.components.landing import _landing_fragment

ROOT = Path(__file__).resolve().parents[2]
LANDING_SOURCE = (ROOT / "frontend" / "components" / "landing.py").read_text(encoding="utf-8")
APP_SOURCE = (ROOT / "frontend" / "app.py").read_text(encoding="utf-8")
THEME_SOURCE = (ROOT / "frontend" / "assets" / "recallx.css").read_text(encoding="utf-8")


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


def test_homepage_exposes_native_streamlit_navigation_fallback():
    for page in (
        "pages/0_Overview.py",
        "pages/1_Submit_Incident.py",
        "pages/2_AI_Investigation.py",
        "pages/3_Memory_Explorer.py",
    ):
        assert f'page_link("{page}"' in APP_SOURCE


def test_landing_has_no_duplicate_streamlit_toolbar_or_health_strip():
    assert "rx-home-navigation" not in APP_SOURCE
    assert "Backend connection: healthy" not in APP_SOURCE
    assert "render_landing_page(height=920)" in APP_SOURCE


def test_landing_links_do_not_use_scripted_cross_frame_navigation():
    assert 'nav a[href^="#"]' in LANDING_SOURCE
    assert "scrollIntoView(" in LANDING_SOURCE
    assert 'href="/?rx_page=submit" target="_top"' in LANDING_SOURCE
    assert 'href="/?rx_page=investigation" target="_top"' in LANDING_SOURCE
    assert 'href="/?rx_page=memory" target="_top"' in LANDING_SOURCE
    assert "window.top.location.assign" not in LANDING_SOURCE
    assert "document.querySelectorAll('a[target=\"_top\"]')" not in LANDING_SOURCE
    assert 'class="sideitem" href="/?rx_page=overview" target="_top"' in LANDING_SOURCE


def test_starfield_has_continuous_upward_drift_and_bottom_respawn():
    assert "for (let index = 0; index < 112; index += 1)" in LANDING_SOURCE
    assert "vy: -(16 + Math.random() * 20)" in LANDING_SOURCE
    assert "star.y += star.vy * delta" in LANDING_SOURCE
    assert "if (star.y < -8)" in LANDING_SOURCE
    assert "star.y = viewportHeight + 8" in LANDING_SOURCE
    assert "window.requestAnimationFrame(renderFrame)" in LANDING_SOURCE


def test_landing_and_app_use_midnight_indigo_iridescent_palette():
    assert "#070816" in LANDING_SOURCE
    assert "#a78bfa" in LANDING_SOURCE
    assert "#67e8f9" in LANDING_SOURCE
    assert "--bg:#070816" in THEME_SOURCE
    assert "--mint:#a78bfa" in THEME_SOURCE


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


def test_landing_renders_in_main_document_without_iframe_sandbox():
    assert 'st.html(_landing_fragment(), unsafe_allow_javascript=True)' in LANDING_SOURCE
    assert "components.html" not in LANDING_SOURCE
    assert "components.v1" not in LANDING_SOURCE
    assert 'id="recallx-landing-root"' in LANDING_SOURCE
    assert "_scope_css(style_match.group(1))" in LANDING_SOURCE
    assert "root.querySelectorAll('.step[data-stage]')" in LANDING_SOURCE


def test_streamlit_version_supports_main_document_javascript():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "streamlit>=1.52,<2.0" in requirements


def test_landing_fragment_scopes_css_and_preserves_interactive_script():
    fragment = _landing_fragment()
    assert fragment.startswith("<style>")
    assert '<div id="recallx-landing-root">' in fragment
    assert "<script>" in fragment
    assert "#recallx-landing-root nav{" in fragment
    assert "#recallx-landing-root .hero{" in fragment
    assert "body{background:" not in fragment
    assert "<html" not in fragment
    assert "<head" not in fragment
