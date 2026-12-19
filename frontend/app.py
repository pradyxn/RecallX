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
    """Apply the shared green palette without injecting a second navigation."""
    palette = {
        "#070816": "#020a05", "#10122a": "#06170a", "#f4f3ff": "#e9f8e9",
        "#aaa9ca": "#8eae91", "#b7a7ff": "#b5f58a", "#a78bfa": "#6dc920",
        "#9b8cff": "#6dc920", "#8876ff": "#22c55e", "#7665ff": "#22c55e",
        "#67e8f9": "#22c55e", "#4639bd": "#0b3119", "#24264a": "#0b3119",
        "#34365f": "#224b26", "#2d3059": "#15391c", "#202343": "#0b3119",
        "#1d2040": "#12351a", "#24204f": "#153e19", "#d5caff": "#c8f5ac",
        "#d7ceff": "#c8f5ac", "#d6ceff": "#c8f5ac", "#3c376e": "#376b2d",
        "#141638": "#09210e", "#0f1027": "#041507", "#c0bfe0": "#b8d0b9",
        "#c4baff": "#c7f6ab", "#c8c6e8": "#acc9ae", "#f3eeff": "#edffea",
        "#f7f4ff": "#f1ffef", "#9fb1a8": "#90ae91", "#4b6a5a": "#345d37",
        "#5b54a1": "#4f8a39",
    }
    for old, new in palette.items():
        source = source.replace(old, new)
    source = re.sub(r'<nav aria-label="Primary">.*?</nav>', "", source, count=1, flags=re.DOTALL)
    source = source.replace("'Oxanium','Arial Narrow',sans-serif", "'Inter',sans-serif")
    source = source.replace("'Oxanium',sans-serif", "'Inter',sans-serif")
    source = re.sub(r'<canvas class="gl[^"]*"[^>]*></canvas>', "", source)
    source = source.replace("Every incident leaves<br>a <span>smarter team</span> behind.",
                            "Every incident leaves<br>a <span>smarter team</span> behind.")
    return source


landing_component.LANDING_HTML = _retone_landing(landing_component.LANDING_HTML)

# The same shared header and bottom dock are used across all five routes.
apply_theme("Home")
landing_component.render_landing_page()
