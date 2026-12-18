"""Company-scoped overview with filters, attention queue and paginated activity."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
import os
from pathlib import Path
import subprocess
import sys

import streamlit as st

from frontend.components.theme import apply_theme, page_hero
from frontend.components.ui import empty_state
from frontend.services.api_client import APIError, get_api, list_company_incidents

st.set_page_config(page_title="Overview | RecallX", page_icon="◈", layout="wide")
apply_theme("Overview")
page_hero(
    "OPERATIONS OVERVIEW",
    "Know what needs attention.",
    "A live view of the selected company's incident history, unresolved risk and verified outcomes.",
)

api = get_api()
company_id = st.session_state.get("workspace", "technova")

demo_enabled = (
    os.getenv("RECALLX_ENABLE_DEMO_SEED", "false").strip().lower() == "true"
    and os.getenv("RECALLX_API_MODE", "mock").strip().lower() == "real"
)
if demo_enabled:
    with st.expander("New workspace? Load the four synthetic scenarios", expanded=False):
        st.caption(
            "Available only as an explicit opt-in. The loader checks that BOTH "
            "company workspaces are empty and creates incidents through the REST API. "
            "It does not run AI investigations or retain memories."
        )
        if st.button("Load demo scenario", type="primary", key="rx_load_demo"):
            script_path = Path(__file__).resolve().parents[2] / "scripts" / "seed_demo.py"
            try:
                with st.status("Loading synthetic incident records", expanded=True) as status:
                    status.write("Checking both company workspaces for existing incidents.")
                    completed = subprocess.run(
                        [sys.executable, str(script_path), "--intake-only"],
                        cwd=script_path.parents[1],
                        capture_output=True,
                        text=True,
                        timeout=90,
                        check=False,
                    )
                    if completed.returncode == 0:
                        status.update(
                            label="Four synthetic incidents loaded",
                            state="complete",
                            expanded=False,
                        )
                        st.success(
                            "Four synthetic incidents are ready. AI investigations "
                            "and Hindsight retention have not been run."
                        )
                        st.rerun()
                    else:
                        status.update(
                            label="Demo data was not loaded",
                            state="error",
                            expanded=True,
                        )
                        explanation = (completed.stderr or completed.stdout or "").strip()
                        st.error(explanation[-1200:] or "The demo loader refused the request.")
            except subprocess.TimeoutExpired:
                st.error("The demo loader timed out. Refresh incident history before retrying.")
            except OSError:
                st.error("The demo loader is unavailable in this deployment.")
try:
    items = list_company_incidents(api, company_id, limit=100).get("items", [])
except APIError:
    st.error("Incident history is temporarily unavailable. Check the system status and retry.")
    st.stop()

status = Counter((item.get("status") or "unknown") for item in items)
unresolved = [
    item for item in items
    if item.get("status") == "unresolved" or (
        item.get("severity") in {"critical", "high"}
        and item.get("status") not in {"resolved"}
    )
]
resolved_count = status.get("resolved", 0)
resolution_rate = round((resolved_count / len(items)) * 100) if items else 0

a, b, c, d = st.columns(4)
a.metric("Incidents loaded", len(items))
b.metric("Resolved", resolved_count)
c.metric("Needs attention", len(unresolved))
d.metric("Resolved share", f"{resolution_rate}%")

status_col, activity_col = st.columns([.8, 1.2], gap="large")
with status_col:
    st.markdown("### Incident status")
    if items:
        for key, count in status.most_common():
            st.progress(count / max(1, len(items)), text=f"{key.replace('_', ' ').title()} · {count}")
    else:
        empty_state("No activity yet", "Submit a synthetic or live incident to populate this overview.")
with activity_col:
    st.markdown("### Attention queue")
    if not unresolved:
        empty_state("No unresolved high-priority incidents", "New high-severity or unresolved records will appear here.")
    for item in unresolved[:5]:
        with st.container(border=True):
            st.markdown(f"**{item.get('title', 'Incident')}**")
            st.caption(
                f"{item.get('service_name', 'Unknown service')} · "
                f"{str(item.get('severity') or 'unset').upper()} · "
                f"{str(item.get('status') or 'unknown').replace('_', ' ').upper()}"
            )
            if st.button("Investigate", key=f"attention_{item.get('id')}"):
                st.session_state["current_incident_id"] = item.get("id")
                st.session_state["workspace"] = company_id
                st.switch_page("pages/2_AI_Investigation.py")

st.divider()
st.subheader("Incident history")
filter_cols = st.columns([1.2, 1, 1, 1])
with filter_cols[0]:
    needle = st.text_input("Search", placeholder="Title or service")
with filter_cols[1]:
    statuses = ["All"] + sorted({str(item.get("status") or "unknown") for item in items})
    status_filter = st.selectbox("Status", statuses)
with filter_cols[2]:
    severities = ["All"] + sorted({str(item.get("severity") or "unset") for item in items})
    severity_filter = st.selectbox("Severity", severities)
with filter_cols[3]:
    services = ["All"] + sorted({str(item.get("service_name") or "unknown") for item in items})
    service_filter = st.selectbox("Service", services)

sort_order = st.radio("Sort", ["Newest first", "Oldest first", "Severity first"], horizontal=True)
filtered = [
    item for item in items
    if needle.strip().lower() in " ".join(
        str(item.get(key) or "") for key in ("title", "service_name", "status", "severity")
    ).lower()
    and (status_filter == "All" or item.get("status") == status_filter)
    and (severity_filter == "All" or (item.get("severity") or "unset") == severity_filter)
    and (service_filter == "All" or (item.get("service_name") or "unknown") == service_filter)
]
severity_rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}
if sort_order == "Oldest first":
    filtered.sort(key=lambda item: item.get("created_at") or "")
elif sort_order == "Severity first":
    filtered.sort(key=lambda item: (severity_rank.get(item.get("severity"), 4), item.get("created_at", "")), reverse=False)
else:
    filtered.sort(key=lambda item: item.get("created_at") or "", reverse=True)

page_size = 10
pages = max(1, (len(filtered) + page_size - 1) // page_size)
page = st.number_input("Page", min_value=1, max_value=pages, value=1, step=1)
visible = filtered[(int(page) - 1) * page_size:int(page) * page_size]
st.caption(f"Showing {len(visible)} of {len(filtered)} matching incidents · page {int(page)} of {pages}")

if not visible:
    empty_state("Nothing matches these filters", "Clear one or more filters to see the company's incident history.")

for item in visible:
    incident_id = item.get("id")
    with st.container(border=True):
        title_col, meta_col = st.columns([2.2, 1])
        with title_col:
            st.markdown(f"**{item.get('title', 'Incident')}**")
            st.caption(f"{item.get('service_name', 'Unknown service')} · {item.get('created_at', '')}")
        with meta_col:
            st.caption(
                f"{str(item.get('severity') or 'unset').upper()} / "
                f"{str(item.get('status') or 'unknown').replace('_', ' ').upper()}"
            )
        action_cols = st.columns([1, 1, 1, 3])
        with action_cols[0]:
            if st.button("Open", key=f"open_{incident_id}"):
                st.session_state["rx_open_incident"] = incident_id
        with action_cols[1]:
            if st.button("Investigate", key=f"investigate_{incident_id}"):
                st.session_state["current_incident_id"] = incident_id
                st.session_state["workspace"] = company_id
                st.switch_page("pages/2_AI_Investigation.py")
        with action_cols[2]:
            if st.button("Copy summary", key=f"copy_{incident_id}"):
                st.session_state["rx_copy_summary"] = (
                    f"{item.get('title')} | {item.get('service_name')} | "
                    f"{item.get('severity')} | {item.get('status')} | "
                    f"{item.get('created_at')}"
                )
        if st.session_state.get("rx_open_incident") == incident_id:
            try:
                detail = api.get_incident(incident_id).get("incident", {})
                st.write(detail.get("confirmed_root_cause") or "Root cause remains unconfirmed.")
                if detail.get("resolution"):
                    st.caption(f"Resolution: {detail['resolution']}")
            except APIError:
                st.caption("Incident detail is unavailable.")
        if st.session_state.get("rx_copy_summary") and st.session_state.get("rx_copy_summary", "").startswith(str(item.get("title"))):
            st.code(st.session_state["rx_copy_summary"], language="text")
