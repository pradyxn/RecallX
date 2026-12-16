"""Company incident history and memory explorer."""

import os
import streamlit as st

from frontend.components.theme import apply_theme, page_hero

from frontend.components.presentation import outcome_label, severity_label
from frontend.services.api_client import APIError, get_api

st.set_page_config(page_title="Memory Explorer | RecallX", page_icon="◈", layout="wide")

apply_theme("Memory explorer")
page_hero("ORGANIZATIONAL MEMORY", "Find what your teams have learned.", "Search company-scoped incident history and inspect which recommendations worked, failed, or changed.")


mode = os.getenv("RECALLX_API_MODE", "mock").lower()
if mode == "mock":
    st.warning("DEMO / MOCK DATA — every memory shown in this mode is synthetic and is not an actual Hindsight record.")

api = get_api()
company_name = st.selectbox("Company memory scope", ["TechNova", "CloudWorks"])
company_id = "technova" if company_name == "TechNova" else "cloudworks"

left, right = st.columns([1.15, 1])
with left:
    st.subheader("Incident history")
    try:
        history = api.list_incidents(company_id, limit=50).get("items", [])
        if not history:
            st.info("No incidents have been recorded for this company yet.")
        else:
            for item in history:
                with st.container(border=True):
                    title_col, status_col = st.columns([3, 1])
                    with title_col:
                        st.markdown(f"**{item.get('title', 'Incident')}**")
                        st.caption(f"{item.get('service_name', 'Unknown service')} · {item.get('created_at', '')}")
                    with status_col:
                        st.caption((item.get("status") or "unknown").upper())
                    st.write(f"Severity: **{severity_label(item.get('severity'))}** · Category: **{item.get('category') or '—'}**")
                    if item.get("confirmed_root_cause"):
                        st.write("Confirmed root cause: " + item["confirmed_root_cause"])
                    if item.get("resolution"):
                        st.caption("Resolution: " + item["resolution"])
    except APIError as exc:
        st.error(f"Could not load incident history ({exc.code}): {exc}")

with right:
    st.subheader("Search historical memory")
    query = st.text_input("Search query", placeholder="database connection timeout")
    limit = st.slider("Maximum results", min_value=1, max_value=10, value=5)
    if st.button("Search company memory", type="primary", use_container_width=True):
        if not query.strip():
            st.error("Enter a search query.")
        else:
            try:
                with st.spinner("Searching the selected company's memory bank…"):
                    st.session_state["memory_search_result"] = api.search_memories(company_id, query.strip(), limit)
                    st.session_state["memory_search_company"] = company_id
            except APIError as exc:
                st.error(f"Memory search failed ({exc.code}): {exc}")
    result = st.session_state.get("memory_search_result")
    if result and st.session_state.get("memory_search_company") == company_id:
        items = result.get("items", [])
        if not items:
            st.info("No memory records matched this query.")
        for memory in items:
            with st.container(border=True):
                st.markdown(f"**{memory.get('summary', 'Memory result')}**")
                st.caption(f"Outcome: {outcome_label(memory.get('outcome'))} · Source incident: {memory.get('source_incident_id', '—')}")
                st.write(memory.get("relevance_reason", ""))

st.divider()
st.subheader("Incident detail and recommendation outcomes")
try:
    history_items = api.list_incidents(company_id, limit=50).get("items", [])
    if history_items:
        labels = {f"{item.get('title', 'Incident')} · {item.get('id', '')[:8]}": item["id"] for item in history_items}
        selected_label = st.selectbox("Select incident", list(labels))
        detail = api.get_incident(labels[selected_label])
        detail_incident = detail.get("incident", {})
        if detail_incident:
            st.write(f"**{detail_incident.get('title', '')}** · {detail_incident.get('service_name', '')}")
            analysis = detail.get("analysis") or {}
            if analysis:
                st.write("Possible causes")
                for cause in analysis.get("possible_causes", []):
                    st.write(f"- {cause.get('description', '')}")
            feedback = detail.get("feedback", [])
            recommendations = detail.get("recommendations", [])
            if recommendations:
                st.markdown("**Recommendation status**")
                for rec in recommendations:
                    st.write(f"- {rec.get('title', 'Recommendation')}: {outcome_label(rec.get('status'))}")
            if feedback:
                st.markdown("**Engineer feedback and lessons**")
                for entry in feedback:
                    st.write(f"- {outcome_label(entry.get('outcome'))}: {entry.get('reason') or entry.get('confirmed_root_cause') or entry.get('modified_recommendation') or 'No additional note'}")
            else:
                st.caption("No engineer feedback has been recorded for this incident.")
    else:
        st.caption("Incident details will appear here once an incident exists.")
except APIError as exc:
    st.error(f"Could not load incident details ({exc.code}): {exc}")
