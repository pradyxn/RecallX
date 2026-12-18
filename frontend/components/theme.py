"""Shared RecallX green-glass visual system and navigation."""

from __future__ import annotations

from html import escape
from pathlib import Path
import os

import streamlit as st

from frontend.services.api_client import (
    APIError,
    get_api,
    get_companies_cached,
    get_health_cached,
)

ROOT = Path(__file__).resolve().parents[2]
_CSS_PATH = ROOT / "frontend" / "assets" / "recallx.css"
_FX_PATH = ROOT / "frontend" / "assets" / "fx" / "particles.js"
_PALETTE_PATH = ROOT / "frontend" / "assets" / "fx" / "palette.js"
_LANDING_FX_PATH = ROOT / "frontend" / "assets" / "fx" / "landing.js"

PAGES = (
    ("Home", "app.py", "⌂"),
    ("Overview", "pages/0_Overview.py", "◫"),
    ("Submit", "pages/1_Submit_Incident.py", "+"),
    ("Investigate", "pages/2_AI_Investigation.py", "⌁"),
    ("Memory", "pages/3_Memory_Explorer.py", "◎"),
)


@st.cache_resource(show_spinner=False)
def _read_css() -> str:
    """Read the global stylesheet once for the life of the process."""
    return _CSS_PATH.read_text(encoding="utf-8")


@st.cache_resource(show_spinner=False)
def _read_fx() -> str:
    """Read the persistent background runtime once for the life of the process."""
    return _FX_PATH.read_text(encoding="utf-8") if _FX_PATH.exists() else ""


@st.cache_resource(show_spinner=False)
def _read_landing_fx() -> str:
    """Read landing-only interactions once; the JS guards against reruns."""
    return _LANDING_FX_PATH.read_text(encoding="utf-8") if _LANDING_FX_PATH.exists() else ""


@st.cache_resource(show_spinner=False)
def _read_palette() -> str:
    """Read the keyboard palette runtime once for the life of the process."""
    return _PALETTE_PATH.read_text(encoding="utf-8") if _PALETTE_PATH.exists() else ""


def inject_assets() -> None:
    """Install shared styling and guarded browser interaction assets."""
    st.markdown(f"<style>{_read_css()}</style>", unsafe_allow_html=True)
    for script in (_read_fx(), _read_palette(), _read_landing_fx()):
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
    label = "MOCK · SYNTHETIC" if mode == "mock" else "LIVE · HEALTH CHECK"
    try:
        health = get_health_cached(
            mode,
            os.getenv("FRONTEND_BACKEND_URL", "http://127.0.0.1:8000").rstrip("/"),
            os.getenv("RECALLX_SHARED_ACCESS_TOKEN", ""),
        )
        groq_state = _service_state(health.get("groq"))
        hindsight_state = _service_state(health.get("hindsight"))
        db_state = _service_state(health.get("db"))
        if mode != "mock":
            label = f"LIVE · G:{groq_state.upper()} H:{hindsight_state.upper()}"
        checked = health.get("checked_at") or "Cached health result"
        details = (
            f"Database: {db_state.upper()}\n"
            f"Groq: {groq_state.upper()}\n"
            f"Hindsight: {hindsight_state.upper()}\n"
            f"Checked: {checked}"
        )
    except APIError as exc:
        details = f"Backend health is unavailable. {exc}"
        groq_state = hindsight_state = "unknown"
        if mode != "mock":
            label = "LIVE · HEALTH UNKNOWN"

    with st.popover(label, use_container_width=False):
        st.markdown("**System status**")
        st.caption("Mock responses are synthetic; live status is read from FastAPI.")
        st.code(details, language="text")
        if mode == "mock":
            st.info("No real Groq or Hindsight calls are made in mock mode.")


def _render_dock(active_page: str) -> None:
    with st.container(key="rxdock"):
        columns = st.columns([1, 1, 1, 1, 1], gap="small")
        for column, (label, target, icon) in zip(columns, PAGES):
            with column:
                if label.lower() == active_page.lower():
                    st.markdown(
                        f'<div class="rx-dock-active" aria-current="page">'
                        f'<span class="rx-dock-icon">{escape(icon)}</span>'
                        f'<span>{escape(label)}</span><i></i></div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.page_link(target, label=f"{icon}  {label}", use_container_width=True)


def apply_theme(active_page: str = "Overview") -> None:
    """Apply shared theme, cached workspace metadata and one global page dock."""
    inject_assets()
    is_home = active_page.lower() == "home"

    with st.container(key="rx-topbar"):
        left, middle, right = st.columns([1.15, 3.8, 1.15], vertical_alignment="center")
        with left:
            st.markdown('<div class="rx-brand">RECALL<span>X</span></div>', unsafe_allow_html=True)
        with middle:
            st.markdown(
                '<div class="rx-topline">INCIDENT RESPONSE  /  ORGANIZATIONAL MEMORY</div>',
                unsafe_allow_html=True,
            )
        with right:
            _render_status_chip()

    mode = _mode()
    base_url = os.getenv("FRONTEND_BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
    try:
        companies = get_companies_cached(mode, base_url, os.getenv("RECALLX_SHARED_ACCESS_TOKEN", ""))
    except APIError:
        companies = []

    if companies:
        names = {str(item["id"]): str(item["name"]) for item in companies}
        current = st.session_state.get("workspace")
        if current not in names:
            current = next(iter(names))
        if st.session_state.get("_rx_workspace") != current:
            st.session_state["_rx_workspace"] = current
        st.session_state["workspace"] = current
        selected = st.segmented_control(
            "COMPANY WORKSPACE",
            options=list(names),
            format_func=names.get,
            key="_rx_workspace",
            label_visibility="collapsed",
        )
        if selected:
            st.session_state["workspace"] = selected

    if not is_home:
        _render_dock(active_page)


def page_hero(
    eyebrow: str,
    title: str,
    description: str,
    tag: str = "RECALLX PLATFORM",
) -> None:
    """Render a consistent green-accented hero header for internal pages."""
    label = escape(eyebrow.strip() or tag)
    heading = escape(title)
    copy = escape(description)
    st.markdown(
        '<section class="rx-page-hero">'
        f'<div class="rx-eyebrow">| {label} |</div>'
        f'<h1>{heading}</h1>'
        f'<p>{copy}</p>'
        '</section>',
        unsafe_allow_html=True,
    )
