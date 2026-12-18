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
    "investigation": "pages/2_AI_Investigation.py",
    "memory": "pages/3_Memory_Explorer.py",
}
requested_route = str(st.query_params.get("rx_page", "")).strip().lower()
target_page = PAGE_ROUTES.get(requested_route)
if target_page:
    del st.query_params["rx_page"]
    st.switch_page(target_page)
elif requested_route:
    del st.query_params["rx_page"]


def _retone_landing(source: str) -> str:
    """Adapt the trusted landing template to the shared green RecallX system."""
    palette = {
        "#070816": "#020a05",
        "#10122a": "#06170a",
        "#f4f3ff": "#e9f8e9",
        "#aaa9ca": "#8eae91",
        "#b7a7ff": "#b5f58a",
        "#a78bfa": "#6dc920",
        "#9b8cff": "#6dc920",
        "#8876ff": "#22c55e",
        "#7665ff": "#22c55e",
        "#67e8f9": "#22c55e",
        "#4639bd": "#0b3119",
        "#24264a": "#0b3119",
        "#34365f": "#224b26",
        "#2d3059": "#15391c",
        "#202343": "#0b3119",
        "#1d2040": "#12351a",
        "#24204f": "#153e19",
        "#d5caff": "#c8f5ac",
        "#d7ceff": "#c8f5ac",
        "#d6ceff": "#c8f5ac",
        "#3c376e": "#376b2d",
        "#141638": "#09210e",
        "#0f1027": "#041507",
        "#c0bfe0": "#b8d0b9",
        "#c4baff": "#c7f6ab",
        "#c8c6e8": "#acc9ae",
        "#f3eeff": "#edffea",
        "#f7f4ff": "#f1ffef",
        "#9fb1a8": "#90ae91",
        "#4b6a5a": "#345d37",
        "#5b54a1": "#4f8a39",
        "#6256d940": "rgba(109,201,32,.16)",
    }
    for old, new in palette.items():
        source = source.replace(old, new)
    source = re.sub(
        r'<nav aria-label="Primary">.*?</nav>',
        '<nav aria-label="Primary"><b>RecallX</b><span class="links">'
        '<a href="/" target="_top">Home</a>'
        '<a href="/?rx_page=overview" target="_top">Overview</a>'
        '<a href="/?rx_page=submit" target="_top">Submit</a>'
        '<a href="/?rx_page=investigation" target="_top">Investigate</a>'
        '<a href="/?rx_page=memory" target="_top">Memory</a>'
        '</span></nav>',
        source,
        count=1,
        flags=re.DOTALL,
    )
    source = source.replace("'Oxanium','Arial Narrow',sans-serif", "'Inter',sans-serif")
    source = source.replace("'Oxanium',sans-serif", "'Inter',sans-serif")
    source = re.sub(r"\.arc\{[^{}]*\}", ".arc{display:none}", source)
    source = re.sub(r"\.disc\{[^{}]*\}", ".disc{display:none}", source)
    # The persistent WebGL memory core replaces the old software torus canvases.
    source = re.sub(
        r'<canvas class="gl[^"]*"[^>]*></canvas>',
        '<div class="rx-core-spark" aria-hidden="true"></div>',
        source,
    )
    dock_css = """
    #recallx-landing-root nav {
      position: fixed !important; top: auto !important; bottom: 18px !important;
      left: 50% !important; transform: translateX(-50%) !important;
      z-index: 9998 !important; width: min(660px, calc(100vw - 28px)) !important;
      margin: 0 !important; padding: 6px 8px 6px 18px !important;
      border-color: rgba(120,255,140,.22) !important;
      background: rgba(2,16,5,.82) !important;
      box-shadow: 0 15px 55px #0009, 0 0 34px rgba(34,197,94,.10) !important;
    }
    #recallx-landing-root .rx-core-spark {
      width: min(440px, 78vw); height: 250px; margin: 0 auto;
      background: radial-gradient(ellipse, rgba(109,201,32,.09), transparent 68%);
      pointer-events: none;
    }
    #recallx-landing-root nav .links { display:flex !important; gap:4px !important; flex:1; justify-content:space-around; }
    #recallx-landing-root nav .links a { padding:8px 12px; border-radius:999px; color:#8eae91; font:500 .72rem 'Inter',sans-serif; white-space:nowrap; }
    #recallx-landing-root nav .links a:hover { color:#e9f8e9; background:rgba(109,201,32,.12); }
    @media(max-width:720px) {
      #recallx-landing-root nav { bottom: 8px !important; width: calc(100vw - 18px) !important; padding:5px 6px !important; }
      #recallx-landing-root nav b { display:none; }
      #recallx-landing-root nav .links { gap:0 !important; }
      #recallx-landing-root nav .links a { padding:8px 7px; font-size:.61rem; }
    }
    @media(prefers-reduced-motion:reduce) {
      #recallx-landing-root nav { position: relative !important; bottom: auto !important; left: auto !important; transform: none !important; }
    }
    """
    return source.replace("</style>", dock_css + "</style>")


landing_component.LANDING_HTML = _retone_landing(landing_component.LANDING_HTML)

# One shared status/header component; the landing template supplies the bottom dock.
apply_theme("Home")
landing_component.render_landing_page()
