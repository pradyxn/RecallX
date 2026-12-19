"""RecallX landing experience and top-level Streamlit route bridge."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from frontend.components import landing as landing_component
from frontend.components.theme import apply_theme

st.set_page_config(
    page_title="RecallX | AI Incident Response & Learning",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

PAGE_ROUTES = {
    "overview": "pages/0_Overview.py",
    "submit": "pages/1_Submit_Incident.py",
    "investigate": "pages/2_AI_Investigation.py",
    "investigation": "pages/2_AI_Investigation.py",
    "memory": "pages/3_Memory_Explorer.py",
}
# `page` is the canonical URL state. `rx_page` remains a compatibility alias
# for links saved in older bookmarks and already-shared demo material.
requested_route = str(
    st.query_params.get("page", st.query_params.get("rx_page", "home"))
).strip().lower() or "home"
if requested_route == "home":
    if st.query_params.get("page") != "home":
        st.query_params["page"] = "home"
    if "rx_page" in st.query_params:
        del st.query_params["rx_page"]
else:
    target_page = PAGE_ROUTES.get(requested_route)
    if target_page:
        if st.query_params.get("page") != requested_route:
            st.query_params["page"] = requested_route
        if "rx_page" in st.query_params:
            del st.query_params["rx_page"]
        st.switch_page(target_page)
    elif "rx_page" in st.query_params:
        del st.query_params["rx_page"]


def _retone_landing(source: str) -> str:
    """Return the landing source unchanged; colors come from shared CSS tokens."""
    return source


landing_component.LANDING_HTML = _retone_landing(landing_component.LANDING_HTML)

# The same shared header and bottom dock are used across all five routes.
apply_theme("Home")
landing_component.render_landing_page()
