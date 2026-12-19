"""Shared RecallX shell, workspace selector, and unified page navigation."""

from __future__ import annotations

from html import escape
from pathlib import Path
import os
import time

import streamlit as st

from frontend.services.api_client import APIError, get_companies_cached, get_health_cached
from frontend.components.navigation_state import resolve_workspace, workspace_query_slug

ROOT = Path(__file__).resolve().parents[2]
_CSS_PATH = ROOT / "frontend" / "assets" / "recallx.css"
_FX_PATH = ROOT / "frontend" / "assets" / "fx" / "particles.js"
_PALETTE_PATH = ROOT / "frontend" / "assets" / "fx" / "palette.js"

PAGES = (
    ("Home", "home", "M3 11.5 12 4l9 7.5M5.5 10v10h13V10M9 20v-6h6v6"),
    ("Overview", "overview", "M3 3h8v8H3zM13 3h8v5h-8zM13 10h8v11h-8zM3 13h8v8H3z"),
    ("Submit", "submit", "M12 5v14M5 12h14"),
    ("Investigate", "investigate", "M3 12h4l3-8 4 16 3-8h4"),
    ("Memory", "memory", "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"),
)


@st.cache_resource(show_spinner=False)
def _read_css() -> str:
    return _CSS_PATH.read_text(encoding="utf-8")


@st.cache_resource(show_spinner=False)
def _read_fx() -> str:
    return _FX_PATH.read_text(encoding="utf-8") if _FX_PATH.exists() else ""


@st.cache_resource(show_spinner=False)
def _read_palette() -> str:
    return _PALETTE_PATH.read_text(encoding="utf-8") if _PALETTE_PATH.exists() else ""


def inject_assets() -> None:
    """Load global styles and one-time document-level interaction runtimes."""
    st.markdown(f"<style>{_read_css()}</style>", unsafe_allow_html=True)
    for script in (_read_fx(), _read_palette()):
        if script:
            st.html(f"<script>{script}</script>", unsafe_allow_javascript=True)


def _mode() -> str:
    return os.getenv("RECALLX_API_MODE", "mock").strip().lower()


def _service_state(value: object) -> str:
    if isinstance(value, dict):
        return str(value.get("status") or value.get("state") or "unknown").lower()
    return "unknown"


def _render_status_chip() -> None:
    mode = _mode()
    if mode == "mock":
        with st.popover("Mock data", use_container_width=False):
            st.markdown("**Synthetic demonstration data**")
            st.caption("No Groq or Hindsight requests are made in mock mode.")
        return

    now = time.strftime("%H:%M:%S")
    groq_state = hindsight_state = database_state = "unknown"
    try:
        health = get_health_cached(
            mode,
            os.getenv("FRONTEND_BACKEND_URL", "http://127.0.0.1:8000").rstrip("/"),
            os.getenv("RECALLX_SHARED_ACCESS_TOKEN", ""),
        )
        groq_state = _service_state(health.get("groq"))
        hindsight_state = _service_state(health.get("hindsight"))
        database_state = _service_state(health.get("db"))
        now = str(health.get("checked_at") or now)
    except APIError:
        pass

    overall = "Live" if groq_state in {"configured", "connected", "healthy", "ok"} else "Live · limited"
    with st.popover(overall, use_container_width=False):
        st.markdown("**Service configuration**")
        st.markdown(f"- Groq: **{groq_state.title()}**")
        st.markdown(f"- Hindsight: **{hindsight_state.title()}**")
        st.markdown(f"- Database: **{database_state.title()}**")
        st.caption(f"Last checked: {now}")


def _svg_icon(path_data: str) -> str:
    return (
        '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" '
        'stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true">'
        f'<path d="{escape(path_data)}"/></svg>'
    )


def _render_dock(active_page: str) -> None:
    """Render the same centered navigation pill in the shared header on every page."""
    slug = workspace_query_slug(
        next(
            (str(item.get("name")) for item in st.session_state.get("_rx_companies", [])
             if str(item.get("id")) == str(st.session_state.get("workspace"))),
            "technova",
        )
    )
    links = []
    active = active_page.strip().lower()
    for label, route, icon_path in PAGES:
        selected = route == active or (route == "investigate" and active == "investigation")
        classes = "rx-nav-link is-active" if selected else "rx-nav-link"
        aria = ' aria-current="page"' if selected else ""
        href = f"/?page={route}&rx_page={route}&company={slug}"
        links.append(
            f'<a class="{classes}" data-route="{route}" href="{href}" target="_self"{aria}>'
            f'{_svg_icon(icon_path)}<span>{escape(label)}</span></a>'
        )
    st.markdown(
        '<nav class="rx-global-nav" aria-label="Primary navigation" '
        f'data-current-page="{escape(active)}">'
        '<span class="rx-nav-indicator" aria-hidden="true"></span>'
        + "".join(links)
        + "</nav>",
        unsafe_allow_html=True,
    )


def _render_workspace(companies: list[dict]) -> None:
    """Render a URL-backed company switcher so browser history restores selection."""
    if not companies:
        return
    names = {str(item["id"]): str(item["name"]) for item in companies}
    selected = resolve_workspace(
        st.session_state.get("workspace"),
        names,
        st.query_params.get("company"),
    )
    if selected is None:
        return
    st.session_state["workspace"] = selected
    route = str(st.query_params.get("page") or st.session_state.get("rx_current_page") or "home")
    route = "investigate" if route == "investigation" else route
    route_alias = "investigation" if route == "investigate" else route
    links = []
    menu_links = []
    for company_id, name in names.items():
        slug = workspace_query_slug(name)
        active = company_id == selected
        classes = "rx-company-link is-active" if active else "rx-company-link"
        aria = ' aria-pressed="true"' if active else ' aria-pressed="false"'
        href = f"/?page={escape(route)}&rx_page={escape(route_alias)}&company={escape(slug)}"
        link = f'<a class="{classes}" href="{href}" target="_self"{aria}>{escape(name)}</a>'
        links.append(link)
        menu_links.append(
            f'<a class="rx-company-menu-link" href="{href}" target="_self"{aria}>'
            f'{escape(name)}</a>'
        )
    st.markdown(
        '<div class="rx-company-controls">'
        '<div class="rx-company-switcher" role="group" aria-label="Company workspace">'
        + "".join(links)
        + "</div>"
        '<details class="rx-company-menu">'
        f'<summary>{escape(names[selected])}</summary>'
        '<div class="rx-company-menu-list">'
        + "".join(menu_links)
        + "</div></details></div>",
        unsafe_allow_html=True,
    )


def apply_theme(active_page: str = "Overview") -> None:
    """Apply a single, stable shell to Home and every operational workspace."""
    inject_assets()
    active = active_page.strip().lower()
    route = "investigate" if active == "investigation" else active
    st.session_state["rx_current_page"] = route
    if st.query_params.get("page") != route:
        st.query_params["page"] = route

    mode = _mode()
    base_url = os.getenv("FRONTEND_BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
    try:
        companies = get_companies_cached(
            mode, base_url, os.getenv("RECALLX_SHARED_ACCESS_TOKEN", "")
        )
    except APIError:
        companies = []
    st.session_state["_rx_companies"] = companies
    company_names = {str(item["id"]): str(item["name"]) for item in companies}
    selected_company = resolve_workspace(
        st.session_state.get("workspace"),
        company_names,
        st.query_params.get("company"),
    )
    if selected_company:
        st.session_state["workspace"] = selected_company
        company_slug = workspace_query_slug(company_names[selected_company])
        if st.query_params.get("company") != company_slug:
            st.query_params["company"] = company_slug

    with st.container(key="rx-topbar"):
        left, middle, right = st.columns([1.45, 2.9, 2.0], gap="medium", vertical_alignment="center")
        with left:
            selected_company_name = company_names.get(str(st.session_state.get("workspace")), "CloudWorks")
            selected_company_slug = workspace_query_slug(selected_company_name)
            st.markdown(
                '<a class="rx-brand-link" href="/?page=home&company='
                + escape(selected_company_slug)
                + '" target="_self" aria-label="RecallX Home">'
                '<span class="rx-brand">RECALL<span>X</span></span></a>'
                '<div class="rx-brand-subtitle">Incident response / organizational memory</div>',
                unsafe_allow_html=True,
            )
        with middle:
            _render_dock(active_page)
        with right:
            controls = st.columns([1.75, .8], gap="small", vertical_alignment="center")
            with controls[0]:
                _render_workspace(companies)
            with controls[1]:
                _render_status_chip()


def page_hero(eyebrow: str, title: str, description: str, tag: str = "RecallX") -> None:
    heading = escape(title)
    copy = escape(description)
    st.markdown(
        '<section class="rx-page-hero">'
        f'<h1>{heading}</h1><p>{copy}</p>'
        "</section>",
        unsafe_allow_html=True,
    )
