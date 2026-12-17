
"""RecallX immersive platform overview."""

import os
import sys
from pathlib import Path

# Ensure the project root is available for Python imports.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from frontend.components.landing import render_landing_page
from frontend.components.theme import _CSS_PATH

st.set_page_config(
    page_title="RecallX | AI Incident Response & Learning",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Keep the shared Streamlit theme available for the operational pages.
st.markdown(
    f"<style>{_CSS_PATH.read_text(encoding='utf-8')}</style>",
    unsafe_allow_html=True,
)

st.markdown(
    """<style>
    [data-testid="stMainBlockContainer"]{max-width:100%!important;padding:0!important}
    [data-testid="stHeader"]{background:rgba(5,10,8,.55)!important;backdrop-filter:blur(18px)}
    [data-testid="stToolbar"]{display:none}
    iframe[title="streamlit_components.v1.html"]{border:0!important}
    </style>""",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("# ◈ RecallX")
    st.caption("AI INCIDENT RESPONSE & LEARNING")

    mode = os.getenv("RECALLX_API_MODE", "mock").strip().lower()

    if mode == "mock":
        st.warning(
            "DEMO / MOCK DATA\n\n"
            "Analysis and memory are simulated. "
            "No real Groq or Hindsight calls are made."
        )
    else:
        st.success("REAL API MODE")

    st.page_link(
        "pages/1_Submit_Incident.py",
        label="Submit incident",
        icon="📝",
    )

    st.page_link(
        "pages/2_AI_Investigation.py",
        label="AI investigation",
        icon="🔍",
    )

    st.page_link(
        "pages/3_Memory_Explorer.py",
        label="Memory explorer",
        icon="🧠",
    )

render_landing_page(height=920)
    