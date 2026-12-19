"""Incident intake with same-company memory hints and clean submission feedback."""

from __future__ import annotations

from html import escape
import os
import streamlit as st

from frontend.components.theme import apply_theme, page_hero
from frontend.components.ui import empty_state, glass_card
from frontend.services.api_client import APIError, get_api, get_companies_cached
from frontend.services.validation import (
    MAX_UPLOAD_BYTES,
    decode_log_upload,
    validate_incident_fields,
)

st.set_page_config(page_title="Submit Incident | RecallX", page_icon="◈", layout="wide")
apply_theme("Submit")
page_hero(
    "INCIDENT INTAKE",
    "Bring the signal into focus.",
    "Capture the affected service and sanitized evidence. Similar company history can surface before the investigation begins.",
)

api = get_api()
try:
    companies = get_companies_cached(
        os.getenv("RECALLX_API_MODE", "mock").strip().lower(),
        os.getenv("FRONTEND_BACKEND_URL", "http://127.0.0.1:8000").rstrip("/"),
        os.getenv("RECALLX_SHARED_ACCESS_TOKEN", ""),
    )
except APIError:
    st.error("Company workspaces could not be loaded. Check the backend status and retry.")
    st.stop()

company_options = {item["name"]: item["id"] for item in companies}
if not company_options:
    empty_state("No workspaces configured", "Register an approved company in the backend before submitting an incident.")
    st.stop()

workspace_id = st.session_state.get("workspace")
selected_name = next(
    (name for name, company_id in company_options.items() if company_id == workspace_id),
    next(iter(company_options)),
)
selected_company_id = company_options[selected_name]
left, right = st.columns([1.15, .85], gap="large")

with left:
    with glass_card():
        st.markdown(
            '<div class="rx-section-heading">'
            '<span class="rx-icon-tile" aria-hidden="true">'
            '<svg xmlns="http://www.w3.org/2000/svg" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="#7CE35A" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg></span>'
            '<h3>Incident details</h3></div>',
            unsafe_allow_html=True,
        )
        st.caption(f"Workspace · {selected_name}")
        title = st.text_input("Incident title", placeholder="Order service database timeout")
        service_name = st.text_input("Service", placeholder="order-service")
        environment = st.text_input("Environment", value="production-simulated")
        input_source = st.radio(
            "Evidence source",
            ["Paste logs", "Upload .log / .txt"],
            horizontal=True,
        )
        uploaded = None
        manual_content = ""
        if input_source == "Upload .log / .txt":
            uploaded = st.file_uploader(
                "Log file",
                type=["log", "txt"],
                help=f"UTF-8 text only · max {MAX_UPLOAD_BYTES:,} bytes",
            )
        else:
            manual_content = st.text_area(
                "Logs",
                height=230,
                placeholder="ERROR database connection timed out after 30000ms ...",
            )

with right:
    st.markdown(
        '<div class="rx-section-heading rx-section-heading-seen">'
        '<span class="rx-icon-tile" aria-hidden="true">'
        '<svg xmlns="http://www.w3.org/2000/svg" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="#7CE35A" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.5"/><path d="m16 16 4.5 4.5"/></svg></span>'
        '<h3>Seen before</h3></div>',
        unsafe_allow_html=True,
    )
    st.caption("Search only the selected company's memory bank. Results are leads, not proof.")
    similar_query = " ".join(part.strip() for part in (title, service_name) if part.strip())
    if st.button(
        "Find similar past incidents",
        type="primary",
        use_container_width=True,
        disabled=not bool(similar_query),
        key="find_similar_incidents",
    ):
        try:
            with st.spinner("Searching company-scoped history…"):
                st.session_state["rx_similar_results"] = api.search_memories(
                    selected_company_id,
                    similar_query,
                    limit=5,
                )
                st.session_state["rx_similar_company"] = selected_company_id
        except APIError:
            st.session_state.pop("rx_similar_results", None)
            st.error("Past incident search is unavailable. You can still submit the incident.")
    similar = st.session_state.get("rx_similar_results")
    if similar and st.session_state.get("rx_similar_company") == selected_company_id:
        items = similar.get("items", [])
        if not items:
            empty_state("No close matches returned", "This incident can still be submitted and investigated without historical context.")
        for item in items:
            with st.container(border=True):
                st.markdown(
                    '<div class="rx-incident-heading">'
                    '<span class="rx-icon-tile" aria-hidden="true">◈</span>'
                    f'<strong>{escape(str(item.get("summary", "Historical incident")))}</strong></div>',
                    unsafe_allow_html=True,
                )
                st.caption(
                    f"{str(item.get('outcome') or 'unknown').replace('_', ' ').title()} · "
                    f"Source {item.get('source_incident_id', 'not supplied')}"
                )
                st.write(item.get("relevance_reason", "Retrieved from this company's memory bank."))
    else:
        empty_state(
            "No search run yet",
            "Enter an incident title and service, then search for relevant verified history.",
        )

st.divider()
submitted = st.button("Submit incident", type="primary", use_container_width=True)

if submitted:
    try:
        if input_source == "Upload .log / .txt":
            if uploaded is None:
                raise ValueError("Choose a .log or .txt file first.")
            raw_bytes = uploaded.getvalue()
            content = decode_log_upload(uploaded.name, raw_bytes)
            del raw_bytes
            source_type = "upload"
        else:
            content = manual_content
            source_type = "manual"

        errors = validate_incident_fields(
            selected_company_id,
            title,
            service_name,
            environment,
            content,
        )
        if errors:
            for message in errors.values():
                st.error(message)
            st.stop()

        payload = {
            "company_id": selected_company_id,
            "title": title.strip(),
            "service_name": service_name.strip(),
            "environment": environment.strip(),
            "source_type": source_type,
            "content": content,
        }
        with st.status("Submitting sanitized incident evidence…", expanded=True) as status:
            status.write("FastAPI is validating and scanning the evidence.")
            result = api.create_incident(payload)
            status.update(label="Incident saved", state="complete", expanded=False)

        incident = result.get("incident", {})
        incident_id = incident.get("id")
        if not incident_id:
            raise APIError("The API did not return an incident identifier.", 502, "INVALID_UPSTREAM_RESPONSE")
        st.session_state["current_incident_id"] = incident_id
        st.session_state["current_company_id"] = incident.get("company_id", selected_company_id)
        st.session_state["workspace"] = selected_company_id
        st.session_state.pop("current_investigation", None)
        st.session_state["rx_recent_incident"] = incident
        st.success("Incident submitted · sanitized evidence saved.")
        with st.container(border=True):
            info, redaction, source = st.columns(3)
            info.metric("Status", str(incident.get("status", "submitted")).upper())
            redaction.metric("Redactions", (incident.get("redaction") or {}).get("total_redactions", 0))
            source.metric("Source", str(incident.get("source_type", source_type)).upper())
            st.caption(
                f"{selected_name} · {incident.get('service_name', service_name)} · "
                f"{incident.get('created_at', '')}"
            )
            with st.expander("Sanitized record details"):
                st.code(incident_id, language=None)
                by_type = (incident.get("redaction") or {}).get("by_type", {})
                if by_type:
                    st.write("Redactions by type")
                    st.write(" · ".join(f"{kind}: {count}" for kind, count in by_type.items()))
                preview = incident.get("sanitized_preview")
                if preview:
                    st.code(preview, language="text")
        st.page_link("pages/2_AI_Investigation.py", label="Investigate now →", icon=":material/search:", use_container_width=True)
    except ValueError as exc:
        st.error(str(exc))
    except APIError:
        st.error("The incident could not be submitted. Check the system status and retry.")
