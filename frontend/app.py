"""RecallX Streamlit entry point."""

import os
import streamlit as st

from frontend.components.theme import apply_theme, page_hero


st.set_page_config(page_title="RecallX | Incident Response", page_icon="◈", layout="wide", initial_sidebar_state="expanded")

mode = os.getenv("RECALLX_API_MODE", "mock").strip().lower()

apply_theme("Overview")
page_hero("PLATFORM OVERVIEW", "Incident response, with institutional memory.", "Turn every incident into evidence your team can use next time.")

st.sidebar.markdown("# ◈ RecallX")
st.sidebar.caption("AI INCIDENT RESPONSE & LEARNING")
if mode == "mock":
    st.sidebar.warning("DEMO / MOCK DATA\n\nAnalysis and memory are simulated. No real Groq or Hindsight calls are made.")
else:
    st.sidebar.success("REAL API MODE")
    st.sidebar.caption("Backend responses are displayed as returned by FastAPI.")

st.markdown('<div class="rx-section-kicker">LIVE WORKFLOW · COMPANY-ISOLATED MEMORY</div>', unsafe_allow_html=True)
st.write("Investigate failures using sanitized evidence, engineer-verified history, and recommendations that stay under human control.")

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Companies", "02", help="TechNova and CloudWorks have isolated memory banks.")
with col2:
    st.metric("Investigation mode", "Memory ON / OFF")
with col3:
    st.metric("Control model", "Engineer-led")

st.divider()
st.markdown('<div class="rx-section-kicker">THREE-STAGE RESPONSE LOOP</div>', unsafe_allow_html=True)
st.subheader("From incident signal to team knowledge")
step1, step2, step3 = st.columns(3, gap="large")
with step1:
    st.markdown('<article class="rx-feature-card rx-reveal-on-scroll"><div class="rx-card-index">01 / INTAKE</div><div class="rx-card-icon">⌁</div><h3>Submit</h3><p>Capture the incident, select its company boundary, and sanitize sensitive log content before it reaches external services.</p><div class="rx-card-link">INCIDENT INTAKE <span>↗</span></div></article>', unsafe_allow_html=True)
with step2:
    st.markdown('<article class="rx-feature-card rx-reveal-on-scroll"><div class="rx-card-index">02 / ANALYSIS</div><div class="rx-card-icon">✳</div><h3>Investigate</h3><p>Compare AI hypotheses with relevant historical evidence. Keep root-cause confirmation and production decisions with the engineer.</p><div class="rx-card-link">AI INVESTIGATION <span>↗</span></div></article>', unsafe_allow_html=True)
with step3:
    st.markdown('<article class="rx-feature-card rx-reveal-on-scroll"><div class="rx-card-index">03 / LEARNING</div><div class="rx-card-icon">◈</div><h3>Learn</h3><p>Record successful, rejected, failed, or modified recommendations so future incidents can use verified team experience.</p><div class="rx-card-link">MEMORY EXPLORER <span>↗</span></div></article>', unsafe_allow_html=True)

st.info("Use the pages in the sidebar to submit an incident, investigate it, or explore company memory.")
