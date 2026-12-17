"""Shared RecallX dashboard shell and theme helpers."""
from html import escape
from pathlib import Path
import os

import streamlit as st

from frontend.services.api_client import APIError, get_api

_CSS_PATH = Path(__file__).resolve().parents[2] / "frontend" / "assets" / "recallx.css"

_PAGES = [
    ("Dashboard", "pages/0_Overview.py", ":material/dashboard:", "dashboard"),
    ("Submit incident", "pages/1_Submit_Incident.py", ":material/add_box:", "submit"),
    ("AI investigation", "pages/2_AI_Investigation.py", ":material/troubleshoot:", "investigation"),
    ("Memory explorer", "pages/3_Memory_Explorer.py", ":material/psychology:", "memory"),
]


def _mode_pill() -> str:
    mode = os.getenv("RECALLX_API_MODE", "mock").strip().lower()
    is_mock = mode == "mock"
    label = "DEMO / MOCK DATA" if is_mock else "REAL API MODE"
    klass = "rx-mode-pill" if is_mock else "rx-mode-pill rx-real"
    return f'<div class="{klass}"><span class="rx-status-dot"></span>{label}</div>'


def apply_theme(active_page: str = "Dashboard") -> None:
    """Apply the shared dark dashboard theme and persistent product navigation."""
    css = _CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

    with st.container(key="rxsidebar"):
        st.markdown(
            '<div class="rx-brand"><span class="rx-brand-mark">◈</span>'
            '<span class="rx-brand-word">RECALLX</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="rx-nav-heading">INCIDENT RESPONSE</div>', unsafe_allow_html=True)
        for label, target, icon, short in _PAGES:
            if label == active_page:
                icon_name = icon.removeprefix(":material/").removesuffix(":")
                st.markdown(
                    f'<div class="rx-nav-active"><span class="material-symbols-rounded">{escape(icon_name)}</span>'
                    f'<span class="rx-nav-label">{escape(label)}</span></div>',
                    unsafe_allow_html=True,
                )
            else:
                st.page_link(target, label=label, icon=icon)
        st.markdown('<div class="rx-sidebar-spacer"></div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="rx-memory-card"><div class="rx-overline">WORKSPACE MEMORY</div>'
            '<div class="rx-memory-count">Private by team</div>'
            '<div class="rx-memory-note"><span class="rx-memory-dot">●</span>Historical context stays company-scoped.</div></div>'
            '<div class="rx-sidebar-foot">HUMAN VERIFIED · ENGINEER CONTROLLED</div>',
            unsafe_allow_html=True,
        )

    try:
        companies = get_api().get_companies().get("items", [])
        names = {c["id"]: c.get("name", c["id"]) for c in companies}
    except (APIError, KeyError, TypeError):
        names = {}

    with st.container(key="rxtopbar"):
        left, company_col, status_col = st.columns([1.15, 1.4, .9], vertical_alignment="center")
        left.markdown(
            '<div class="rx-top-label">RecallX workspace</div><div class="rx-top-title">Incident intelligence</div>',
            unsafe_allow_html=True,
        )
        if names:
            current = st.session_state.get("workspace")
            selected = current if current in names else next(iter(names))
            if st.session_state.get("rx_company_select") not in names:
                st.session_state["rx_company_select"] = selected
            with company_col:
                chosen = st.selectbox(
                    "Company",
                    list(names),
                    format_func=names.get,
                    key="rx_company_select",
                    label_visibility="collapsed",
                )
            st.session_state["workspace"] = chosen
        else:
            company_col.markdown('<div class="rx-top-title">Company workspace</div>', unsafe_allow_html=True)
        status_col.markdown(_mode_pill(), unsafe_allow_html=True)


def page_hero(eyebrow: str, title: str, description: str, tag: str = "RECALLX PLATFORM") -> None:
    """Render a compact heading that matches the dashboard shell."""
    label = eyebrow or tag
    st.markdown(
        '<section class="rx-page-hero">'
        f'<div class="rx-eyebrow"><span class="rx-eyebrow-dot"></span>{escape(label.upper())}</div>'
        f'<h1>{escape(title)}</h1>'
        f'<p>{escape(description)}</p>'
        '</section>',
        unsafe_allow_html=True,
    )
