"""Company incident history and memory explorer."""

import json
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
company_id = st.session_state.get("workspace", "technova")

left, right = st.columns([1.15, 1])
with left:
    st.subheader("Incident history")
    try:
        history = api.list_incidents(company_id, limit=50).get("items", [])
        needle = st.text_input("Filter incidents", placeholder="title, service or environment").strip().lower()
        # The company-history endpoint intentionally returns summary fields only.
        # Detailed severity and verification fields are loaded via get_incident below.
        history = [
            item for item in history
            if needle in " ".join(
                str(item.get(key) or "")
                for key in ("title", "service_name", "environment", "status")
            ).lower()
        ]
        if not history:
            st.info("No incidents to show for this workspace.")
        else:
            for item in history:
                with st.container(border=True):
                    title_col, status_col = st.columns([3, 1])
                    with title_col:
                        st.markdown(f"**{item.get('title', 'Incident')}**")
                        st.caption(
                            f"{item.get('service_name', 'Unknown service')} · "
                            f"{item.get('environment', 'Environment unknown')} · "
                            f"{item.get('created_at', '')}"
                        )
                    with status_col:
                        st.caption((item.get("status") or "unknown").replace("_", " ").upper())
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
        wanted = st.multiselect("Filter by outcome", sorted({m.get("outcome") or "unknown" for m in items}), format_func=outcome_label)
        items = [m for m in items if not wanted or m.get("outcome") in wanted]
        if not items:
            st.info("No memory records matched this query.")
        for memory in items:
            with st.container(border=True):
                st.markdown(f"**{memory.get('summary', 'Memory result')}**")
                st.caption(f"Outcome: {outcome_label(memory.get('outcome'))} · Source incident: {memory.get('source_incident_id', '—')}")
                st.write(memory.get("relevance_reason", ""))

st.subheader("Memory relationship graph")
try:
    incidents = api.list_incidents(company_id, limit=50).get("items", [])
except APIError:
    incidents = []
found = st.session_state.get("memory_search_result") if st.session_state.get("memory_search_company") == company_id else None
q = lambda v: json.dumps(str(v)[:42])
nodes, edges = {}, []
for item in incidents:
    incident_id = item.get("id")
    if not incident_id:
        continue
    nodes[incident_id] = (item.get("title", "Incident"), "#5ee6a8")
    status_id = f"status:{incident_id}"
    nodes[status_id] = ((item.get("status") or "unknown").replace("_", " ").upper(), "#67e8f9")
    edges.append((incident_id, status_id, "record status"))
for memory in (found or {}).get("items", []):
    source = memory.get("source_incident_id") or "unknown source"
    nodes.setdefault(source, (f"Incident {source[:8]}", "#5ee6a8"))
    nodes[memory.get("id", source + "m")] = (memory.get("summary", "Memory"), "#a78bfa")
    edges.append((source, memory.get("id", source + "m"), outcome_label(memory.get("outcome"))))
if nodes:
    dot = ['digraph{rankdir=LR;bgcolor="transparent";node[shape=box,style="rounded",fontcolor="#f3f8f5",fontname="sans-serif"];edge[color="#4b6a5a",fontcolor="#9fb1a8",fontsize=10]']
    dot += [f"{json.dumps(k)}[label={q(label)},color={json.dumps(color)}]" for k, (label, color) in nodes.items()]
    dot += [f"{json.dumps(a)}->{json.dumps(b)}[label={q(label)}]" for a, b, label in edges]
    st.graphviz_chart("\n".join(dot) + "}", use_container_width=True)
    st.caption("Lines show only recorded links. Search memory to add memory records; open an incident below for details.")
else:
    st.info("No incidents or memory records to connect yet.")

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
            st.write(f"**{detail_incident.get('title', '')}**")
            st.caption(
                f"{detail_incident.get('company_id', '').upper()} · "
                f"{detail_incident.get('service_name', '')} · "
                f"{detail_incident.get('environment', '')} · "
                f"{detail_incident.get('created_at', '')}"
            )
            status_col, severity_col, category_col = st.columns(3)
            status_col.metric("Status", (detail_incident.get("status") or "unknown").replace("_", " ").upper())
            severity_col.metric("Severity", severity_label(detail_incident.get("severity")))
            category_col.metric("Category", detail_incident.get("category") or "—")
            root_status = detail_incident.get("root_cause_status") or "unconfirmed"
            st.info("Root cause: " + root_status.replace("_", " ").upper())
            if detail_incident.get("confirmed_root_cause"):
                st.write("**Confirmed root cause**")
                st.write(detail_incident["confirmed_root_cause"])
            if detail_incident.get("resolution"):
                st.write("**Recorded resolution**")
                st.write(detail_incident["resolution"])
            analysis = detail.get("analysis") or {}
            if analysis:
                st.markdown("**Possible causes**")
                for cause in analysis.get("possible_causes", []):
                    st.write(f"- {cause.get('description', '')}")
                if analysis.get("investigation_steps"):
                    st.markdown("**Investigation steps**")
                    for step in analysis["investigation_steps"]:
                        st.write(f"- {step}")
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
