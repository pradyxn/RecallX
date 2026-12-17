"""RecallX dashboard entry point."""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from frontend.components.overview import render_overview

st.set_page_config(
    page_title="RecallX | Incident Response & Learning",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="collapsed",
)
render_overview()
