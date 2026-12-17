"""RecallX immersive platform overview."""
import os
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from frontend.components.landing import render_landing_page
from frontend.components.theme import _CSS_PATH
from frontend.services.api_client import APIError, get_api


st.set_page_config(
    page_title="RecallX | AI Incident Response & Learning",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# The landing page lives inside an HTML iframe. Route its calls back through
# Streamlit's page registry instead of guessing legacy multipage URL slugs.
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

# Keep the shared Streamlit theme available for the operational pages.
st.markdown(f"<style>{_CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
st.markdown(
    """<style>
    [data-testid="stMainBlockContainer"]{max-width:100%!important;padding:0!important}
    [data-testid="stHeader"]{display:none}
    [data-testid="stMain"]{overflow:hidden}
    [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:0}
    iframe{display:block;border:0!important;height:100vh!important;height:100dvh!important}
    .st-key-rx-home-navigation{
        position:sticky;top:0;z-index:1000;padding:10px 18px;
        background:rgba(3,5,4,.96);border-bottom:1px solid #1d2a23;
        backdrop-filter:blur(16px);
    }
    </style>""",
    unsafe_allow_html=True,
)

# Native Streamlit page links remain functional even when the sidebar/header
# is hidden for the immersive landing experience.
with st.container(key="rx-home-navigation"):
    nav = st.columns([1.15, 1, 1.25, 1.4, 1.35], vertical_alignment="center")
    nav[0].markdown("**◈ RecallX**")
    nav[1].page_link("pages/0_Overview.py", label="Overview", use_container_width=True)
    nav[2].page_link("pages/1_Submit_Incident.py", label="Submit incident", use_container_width=True)
    nav[3].page_link("pages/2_AI_Investigation.py", label="AI investigation", use_container_width=True)
    nav[4].page_link("pages/3_Memory_Explorer.py", label="Memory explorer", use_container_width=True)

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

try:
    backend_health = get_api().health()
    if backend_health.get("status") == "ok":
        st.caption("Backend connection: healthy")
    else:
        st.warning("Backend connection: unexpected health response.")
except APIError as exc:
    st.warning(f"Backend connection unavailable ({exc.code}): {exc}")

render_landing_page(height=920)
