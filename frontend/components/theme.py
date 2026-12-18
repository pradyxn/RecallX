"""Shared RecallX visual system, persistent workspace and single navigation dock."""

from __future__ import annotations

from html import escape
from pathlib import Path
import os
import time

import streamlit as st

from frontend.services.api_client import APIError, get_companies_cached, get_health_cached

ROOT = Path(__file__).resolve().parents[2]
_CSS_PATH = ROOT / "frontend" / "assets" / "recallx.css"
_FX_PATH = ROOT / "frontend" / "assets" / "fx" / "particles.js"
_PALETTE_PATH = ROOT / "frontend" / "assets" / "fx" / "palette.js"
_LANDING_FX_PATH = ROOT / "frontend" / "assets" / "fx" / "landing.js"

PAGES = (
    ("Home", "app.py", "M0 3h20M3 3v18h18V3"),
    ("Overview", "pages/0_Overview.py", "M3 3h8v8H3zM13 3h8v5h-8zM13 10h8v11h-8zM3 13h8v8H3z"),
    ("Submit", "pages/1_Submit_Incident.py", "M12 5v14M5 12h14"),
    ("Investigate", "pages/2_AI_Investigation.py", "M3 12h4l3-8 4 16 3-8h4"),
    ("Memory", "pages/3_Memory_Explorer.py", "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"),
)


@st.cache_resource(show_spinner=False)
def _read_css() -> str:
    return _CSS_PATH.read_text(encoding="utf-8")


@st.cache_resource(show_spinner=False)
def _read_fx() -> str:
    return _FX_PATH.read_text(encoding="utf-8") if _FX_PATH.exists() else ""


@st.cache_resource(show_spinner=False)
def _read_landing_fx() -> str:
    return _LANDING_FX_PATH.read_text(encoding="utf-8") if _LANDING_FX_PATH.exists() else ""


@st.cache_resource(show_spinner=False)
def _read_palette() -> str:
    path = ROOT / "frontend" / "assets" / "fx" / "palette.js"
    return path.read_text(encoding="utf-8") if path.exists() else ""


def inject_assets() -> None:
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
    groq_state = hindsight_state = "unknown"
    database_state = "unknown"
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
        st.markdown("**Service connectivity**")
        st.markdown(f"- Groq: **{groq_state.title()}**")
        st.markdown(f"- Hindsight: **{hindsight_state.title()}**")
        st.markdown(f"- Database: **{database_state.title()}**")
        st.caption(f"Last checked: {now}")


def _svg_icon(path_data: str) -> str:
    return (
        '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" '
        'stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true">'
        f'<path d="{escape(path_data)}"/></svg>'
    )


def _render_dock(active_page: str) -> None:
    with st.container(key="rxdock"):
        columns = st.columns([1, 1, 1, 1, 1], gap="small")
        for column, (label, target, icon_path) in zip(columns, PAGES):
            with column:
                if label.lower() == active_page.lower():
                    st.markdown(
                        f'<div class="rx-dock-active" aria-current="page">'
                        f'{_svg_icon(icon_path)}<span>{escape(label)}</span><i></i></div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f'<a class="rx-dock-link" href="/{target}" target="_self">'
                        f'{_svg_icon(icon_path)}<span>{escape(label)}</span></a>',
                        unsafe_allow_html=True,
                    )


def _render_workspace(companies: list[dict]) -> None:
    if not companies:
        return
    names = {str(item["id"]): str(item["name"]) for item in companies}
    query_value = st.query_params.get("company")
    query_value = str(query_value).strip().lower() if query_value else ""
    query_mapping = {key.lower(): key for key in names}
    company_name_mapping = {value.lower(): key for key, value in names.items()}
    current = st.session_state.get("workspace")
    if query_value in query_mapping:
        current = query_mapping[query_value]
    elif query_value in company_name_mapping:
        current = company_name_mapping[query_value]
    if current not in names:
        current = next(iter(names))
    st.session_state["workspace"] = current
    options = list(names)
    if st.session_state.get("_rx_workspace") not in options:
        st.session_state["_rx_workspace"] = current
    selected = st.segmented_control(
        "Company",
        options=options,
        format_func=names.get,
        key="_rx_workspace",
        label_visibility="collapsed",
    )
    selected = selected if selected in names else st.session_state["workspace"]
    st.session_state["workspace"] = selected
    slug = names[selected].strip().lower().replace(" ", "")
    if st.query_params.get("company") != slug:
        st.query_params["company"] = slug


def apply_theme(active_page: str = "Overview") -> None:
    inject_assets()
    is_home = active_page.lower() == "home"
    with st.container(key="rx-topbar"):
        left, middle, right = st.columns([1.1, 2.8, 1.3], vertical_alignment="center")
        with left:
            st.markdown('<div class="rx-brand">RECALL<span>X</span></div>', unsafe_allow_html=True)
        with middle:
            st.markdown('<div class="rx-topline">Incident response / organizational memory</div>', unsafe_allow_html=True)
        with right:
            _render_status_chip()

    if not is_home:
        mode = _mode()
        base_url = os.getenv("FRONTEND_BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
        try:
            companies = get_companies_cached(mode, base_url, os.getenv("RECALLX_SHARED_ACCESS_TOKEN", ""))
        except APIError:
            companies = []
        _render_workspace(companies)
        _render_dock(active_page)


def page_hero(eyebrow: str, title: str, description: str, tag: str = "RecallX") -> None:
    heading = escape(title)
    copy = escape(description)
    st.markdown(
        '<section class="rx-page-hero">'
        f'<h1>{heading}</h1><p>{copy}</p>'
        '</section>',
        unsafe_allow_html=True,
    )
