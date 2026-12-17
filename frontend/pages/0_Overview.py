"""Overview dashboard built only from loaded incident data."""
from collections import Counter

import streamlit as st

from frontend.components.theme import apply_theme, page_hero
from frontend.services.api_client import APIError, get_api

st.set_page_config(page_title="Overview | RecallX", page_icon="◈", layout="wide")
apply_theme("Overview")
page_hero("", "Your incident memory, at a glance.", "Figures come from the latest 50 incidents for the selected company.")

api = get_api()
try:
    companies = {c["id"]: c.get("name", c["id"]) for c in api.get_companies()["items"]}
    company = st.session_state.get("workspace") or next(iter(companies))
    items = api.list_incidents(company, 50).get("items", [])
except APIError as exc:
    st.error(f"Could not load the overview ({exc.code}): {exc}")
    st.stop()

status = Counter((i.get("status") or "unknown").replace("_", " ") for i in items)
left, middle, right = st.columns([1, 1, 2])
left.metric("Incidents", len(items))
middle.metric("Resolved", status.get("resolved", 0))
with right.container(border=True):
    st.markdown("**Status**")
    for name, count in status.most_common():
        st.progress(count / len(items), text=f"{name.title()}: {count}")
    if not items:
        st.caption("No incidents yet.")

st.subheader("Recent activity")
if items:
    st.dataframe(
        [{k.replace("_", " ").title(): i.get(k) for k in ("title", "service_name", "severity", "status", "created_at")} for i in items[:10]],
        hide_index=True, use_container_width=True,
    )
else:
    st.page_link("pages/1_Submit_Incident.py", label="Submit the first incident")
