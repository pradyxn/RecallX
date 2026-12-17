"""Incident submission page."""

import os
import streamlit as st

from frontend.components.theme import apply_theme, page_hero

from frontend.services.api_client import APIError, get_api
from frontend.services.validation import MAX_UPLOAD_BYTES, decode_log_upload, validate_incident_fields

st.set_page_config(page_title="Submit Incident | RecallX", page_icon="◈", layout="wide")

apply_theme("Submit incident")
page_hero("INCIDENT INTAKE", "Submit an incident.", "Capture the signal, sanitize sensitive details, and start an engineer-led investigation.")


mode = os.getenv("RECALLX_API_MODE", "mock").lower()
if mode == "mock":
    st.warning("DEMO / MOCK DATA — submission, redaction preview, analysis, and memory are simulated.")

api = get_api()

try:
    companies = api.get_companies().get("items", [])
except APIError as exc:
    st.error(f"Could not load companies: {exc}")
    st.stop()

company_options = {item["name"]: item["id"] for item in companies}
if not company_options:
    st.error("The backend returned no companies.")
    st.stop()

input_source = st.radio("Incident input", ["Paste logs", "Upload .log / .txt"], horizontal=True)
uploaded = st.file_uploader(
    "Log file",
    type=["log", "txt"],
    disabled=input_source != "Upload .log / .txt",
    help=f"UTF-8 text only. Maximum {MAX_UPLOAD_BYTES:,} bytes.",
)

with st.form("incident_submission", clear_on_submit=False):
    left, right = st.columns(2)
    with left:
        selected_name = st.selectbox("Company", list(company_options), index=list(company_options.values()).index(st.session_state["workspace"]) if st.session_state.get("workspace") in company_options.values() else 0, help="Each company uses a separate server-configured memory bank.")
        title = st.text_input("Incident title", placeholder="Order service database timeout")
        service_name = st.text_input("Service name", placeholder="order-service")
    with right:
        environment = st.text_input("Environment", value="production-simulated")

    manual_content = st.text_area(
        "Incident logs / error context",
        height=240,
        placeholder="2026-12-16T10:12:43Z ERROR database connection timeout ...",
        disabled=input_source != "Paste logs",
    )
    submitted = st.form_submit_button("Submit incident", type="primary", use_container_width=True)

if submitted:
    content = ""
    source_type = "manual"
    try:
        if input_source == "Upload .log / .txt":
            if uploaded is None:
                raise ValueError("Choose a .log or .txt file first.")
            raw_bytes = uploaded.getvalue()
            content = decode_log_upload(uploaded.name, raw_bytes)
            source_type = "upload"
            # Drop our local reference as soon as the decoded text is ready.
            del raw_bytes
        else:
            content = manual_content
        errors = validate_incident_fields(company_options[selected_name], title, service_name, environment, content)
        if errors:
            for message in errors.values():
                st.error(message)
        else:
            payload = {
                "company_id": company_options[selected_name],
                "title": title.strip(),
                "service_name": service_name.strip(),
                "environment": environment.strip(),
                "source_type": source_type,
                "content": content,
            }
            with st.spinner("Submitting incident and running the backend privacy scan…"):
                result = api.create_incident(payload)
            incident = result.get("incident", {})
            st.session_state["current_incident_id"] = incident.get("id")
            st.session_state["current_company_id"] = incident.get("company_id")
            st.session_state.pop("current_investigation", None)
            st.success("Incident submitted.")
            st.subheader("Submission result")
            metric1, metric2, metric3 = st.columns(3)
            metric1.metric("Status", incident.get("status", "submitted").upper())
            redaction = incident.get("redaction", {})
            metric2.metric("Redactions", redaction.get("total_redactions", 0))
            metric3.metric("Source", incident.get("source_type", source_type).upper())
            st.code(incident.get("id", "—"), language=None)
            st.caption(f"Company: {selected_name} · Service: {incident.get('service_name', service_name)} · Environment: {incident.get('environment', environment)}")
            by_type = redaction.get("by_type", {})
            if by_type:
                st.write("**Redactions by type**")
                st.json(by_type)
            else:
                st.caption("No matching patterns were found by the configured scanner.")
            st.write("**Sanitized preview returned by FastAPI**")
            st.code(incident.get("sanitized_preview", "No preview returned."), language="text")
            st.info("The original content is not shown again here. The backend is responsible for ensuring only sanitized content is persisted or sent to AI and memory services.")
            st.page_link("pages/2_AI_Investigation.py", label="Continue to AI Investigation", icon="🔎")
            # Avoid retaining a second application-level copy of the entered log text.
            content = ""
    except ValueError as exc:
        st.error(str(exc))
    except APIError as exc:
        st.error(f"Submission failed ({exc.code}): {exc}")
