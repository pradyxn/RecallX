"""Dashboard overview assembled from the public frontend API adapter."""
from collections import Counter
from html import escape

import streamlit as st

from frontend.components.theme import apply_theme, page_hero
from frontend.services.api_client import APIError, get_api


def _ring(percent: int) -> str:
    value = max(0, min(100, percent))
    circumference = 138.2
    offset = circumference * (1 - value / 100)
    return (
        '<svg class="rx-ring" viewBox="0 0 52 52" aria-hidden="true">'
        '<circle class="rx-ring-bg" cx="26" cy="26" r="22"/>'
        f'<circle class="rx-ring-value" cx="26" cy="26" r="22" stroke-dasharray="{circumference}" style="--rx-ring-offset:{offset:.1f}"/>'
        f'<text class="rx-ring-center" x="26" y="26">{value}%</text></svg>'
    )


def _stat_card(label: str, value: int, note: str, percent: int) -> str:
    return (
        '<article class="rx-stat-card"><div>'
        f'<div class="rx-stat-label">{escape(label)}</div>'
        f'<div class="rx-stat-value">{value}</div>'
        f'<div class="rx-stat-note">{escape(note)}</div>'
        f'</div>{_ring(percent)}</article>'
    )


def render_overview(active_page: str = "Dashboard") -> None:
    """Render the shared home dashboard for the root route and overview page."""
    apply_theme(active_page)
    api = get_api()
    try:
        companies = {c["id"]: c.get("name", c["id"]) for c in api.get_companies()["items"]}
        company_id = st.session_state.get("workspace") or next(iter(companies))
        company_name = companies.get(company_id, company_id.replace("_", " ").title())
        items = api.list_incidents(company_id, 50).get("items", [])
    except APIError as exc:
        page_hero("WORKSPACE DASHBOARD", "Your incident overview.", "A live view of the selected team's incident activity.")
        st.error(f"Could not load the overview ({exc.code}): {exc}")
        return
    except (KeyError, StopIteration):
        page_hero("WORKSPACE DASHBOARD", "Your incident overview.", "A live view of the selected team's incident activity.")
        st.info("No company workspaces are available.")
        return

    status = Counter((item.get("status") or "unknown").replace("_", " ").lower() for item in items)
    resolved = status.get("resolved", 0)
    open_count = max(0, len(items) - resolved)
    resolution_rate = round(100 * resolved / len(items)) if items else 0
    open_rate = round(100 * open_count / len(items)) if items else 0
    page_hero("WORKSPACE DASHBOARD", f"{company_name} overview.", "Your incident memory, at a glance. Review recent work and continue the next engineer-led investigation.")

    cards = st.columns(3, gap="medium")
    cards[0].markdown(_stat_card("Incidents tracked", len(items), "Latest 50 incidents", min(100, len(items) * 10)), unsafe_allow_html=True)
    cards[1].markdown(_stat_card("Resolved", resolved, "Engineer-confirmed outcomes", resolution_rate), unsafe_allow_html=True)
    cards[2].markdown(_stat_card("Needs attention", open_count, "Open or in progress", open_rate), unsafe_allow_html=True)

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    recent_col, status_col = st.columns([1.65, 1], gap="medium")
    with recent_col.container(border=True):
        st.markdown('<div class="rx-section-title"><b>Recent activity</b><span>SELECTED WORKSPACE</span></div>', unsafe_allow_html=True)
        if items:
            rows = [
                {
                    "Incident": item.get("title", "Untitled incident"),
                    "Service": item.get("service_name", "—"),
                    "Severity": (item.get("severity") or "not set").replace("_", " ").title(),
                    "Status": (item.get("status") or "unknown").replace("_", " ").title(),
                    "Created": item.get("created_at", "—"),
                }
                for item in items[:8]
            ]
            st.dataframe(rows, hide_index=True, use_container_width=True, height=min(342, 42 + len(rows) * 37))
        else:
            st.markdown('<div class="rx-empty">No incidents yet. Submit the first incident to start building team memory.</div>', unsafe_allow_html=True)
            st.page_link("pages/1_Submit_Incident.py", label="Submit your first incident", icon=":material/add_circle:")

    with status_col.container(border=True):
        st.markdown('<div class="rx-section-title"><b>Incident status</b><span>LAST 50</span></div>', unsafe_allow_html=True)
        if items:
            for label, count in status.most_common():
                ratio = min(100, round(count / len(items) * 100))
                st.markdown(
                    '<div class="rx-status-row">'
                    f'<div class="rx-status-name">{escape(label.title())}</div>'
                    f'<div class="rx-status-track"><div class="rx-status-fill" style="width:{ratio}%"></div></div>'
                    f'<div class="rx-status-count">{count}</div></div>',
                    unsafe_allow_html=True,
                )
        else:
            st.markdown('<div class="rx-empty">Status activity will appear here as incidents are tracked.</div>', unsafe_allow_html=True)
        st.markdown('<div class="rx-sidebar-spacer"></div>', unsafe_allow_html=True)
        st.markdown('<div class="rx-section-title"><b>Engineer control</b></div>', unsafe_allow_html=True)
        st.caption("RecallX supports the investigation. Engineers verify every root cause and recommendation outcome.")
        st.page_link("pages/2_AI_Investigation.py", label="Open investigation", icon=":material/troubleshoot:")
