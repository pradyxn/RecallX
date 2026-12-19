"""Company-scoped incident history and memory retrieval workspace."""

from __future__ import annotations

import streamlit as st

from frontend.components.presentation import outcome_label, severity_label
from frontend.components.theme import apply_theme, page_hero
from frontend.components.ui import empty_state
from frontend.services.api_client import APIError, get_api, list_company_incidents

st.set_page_config(page_title="Memory Explorer | RecallX", page_icon="◈", layout="wide")
apply_theme("Memory")
page_hero(
    "ORGANIZATIONAL MEMORY",
    "Find what your teams have learned.",
    "Search verified engineering outcomes and inspect company-scoped incident history without mixing memory banks.",
)

api = get_api()
company_id = st.session_state.get("workspace", "technova")

left, right = st.columns([1.08, .92], gap="large")
with left:
    st.subheader("Incident history")
    search_history = st.text_input("Filter incidents", placeholder="Title, service or status")
    filter_cols = st.columns(2)
    with filter_cols[0]:
        chosen_status = st.selectbox(
            "Status",
            ["All", "submitted", "investigated", "resolved", "unresolved"],
            format_func=lambda value: value.replace("_", " ").title(),
            key="memory_status_filter",
        )
    with filter_cols[1]:
        chosen_severity = st.selectbox(
            "Severity",
            ["All", "critical", "high", "medium", "low"],
            format_func=lambda value: value.title(),
            key="memory_severity_filter",
        )
    service_filter = st.text_input("Service (exact)", placeholder="order-service")
    history_sort = st.segmented_control(
        "Sort history",
        ["Newest", "Oldest", "Severity"],
        default="Newest",
        key="memory_history_sort",
    )
    sort_value = {"Newest": "newest", "Oldest": "oldest", "Severity": "severity"}[history_sort]
    page_size = 8

    def fetch_history(offset: int):
        return list_company_incidents(
            api,
            company_id,
            limit=page_size,
            offset=offset,
            q=search_history.strip(),
            status=None if chosen_status == "All" else chosen_status,
            severity=None if chosen_severity == "All" else chosen_severity,
            service=service_filter.strip() or None,
            sort=sort_value,
        )

    try:
        first_page = fetch_history(0)
    except APIError:
        first_page = {"items": [], "total": 0}
        st.error("Incident history could not be loaded. Retry after checking the backend.")

    history_total = int(first_page.get("total", len(first_page.get("items", []))))
    total_pages = max(1, (history_total + page_size - 1) // page_size)
    history_page_number = st.number_input(
        "History page",
        min_value=1,
        max_value=total_pages,
        value=1,
        step=1,
        key="memory_history_page",
    )
    try:
        history_response = (
            first_page
            if int(history_page_number) == 1
            else fetch_history((int(history_page_number) - 1) * page_size)
        )
    except APIError:
        history_response = {"items": [], "total": history_total}
        st.error("This page of history is unavailable. Return to page 1 and retry.")

    history = history_response.get("items", [])
    incident_word = "incident" if history_total == 1 else "incidents"
    st.caption(
        f"{history_total} matching {incident_word} · "
        f"page {int(history_page_number)} of {total_pages}"
    )
    if not history:
        empty_state("No matching incidents", "Clear filters or submit a new incident to populate this workspace.")

    for item in history:
        incident_id = item.get("id")
        with st.container(border=True):
            st.markdown(f"**{item.get('title', 'Incident')}**")
            st.caption(
                f"{item.get('service_name', 'Unknown service')} · "
                f"{severity_label(item.get('severity'))} · "
                f"{str(item.get('status') or 'unknown').replace('_', ' ').upper()} · "
                f"{item.get('created_at', '')}"
            )
            action_cols = st.columns(3)
            with action_cols[0]:
                if st.button("View details", key=f"mem_open_{incident_id}"):
                    st.session_state["rx_memory_open_incident"] = incident_id
            with action_cols[1]:
                if st.button("Investigate", key=f"mem_investigate_{incident_id}"):
                    st.session_state["current_incident_id"] = incident_id
                    st.session_state["workspace"] = company_id
                    st.switch_page("pages/2_AI_Investigation.py")
            with action_cols[2]:
                if st.button("Show summary", key=f"mem_copy_{incident_id}"):
                    st.session_state["rx_memory_summary"] = (
                        f"{item.get('title')} — {item.get('service_name')} — "
                        f"{item.get('severity')} — {item.get('status')} — "
                        f"{item.get('created_at')}"
                    )
            if st.session_state.get("rx_memory_open_incident") == incident_id:
                try:
                    detail = api.get_incident(incident_id).get("incident", {})
                    st.write(detail.get("confirmed_root_cause") or "Root cause remains unconfirmed.")
                    if detail.get("resolution"):
                        st.caption(f"Verified resolution: {detail['resolution']}")
                except APIError:
                    st.caption("Incident detail is unavailable.")
            if st.session_state.get("rx_memory_summary", "").startswith(str(item.get("title"))):
                st.code(st.session_state["rx_memory_summary"], language="text")

with right:
    st.subheader("Search historical memory")
    st.caption("The backend resolves the selected company to its approved memory bank.")
    query = st.text_input("Memory search", placeholder="database connection timeout")
    limit = st.slider("Maximum results", min_value=1, max_value=10, value=5)
    if st.button("Search memory", type="primary", use_container_width=True):
        if not query.strip():
            st.error("Enter a search phrase.")
        else:
            try:
                with st.status("Searching company history…", expanded=False):
                    result = api.search_memories(company_id, query.strip(), limit)
                st.session_state["memory_search_result"] = result
                st.session_state["memory_search_company"] = company_id
            except APIError:
                st.error("Memory search is unavailable. Verify Hindsight status and retry.")

    result = st.session_state.get("memory_search_result")
    if result and st.session_state.get("memory_search_company") == company_id:
        memory_items = result.get("items", [])
        outcomes = sorted({str(item.get("outcome") or "unknown") for item in memory_items})
        chosen_outcomes = st.multiselect(
            "Outcome",
            outcomes,
            format_func=outcome_label,
        )
        memory_items = [
            item for item in memory_items
            if not chosen_outcomes or item.get("outcome") in chosen_outcomes
        ]
        display_mode = st.segmented_control(
            "Result layout",
            ["Cards", "Timeline"],
            default="Cards",
            key="rx_memory_layout",
        )
        if not memory_items:
            empty_state("No matching memories", "Try a broader query or clear the outcome filter.")
        elif display_mode == "Timeline":
            for item in memory_items:
                st.markdown(
                    f'<div class="rx-memory-timeline">'
                    f'<span class="rx-eyebrow">{outcome_label(item.get("outcome"))}</span>'
                    f'<p><strong>{item.get("summary", "Memory record")}</strong></p>'
                    f'<small>Source incident · {item.get("source_incident_id", "not supplied")}</small>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
        else:
            for item in memory_items:
                with st.container(border=True):
                    st.markdown(f"**{item.get('summary', 'Memory record')}**")
                    st.caption(
                        f"{outcome_label(item.get('outcome'))} · "
                        f"Source incident {item.get('source_incident_id', 'not supplied')}"
                    )
                    st.write(item.get("relevance_reason", "Retrieved by the selected company's memory search."))
    else:
        empty_state("Search is ready", "Enter a technical symptom or service context to retrieve relevant memory.")

st.divider()
st.subheader("Selected incident detail")
incident_ids = [item.get("id") for item in history if item.get("id")]
if incident_ids:
    selected = st.selectbox(
        "Incident record",
        incident_ids,
        index=incident_ids.index(st.session_state["rx_memory_open_incident"])
        if st.session_state.get("rx_memory_open_incident") in incident_ids else 0,
        format_func=lambda identifier: next(
            (f"{item.get('title', 'Incident')} · {identifier[:8]}" for item in history if item.get("id") == identifier),
            identifier[:8],
        ),
    )
    try:
        detail = api.get_incident(selected)
        incident = detail.get("incident", {})
        a, b, c = st.columns(3)
        a.metric("Status", str(incident.get("status") or "unknown").upper())
        b.metric("Severity", severity_label(incident.get("severity")))
        c.metric("Root cause", str(incident.get("root_cause_status") or "unconfirmed").upper())
        if incident.get("confirmed_root_cause"):
            st.markdown("**Engineer-confirmed root cause**")
            st.write(incident["confirmed_root_cause"])
        if incident.get("resolution"):
            st.markdown("**Recorded resolution**")
            st.write(incident["resolution"])
        feedback = detail.get("feedback", [])
        if feedback:
            st.markdown("**Engineer outcomes**")
            for entry in feedback:
                note = (
                    entry.get("confirmed_root_cause")
                    or entry.get("resolution")
                    or entry.get("modified_recommendation")
                    or entry.get("reason")
                    or "No additional note."
                )
                st.write(f"• {outcome_label(entry.get('outcome'))}: {note}")
        else:
            st.caption("No engineer feedback has been recorded for this incident.")
    except APIError:
        st.error("The selected incident detail could not be loaded.")
else:
    empty_state("No incident details available", "Submit an incident to begin building an auditable memory trail.")
