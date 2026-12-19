"""Regression checks for RecallX's shared emerald UI shell and Home experience."""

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
PARTICLE_SOURCE = (ASSETS / "fx" / "particles.js").read_text(encoding="utf-8")
PALETTE_SOURCE = (ASSETS / "fx" / "palette.js").read_text(encoding="utf-8")


def test_homepage_uses_scroll_reveal_and_pointer_interactions():
    assert "new IntersectionObserver" in LANDING_SOURCE
    assert "entry.target.classList.add('visible')" in LANDING_SOURCE
    assert "card.addEventListener('pointermove'" in LANDING_SOURCE
    assert "prefers-reduced-motion: reduce" in LANDING_SOURCE


def test_home_actions_use_canonical_page_routes_and_registered_streamlit_pages():
    expected_routes = {
        "overview": "pages/0_Overview.py",
        "submit": "pages/1_Submit_Incident.py",
        "investigate": "pages/2_AI_Investigation.py",
        "memory": "pages/3_Memory_Explorer.py",
    }
    for route, page in expected_routes.items():
        assert f'"{route}": "{page}"' in APP_SOURCE
    for route in ("home", "overview", "submit", "investigate", "memory"):
        assert f'page={route}' in LANDING_SOURCE or f'"{route}"' in PAGE_THEME_SOURCE
    assert 'st.query_params.get("page"' in APP_SOURCE
    assert "st.switch_page(target_page)" in APP_SOURCE
    assert "rx_page" in APP_SOURCE  # Backward-compatible links remain supported.


def test_all_pages_render_one_shared_header_and_navigation():
    for page in (
        "pages/0_Overview.py",
        "pages/1_Submit_Incident.py",
        "pages/2_AI_Investigation.py",
        "pages/3_Memory_Explorer.py",
    ):
        assert page in APP_SOURCE
    assert "_render_dock(active_page)" in PAGE_THEME_SOURCE
    assert 'class="rx-global-nav"' in PAGE_THEME_SOURCE
    assert 'class="rx-brand-link"' in PAGE_THEME_SOURCE
    assert "rx-home-navigation" not in APP_SOURCE


def test_home_has_no_duplicate_visible_navigation_and_uses_the_main_document():
    assert "rx-home-navigation" not in APP_SOURCE
    assert "Backend connection: healthy" not in APP_SOURCE
    assert "render_landing_page()" in APP_SOURCE
    component_source = (ROOT / "frontend" / "components" / "landing.py").read_text(encoding="utf-8")
    assert "st.html(_landing_fragment(), unsafe_allow_javascript=True)" in component_source
    assert "rx-legacy-nav" in LANDING_SOURCE


def test_home_ctas_use_real_page_routes_and_keep_company_context():
    for route in ("submit", "investigate", "memory"):
        assert f'page={route}' in LANDING_SOURCE
    assert "activeCompany" in LANDING_SOURCE
    assert "destination.searchParams.set('company', activeCompany)" in LANDING_SOURCE
    assert "window.top.location.assign" not in LANDING_SOURCE


def test_persistent_particle_canvas_is_fixed_and_guarded():
    assert "window.__rxParticles" in PARTICLE_SOURCE
    assert "rx-particle-canvas" in PARTICLE_SOURCE
    assert "for (let i = 0; i < count; i += 1)" in PARTICLE_SOURCE
    assert "const count = 120" in PARTICLE_SOURCE
    assert "requestAnimationFrame(tick)" in PARTICLE_SOURCE
    assert "pointermove" in PARTICLE_SOURCE
    assert "scroll" in PARTICLE_SOURCE
    assert "prefers-reduced-motion: reduce" in PARTICLE_SOURCE


def test_global_green_design_tokens_and_no_legacy_indigo_on_home():
    for token in (
        "--bg: #020A06",
        "--surface: #07140C",
        "--surface-2: #0B1D12",
        "--border: rgba(124,227,90,.14)",
        "--border-strong: rgba(124,227,90,.38)",
        "--accent: #7CE35A",
        "--accent-2: #22C55E",
        "--text: #E8F5EA",
        "--muted: #8FA896",
        "--glow: 0 0 24px rgba(124,227,90,.25)",
    ):
        assert token in THEME_SOURCE
    for legacy in ("#070816", "#a78bfa", "#67e8f9", "#1d2040", "#24204f"):
        assert legacy not in LANDING_SOURCE.lower()
    assert "var(--surface)" in LANDING_SOURCE
    assert "var(--accent)" in LANDING_SOURCE


def test_shared_navigation_has_a_single_sliding_active_indicator():
    assert "rx-global-nav" in THEME_SOURCE
    assert "rx-nav-indicator" in THEME_SOURCE
    assert "350ms cubic-bezier(.22,1,.36,1)" in THEME_SOURCE
    assert "updateIndicator()" in PALETTE_SOURCE
    assert "--nav-left" in PALETTE_SOURCE
    assert "--nav-width" in PALETTE_SOURCE


def test_cards_and_steps_have_compact_interactions():
    assert "rx-card-foot" in LANDING_SOURCE
    assert "rx-icon-tile" in LANDING_SOURCE
    assert "perspective(900px)" in LANDING_SOURCE
    assert "step-track-progress" in LANDING_SOURCE
    assert "stageButtons.forEach" in LANDING_SOURCE
    assert "stageButtons.forEach" in LANDING_SOURCE


def test_shared_fonts_are_inter_and_jetbrains_mono_loaded_once():
    assert "family=Inter" in THEME_SOURCE
    assert "family=JetBrains+Mono" in THEME_SOURCE
    assert "@import" not in (ASSETS / "landing.css").read_text(encoding="utf-8")
    assert "'JetBrains Mono'" in THEME_SOURCE
    assert "'Inter'" in THEME_SOURCE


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


def test_landing_fragment_scopes_styles_and_excludes_a_separate_document():
    fragment = _landing_fragment()
    assert fragment.startswith("<style>")
    assert '<div id="recallx-landing-root">' in fragment
    assert "#recallx-landing-root .hero" in fragment
    assert "body{background:" not in fragment
    assert "<html" not in fragment
    assert "<head>" not in fragment


def test_home_and_workspace_share_the_document_scroll_surface():
    assert '[data-testid="stMain"]' in THEME_SOURCE
    assert "overflow-y: visible !important" in THEME_SOURCE
    assert "overflow-y: auto !important" not in THEME_SOURCE
    assert "background: transparent !important" in THEME_SOURCE


def test_workspace_navigation_uses_live_or_mock_status_chip():
    assert 'st.popover(overall' in PAGE_THEME_SOURCE
    assert 'st.popover("Mock data"' in PAGE_THEME_SOURCE
    assert "_render_status_chip()" in PAGE_THEME_SOURCE
    assert "API healthy" not in PAGE_THEME_SOURCE
    assert "API degraded" not in PAGE_THEME_SOURCE
    assert "API unreachable" not in PAGE_THEME_SOURCE


def test_workspace_pages_share_the_compact_header_and_hero():
    assert ".rx-page-hero h1" in THEME_SOURCE
    assert "--rx-display:" in THEME_SOURCE
    assert "font-family: var(--rx-display)" in THEME_SOURCE
    assert "1560px" in THEME_SOURCE
    assert "stHeader" in THEME_SOURCE
    assert "position: sticky !important" in THEME_SOURCE
    assert "top: 0 !important" in THEME_SOURCE


def test_home_navigation_is_not_rendered_a_second_time_inside_landing():
    assert 'class="rx-legacy-nav"' in LANDING_SOURCE
    assert ".rx-legacy-nav { display: none !important; }" in (ASSETS / "landing.css").read_text(encoding="utf-8")
    assert "rx-company-switcher" in PAGE_THEME_SOURCE
    assert "rx-company-menu" in PAGE_THEME_SOURCE
    assert "aria-pressed" in PAGE_THEME_SOURCE
    assert 'class="rx-footer-brand"' in LANDING_SOURCE
    assert 'href="/?page=home&rx_page=home"' in LANDING_SOURCE


def test_workspace_dock_links_use_canonical_route_and_company_query():
    assert 'href = f"/?page={route}&rx_page={route}&company={slug}"' in PAGE_THEME_SOURCE
    assert 'data-route="{route}"' in PAGE_THEME_SOURCE
    for route in ("overview", "submit", "investigate", "memory"):
        assert route in PAGE_THEME_SOURCE


def test_overview_status_label_is_outside_progress_bar():
    overview = (ROOT / "frontend" / "pages" / "0_Overview.py").read_text(encoding="utf-8")
    assert "rx-status-row" in overview
    assert "st.progress(count / max(1, len(recent_items)))" in overview
    assert "text=f\"{key.replace" not in overview


def test_route_transition_only_runs_on_route_changes():
    assert "rx:last-route" in PALETTE_SOURCE
    assert "animateRouteChange()" in PALETTE_SOURCE
    assert "window.scrollTo({ top: 0" in PALETTE_SOURCE


def test_reduced_motion_is_respected_in_shared_styles_and_particle_runtime():
    assert "@media (prefers-reduced-motion: reduce)" in THEME_SOURCE
    assert "prefers-reduced-motion: reduce" in PARTICLE_SOURCE
    assert "prefers-reduced-motion: reduce" in LANDING_SOURCE
