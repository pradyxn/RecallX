"""Shared RecallX visual system and navigation helpers."""
from pathlib import Path
import os
import streamlit as st

from frontend.services.api_client import APIError, get_api

_CSS_PATH = Path(__file__).resolve().parents[2] / "frontend" / "assets" / "recallx.css"


def apply_theme(active_page: str = "Overview") -> None:
    """Apply the shared indigo-glass theme and render persistent navigation."""
    css = _CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

    pages = [
        ("Home", "app.py"),
        ("Overview", "pages/0_Overview.py"),
        ("Submit incident", "pages/1_Submit_Incident.py"),
        ("AI investigation", "pages/2_AI_Investigation.py"),
        ("Memory explorer", "pages/3_Memory_Explorer.py"),
    ]
    mode = os.getenv("RECALLX_API_MODE", "mock").strip().lower()
    mode_label = "LIVE API" if mode == "real" else "MOCK DATA"

    with st.container(key="rxnav"):
        cols = st.columns(
            [1.15, .68, .88, 1.08, 1.18, 1.17, .78],
            vertical_alignment="center",
        )
        cols[0].markdown('<div class="rx-brand">◈ RecallX</div>', unsafe_allow_html=True)
        for col, (label, target) in zip(cols[1:6], pages):
            if label == active_page:
                col.markdown(
                    f'<div class="rx-nav-active">{label}</div>',
                    unsafe_allow_html=True,
                )
            else:
                col.page_link(target, label=label, use_container_width=True)
        cols[6].markdown(
            f'<div class="rx-mode-badge">{mode_label}</div>',
            unsafe_allow_html=True,
        )

    try:
        names = {c["id"]: c["name"] for c in get_api().get_companies()["items"]}
    except APIError:
        names = {}

    if names:
        current = st.session_state.get("workspace")
        st.session_state["_ws"] = current if current in names else next(iter(names))
        st.session_state["workspace"] = st.session_state["_ws"]
        st.segmented_control(
            "Workspace",
            list(names),
            format_func=names.get,
            key="_ws",
            on_change=lambda: st.session_state.update(
                workspace=st.session_state["_ws"] or st.session_state["workspace"]
            ),
        )


def page_hero(
    eyebrow: str,
    title: str,
    description: str,
    tag: str = "RECALLX PLATFORM",
) -> None:
    """Render a shared glass hero header for internal product pages."""
    label = eyebrow.strip() or tag
    st.markdown(
        f'<section class="rx-page-hero">'
        f'<div class="rx-eyebrow">{label}</div>'
        f'<h1>{title}</h1>'
        f'<p>{description}</p>'
        f'</section>',
        unsafe_allow_html=True,
    )
