"""Shared RecallX visual system and navigation helpers."""
from pathlib import Path
import os
import streamlit as st

_CSS_PATH = Path(__file__).resolve().parents[2] / "frontend" / "assets" / "recallx.css"


def apply_theme(active_page: str = "Overview") -> None:
    """Apply the shared emerald-glass theme and render persistent navigation."""
    css = _CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

    pages = [
        ("Overview", "app.py"),
        ("Submit incident", "pages/1_Submit_Incident.py"),
        ("AI investigation", "pages/2_AI_Investigation.py"),
        ("Memory explorer", "pages/3_Memory_Explorer.py"),
    ]
    mode = os.getenv("RECALLX_API_MODE", "mock").strip().lower()
    badge = "DEMO / MOCK DATA" if mode == "mock" else "REAL API MODE"
    st.markdown(
        '<div class="rx-topline"><span class="rx-brand-mark">◈</span>'
        '<span class="rx-brand">RECALL<span>X</span></span>'
        '<span class="rx-topline-tag">AI INCIDENT RESPONSE &amp; LEARNING</span>'
        '<span class="rx-topline-spacer"></span>'
        f'<span class="rx-live-indicator">{badge}</span></div>',
        unsafe_allow_html=True,
    )
    nav_cols = st.columns([1, 1.2, 1.25, 1.2, 1.25])
    for col, (label, target) in zip(nav_cols, pages):
        with col:
            if label == active_page:
                st.markdown(f'<div class="rx-nav-active">{label}</div>', unsafe_allow_html=True)
            else:
                st.page_link(target, label=label, use_container_width=True)
    with nav_cols[-1]:
        st.markdown('<div class="rx-nav-status">ENGINEER CONTROLLED</div>', unsafe_allow_html=True)


def page_hero(eyebrow: str, title: str, description: str, tag: str = "RECALLX PLATFORM") -> None:
    """Render a shared glass hero header for internal product pages."""
    st.markdown(
        f'<section class="rx-page-hero rx-reveal">'
        f'<div class="rx-hero-orb"></div>'
        f'<div class="rx-eyebrow">{eyebrow}</div>'
        f'<h1>{title}</h1>'
        f'<p>{description}</p>'
        f'<div class="rx-hero-foot"><span>{tag}</span><span class="rx-hero-foot-dot"></span><span>HUMAN-IN-THE-LOOP</span></div>'
        f'</section>',
        unsafe_allow_html=True,
    )
