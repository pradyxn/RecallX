"""RecallX immersive platform overview."""
import os
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from frontend.components.landing import render_landing_page
from frontend.components.theme import _CSS_PATH


st.set_page_config(
    page_title="RecallX | AI Incident Response & Learning",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# The landing page is hosted in an iframe. Its primary calls-to-action use
# top-level query links handled here and switched through Streamlit's registry.
PAGE_ROUTES = {
    "overview": "pages/0_Overview.py",
    "submit": "pages/1_Submit_Incident.py",
    "investigation": "pages/2_AI_Investigation.py",
    "memory": "pages/3_Memory_Explorer.py",
}
requested_route = st.query_params.get("rx_page", "")
target_page = PAGE_ROUTES.get(str(requested_route).strip().lower())
if target_page:
    del st.query_params["rx_page"]
    st.switch_page(target_page)
elif requested_route:
    del st.query_params["rx_page"]

# Keep the landing as the single visual navigation surface. Do not add a
# second Streamlit toolbar above it: the original pill navbar is part of the
# landing design and all navigation actions are routed through PAGE_ROUTES.
st.markdown(f"<style>{_CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
st.markdown(
    """<style>
    [data-testid="stMainBlockContainer"]{max-width:100%!important;padding:0!important}
    [data-testid="stHeader"]{display:none}
    [data-testid="stMain"]{overflow:hidden}
    iframe{display:block;border:0!important;height:100vh!important;height:100dvh!important}
    </style>""",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("# ◈ RecallX")
    st.caption("AI INCIDENT RESPONSE & LEARNING")
    mode = os.getenv("RECALLX_API_MODE", "mock").strip().lower()
    if mode == "mock":
        st.warning("DEMO / MOCK DATA\n\nAnalysis and memory are simulated. No real Groq or Hindsight calls are made.")
    else:
        st.success("REAL API MODE")
    st.page_link("pages/0_Overview.py", label="Overview")
    st.page_link("pages/1_Submit_Incident.py", label="Submit incident", icon="📝")
    st.page_link("pages/2_AI_Investigation.py", label="AI investigation", icon="🔍")
    st.page_link("pages/3_Memory_Explorer.py", label="Memory explorer", icon="🧠")

render_landing_page(height=920)
