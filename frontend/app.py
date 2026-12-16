"""RecallX Streamlit entry point."""

import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="RecallX | Incident Response", page_icon="◈", layout="wide", initial_sidebar_state="expanded")

mode = os.getenv("RECALLX_API_MODE", "mock").strip().lower()

st.sidebar.markdown("# ◈ RecallX")
st.sidebar.caption("AI INCIDENT RESPONSE & LEARNING")
if mode == "mock":
    st.sidebar.warning("DEMO / MOCK DATA\n\nAnalysis and memory are simulated. No real Groq or Hindsight calls are made.")
else:
    st.sidebar.success("REAL API MODE")
    st.sidebar.caption("Backend responses are displayed as returned by FastAPI.")

st.title("Incident response, with institutional memory.")
st.write("Investigate failures using sanitized evidence, engineer-verified history, and recommendations that stay under human control.")

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Companies", "02", help="TechNova and CloudWorks have isolated memory banks.")
with col2:
    st.metric("Investigation mode", "Memory ON / OFF")
with col3:
    st.metric("Control model", "Engineer-led")

st.divider()
st.subheader("Workflow")
step1, step2, step3 = st.columns(3)
with step1:
    st.markdown("### 01 · Submit")
    st.write("Choose a company and send a synthetic incident or sanitized log file through the backend Privacy Guard.")
with step2:
    st.markdown("### 02 · Investigate")
    st.write("Review AI hypotheses, retrieved historical evidence, and investigation steps. Root causes remain unconfirmed until verified.")
with step3:
    st.markdown("### 03 · Learn")
    st.write("Record what happened. Successful and unsuccessful outcomes are stored with their context for future recall.")

st.info("Use the pages in the sidebar to submit an incident, investigate it, or explore company memory.")
