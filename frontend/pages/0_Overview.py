"""Company-scoped overview with filters, attention queue and paginated activity."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from html import escape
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
    recent_response = list_company_incidents(api, company_id, limit=100, offset=0)
    recent_items = recent_response.get("items", [])
    total_incidents = int(recent_response.get("total", len(recent_items)))
except APIError:
    st.error("Incident history is temporarily unavailable. Check the system status and retry.")
    st.stop()

status_counts = Counter((item.get("status") or "unknown") for item in recent_items)
unresolved = [
    item for item in recent_items
    if item.get("status") == "unresolved" or (
        item.get("severity") in {"critical", "high"}
        and item.get("status") not in {"resolved"}
    )
]
resolved_count = status_counts.get("resolved", 0)
resolution_rate = round((resolved_count / len(recent_items)) * 100) if recent_items else 0

a, b, c, d = st.columns(4)
_metric_cards = (
    (a, "M3 3h8v8H3zM13 3h8v5h-8zM13 10h8v11h-8zM3 13h8v8H3z", "Total incidents", str(total_incidents)),
    (b, "m5 12 4 4L19 6", "Resolved · latest 100", str(resolved_count)),
    (c, "M12 3 2.8 20h18.4L12 3Z M12 9v4m0 3h.01", "Needs attention · latest 100", str(len(unresolved))),
    (d, "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18M12 3v9h9", "Recent resolution share", f"{resolution_rate}%"),
)
for column, icon_path, label, value in _metric_cards:
    column.markdown(
        '<div class="rx-metric-card">'
        '<span class="rx-stat-icon" aria-hidden="true">'
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="{icon_path}"/></svg></span>'
        f'<span class="rx-metric-label">{escape(label)}</span>'
        f'<strong class="rx-metric-value" data-testid="stMetricValue">{escape(value)}</strong>'
        '</div>',
        unsafe_allow_html=True,
    )

status_col, activity_col = st.columns([.8, 1.2], gap="large")
with status_col:
    st.markdown("### Incident status")
    if recent_items:
        for key, count in status_counts.most_common():
            st.markdown(
                '<div class="rx-status-row">'
                f'<span><i class="rx-status-dot"></i>{key.replace("_", " ").title()}</span>'
                f'<strong>{count}</strong></div>',
                unsafe_allow_html=True,
            )
            # Keep the label outside the progress track for readable contrast.
            st.progress(count / max(1, len(recent_items)))
    else:
        empty_state("No activity yet", "Submit a synthetic or live incident to populate this overview.")
with activity_col:
    st.markdown("### Attention queue")
    if not unresolved:
        empty_state("No unresolved high-priority incidents", "New high-severity or unresolved records will appear here.")
    for item in unresolved[:5]:
        with st.container(border=True):
            st.markdown(
                '<div class="rx-incident-heading">'
                '<span class="rx-icon-tile" aria-hidden="true">'
                '<svg xmlns="http://www.w3.org/2000/svg" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="#7CE35A" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 2.8 20h18.4L12 3ZM12 9v4m0 3h.01"/></svg></span>'
                f'<strong>{escape(str(item.get("title", "Incident")))}</strong></div>',
                unsafe_allow_html=True,
            )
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
filter_cols = st.columns([1.15, 1, 1, 1])
with filter_cols[0]:
    needle = st.text_input("Search", placeholder="Title, service or status")
with filter_cols[1]:
    status_filter = st.selectbox(
        "Status",
        ["All", "submitted", "investigated", "resolved", "unresolved"],
        format_func=lambda value: value.replace("_", " ").title(),
    )
with filter_cols[2]:
    severity_filter = st.selectbox(
        "Severity",
        ["All", "critical", "high", "medium", "low"],
        format_func=lambda value: value.title(),
    )
with filter_cols[3]:
    service_filter = st.text_input("Service (exact)", placeholder="order-service")

sort_order = st.radio(
    "Sort",
    ["Newest first", "Oldest first", "Severity first"],
    horizontal=True,
)
sort_value = {
    "Newest first": "newest",
    "Oldest first": "oldest",
    "Severity first": "severity",
}[sort_order]
page_size = 10

def fetch_history(offset: int):
    return list_company_incidents(
        api,
        company_id,
        limit=page_size,
        offset=offset,
        q=needle.strip(),
        status=None if status_filter == "All" else status_filter,
        severity=None if severity_filter == "All" else severity_filter,
        service=service_filter.strip() or None,
        sort=sort_value,
    )

try:
    first_page = fetch_history(0)
except APIError:
    st.error("Filtered history could not be loaded. Retry after checking the backend.")
    st.stop()

filtered_total = int(first_page.get("total", len(first_page.get("items", []))))
pages = max(1, (filtered_total + page_size - 1) // page_size)
page = st.number_input(
    "Page",
    min_value=1,
    max_value=pages,
    value=1,
    step=1,
)
try:
    history_response = first_page if int(page) == 1 else fetch_history((int(page) - 1) * page_size)
except APIError:
    st.error("This page of incident history could not be loaded. Return to page 1 and retry.")
    st.stop()

visible = history_response.get("items", [])
st.caption(
    f"Showing {len(visible)} of {filtered_total} matching incidents · "
    f"page {int(page)} of {pages}"
)

if not visible:
    empty_state("Nothing matches these filters", "Clear one or more filters to see the company's incident history.")

for item in visible:
    incident_id = item.get("id")
    with st.container(border=True):
        title_col, meta_col = st.columns([2.2, 1])
        with title_col:
            st.markdown(
                '<div class="rx-incident-heading">'
                '<span class="rx-icon-tile" aria-hidden="true">◈</span>'
                f'<strong>{item.get("title", "Incident")}</strong></div>',
                unsafe_allow_html=True,
            )
            st.caption(f"{item.get('service_name', 'Unknown service')} · {item.get('created_at', '')}")
        with meta_col:
            st.caption(
                f"{str(item.get('severity') or 'unset').upper()} / "
                f"{str(item.get('status') or 'unknown').replace('_', ' ').upper()}"
            )
        action_cols = st.columns([1, 1, 1, 3])
        with action_cols[0]:
            if st.button("View details", key=f"open_{incident_id}"):
                st.session_state["rx_open_incident"] = incident_id
        with action_cols[1]:
            if st.button("Investigate", key=f"investigate_{incident_id}"):
                st.session_state["current_incident_id"] = incident_id
                st.session_state["workspace"] = company_id
                st.switch_page("pages/2_AI_Investigation.py")
        with action_cols[2]:
            if st.button("Show summary", key=f"copy_{incident_id}"):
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
