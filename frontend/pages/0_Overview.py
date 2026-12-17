"""RecallX workspace dashboard."""
import streamlit as st

from frontend.components.overview import render_overview

st.set_page_config(page_title="Dashboard | RecallX", page_icon="◈", layout="wide", initial_sidebar_state="collapsed")
render_overview()
