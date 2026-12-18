"""Regression checks for RecallX's extracted green-glass landing experience."""

from pathlib import Path

from frontend.components.landing import _landing_fragment

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "frontend" / "assets"
LANDING_SOURCE = (
    (ASSETS / "landing.css").read_text(encoding="utf-8")
    + (ASSETS / "landing.html").read_text(encoding="utf-8")
    + (ASSETS / "fx" / "landing.js").read_text(encoding="utf-8")
)
APP_SOURCE = (ROOT / "frontend" / "app.py").read_text(encoding="utf-8")
THEME_SOURCE = (ASSETS / "recallx.css").read_text(encoding="utf-8")
PAGE_THEME_SOURCE = (ROOT / "frontend" / "components" / "theme.py").read_text(encoding="utf-8")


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
        "overview": "pages/0_Overview.py",
    }
    for route, page in expected_routes.items():
        assert f'/?rx_page={route}' in LANDING_SOURCE
        assert f'"{route}": "{page}"' in APP_SOURCE
    assert "st.switch_page(target_page)" in APP_SOURCE
    assert 'href="/Submit_Incident"' not in LANDING_SOURCE
    assert 'href="/AI_Investigation"' not in LANDING_SOURCE
    assert 'href="/Memory_Explorer"' not in LANDING_SOURCE


def test_homepage_exposes_one_shared_registered_navigation_component():
    for page in (
        "pages/0_Overview.py",
        "pages/1_Submit_Incident.py",
        "pages/2_AI_Investigation.py",
        "pages/3_Memory_Explorer.py",
    ):
        assert page in PAGE_THEME_SOURCE
    assert "_render_dock(active_page)" in PAGE_THEME_SOURCE
    assert "rx-home-navigation" not in APP_SOURCE


def test_landing_has_no_duplicate_streamlit_toolbar_or_health_strip():
    assert "rx-home-navigation" not in APP_SOURCE
    assert "Backend connection: healthy" not in APP_SOURCE
    assert "render_landing_page()" in APP_SOURCE
    assert "st.html(_landing_fragment(), unsafe_allow_javascript=True)" in LANDING_SOURCE or "st.html(_landing_fragment(), unsafe_allow_javascript=True)" in (ROOT / "frontend" / "components" / "landing.py").read_text(encoding="utf-8")


def test_landing_links_use_registered_routes_without_cross_frame_scripts():
    assert 'href="/?rx_page=submit"' in LANDING_SOURCE
    assert 'href="/?rx_page=investigation"' in LANDING_SOURCE
    assert 'href="/?rx_page=memory"' in LANDING_SOURCE
    assert "scrollIntoView(" in LANDING_SOURCE
    assert "window.top.location.assign" not in LANDING_SOURCE
    assert "document.querySelectorAll('a[target=\"_top\"]')" not in LANDING_SOURCE


def test_starfield_keeps_continuous_upward_drift_and_bottom_respawn():
    assert "for (let index = 0; index < 112; index += 1)" in LANDING_SOURCE
    assert "vy: -(16 + Math.random() * 20)" in LANDING_SOURCE
    assert "star.y += star.vy * delta" in LANDING_SOURCE
    assert "if (star.y < -8)" in LANDING_SOURCE
    assert "star.y = viewportHeight + 8" in LANDING_SOURCE
    assert "window.requestAnimationFrame(renderFrame)" in LANDING_SOURCE


def test_landing_and_workspace_use_green_design_tokens():
    assert "--rx-bg: #020a05" in THEME_SOURCE
    assert "--rx-bg-deep: #001503" in THEME_SOURCE
    assert "--rx-accent: #6dc920" in THEME_SOURCE
    assert "--rx-accent-2: #22c55e" in THEME_SOURCE
    assert "#070816" not in THEME_SOURCE
    assert "#a78bfa" not in THEME_SOURCE
    assert "#67e8f9" not in THEME_SOURCE


def test_landing_motion_uses_shared_ambient_core_and_scroll_reveals():
    particle_source = (ASSETS / "fx" / "particles.js").read_text(encoding="utf-8")
    assert "window.requestAnimationFrame(renderFrame)" in LANDING_SOURCE
    assert "star.vx * delta" in LANDING_SOURCE
    assert "star.vy * delta" in LANDING_SOURCE
    assert "IntersectionObserver" in LANDING_SOURCE
    assert "uMouse" in particle_source
    assert "aTarget" in particle_source
    assert "ShaderMaterial" in particle_source
    assert "THREE.Points" in particle_source
    assert "normalize(p.xy - uMouse.xy" in particle_source
    assert "window.__rxFx" in particle_source
    assert "drawTorus" not in LANDING_SOURCE
    assert "modelConfigs" not in LANDING_SOURCE


def test_workflow_uses_inter_and_plex_mono_typography():
    landing_css = (ASSETS / "landing.css").read_text(encoding="utf-8")
    assert "Inter" in landing_css
    assert "IBM+Plex+Mono" in landing_css
    assert "Oxanium" not in landing_css
    assert "Inter" in THEME_SOURCE
    assert "IBM Plex Mono" in THEME_SOURCE
    assert "Explore AI investigation ↗" in LANDING_SOURCE
    assert "Open memory explorer ↗" in LANDING_SOURCE
    assert "Recalled from memory" in LANDING_SOURCE


def test_landing_renders_in_main_document_without_iframe_sandbox():
    component_source = (ROOT / "frontend" / "components" / "landing.py").read_text(encoding="utf-8")
    assert 'st.html(_landing_fragment(), unsafe_allow_javascript=True)' in component_source
    assert "components.html" not in component_source
    assert "components.v1" not in component_source
    assert 'id="recallx-landing-root"' in component_source
    assert "_scope_css(style_match.group(1))" in component_source
    assert "root.querySelectorAll('.step[data-stage]')" in LANDING_SOURCE


def test_streamlit_version_supports_main_document_javascript():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "streamlit>=1.52,<2.0" in requirements


def test_landing_fragment_scopes_css_and_preserves_interactive_script():
    fragment = _landing_fragment()
    assert fragment.startswith("<style>")
    assert '<div id="recallx-landing-root">' in fragment
    assert "#recallx-landing-root .hero" in fragment
    assert "body{background:" not in fragment
    assert "<html" not in fragment
    assert "<head>" not in fragment


def test_homepage_and_workspace_pages_keep_a_wheel_scroll_container():
    assert "[data-testid=\"stMain\"]" in THEME_SOURCE
    assert "overflow-y: auto !important" in THEME_SOURCE
    assert "overflow-y:visible" not in THEME_SOURCE
    assert "overflow:visible!important" not in APP_SOURCE


def test_landing_and_workspace_share_display_body_and_mono_fonts():
    for font in ("Inter", "IBM Plex Mono"):
        assert font in THEME_SOURCE
    assert "Oxanium" not in THEME_SOURCE
    landing_css = (ASSETS / "landing.css").read_text(encoding="utf-8")
    for font in ("Inter", "IBM+Plex+Mono"):
        assert font in landing_css
    assert "Oxanium" not in landing_css
    assert "Manrope" not in THEME_SOURCE
    assert "Manrope" not in landing_css


def test_workspace_navigation_uses_one_plain_language_status_chip():
    assert 'st.popover("Live"' in PAGE_THEME_SOURCE
    assert 'st.popover("Mock data"' in PAGE_THEME_SOURCE
    assert "_render_status_chip()" in PAGE_THEME_SOURCE
    assert "API healthy" not in PAGE_THEME_SOURCE
    assert "API degraded" not in PAGE_THEME_SOURCE
    assert "API unreachable" not in PAGE_THEME_SOURCE
    assert "get_api().health()" not in PAGE_THEME_SOURCE


def test_workspace_pages_share_compact_inner_page_hero():
    assert ".rx-page-hero h1" in THEME_SOURCE
    assert "--rx-display:" in THEME_SOURCE
    assert "font-family: var(--rx-display)" in THEME_SOURCE
    assert ".rx-eyebrow { display: none; }" in THEME_SOURCE
    assert "1560px" in THEME_SOURCE
    assert "stHeader" in THEME_SOURCE
