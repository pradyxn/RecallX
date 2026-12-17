
"""AI investigation and engineer feedback page."""

import os
import streamlit as st

from frontend.components.theme import apply_theme, page_hero
from frontend.components.presentation import (
    memory_display_allowed,
    outcome_label,
    severity_label,
)
from frontend.services.api_client import APIError, get_api


st.set_page_config(
    page_title="AI Investigation | RecallX",
    page_icon="◈",
    layout="wide",
)

apply_theme("AI investigation")

page_hero(
    "INVESTIGATION WORKSPACE",
    "Investigate with context.",
    "Review evidence-backed hypotheses, historical context, and recommendations without surrendering engineer control.",
)

if os.getenv("RECALLX_API_MODE", "mock").lower() == "mock":
    st.warning(
        "DEMO / MOCK DATA — the investigation and retrieved memories below "
        "are synthetic simulations."
    )

api = get_api()

default_incident_id = (
    st.session_state.get("current_incident_id", "") or ""
)

incident_id = st.text_input(
    "Incident ID",
    value=default_incident_id,
    help="Paste the UUID returned by incident submission.",
)

incident_snapshot = None

if incident_id.strip():
    try:
        incident_snapshot = api.get_incident(incident_id.strip())
        incident = incident_snapshot.get("incident", {})

        if incident:
            st.caption(
                f"{incident.get('company_id', '').upper()} · "
                f"{incident.get('service_name', 'Service unknown')} · "
                f"{incident.get('environment', 'Environment unknown')} · "
                f"{incident.get('created_at', '')}"
            )
            st.subheader(incident.get("title", "Incident"))

    except APIError as exc:
        if exc.status_code != 404:
            st.error(f"Could not load incident: {exc}")
        else:
            st.info(
                "Incident not found yet. Submit one first or check the UUID."
            )


memory_enabled = st.toggle(
    "Use historical company memory",
    value=True,
    help=(
        "OFF means no Hindsight retrieval and no historical context "
        "in the investigation prompt."
    ),
)

if st.button(
    "Run investigation",
    type="primary",
    disabled=not bool(incident_id.strip()),
):
    try:
        with st.spinner("Analyzing sanitized incident evidence…"):
            investigation = api.investigate(
                incident_id.strip(),
                {"memory_enabled": memory_enabled},
            )

        st.session_state["current_investigation"] = investigation
        st.session_state["current_incident_id"] = incident_id.strip()
        # Retain paired runs so engineers can compare Memory OFF and ON.
        paired_runs = st.session_state.setdefault("impact_runs", {})
        paired_runs.setdefault(incident_id.strip(), {})[memory_enabled] = investigation

        st.success("Investigation completed.")

    except APIError as exc:
        st.error(f"Investigation failed ({exc.code}): {exc}")


runs = st.session_state.get("impact_runs", {}).get(incident_id.strip(), {})
if runs:
    st.subheader("Memory impact comparison")
    comparison_columns = st.columns(2)
    for column, enabled in zip(comparison_columns, (False, True)):
        with column.container(border=True):
            st.markdown("**With memory**" if enabled else "**Without memory**")
            run = runs.get(enabled)
            if not run:
                state = "on" if enabled else "off"
                st.caption(f"Run this incident with memory turned {state} to complete the comparison.")
                continue
            memories = memory_display_allowed(enabled, run.get("recalled_memories"))
            st.metric("Historical incidents recalled", len(memories))
            for memory in memories:
                st.caption(memory.get("summary", "Historical incident"))
            for recommendation in run.get("recommendations", []):
                st.write("- " + recommendation.get("title", "Recommendation"))

investigation = st.session_state.get("current_investigation")

if investigation and investigation.get("incident_id") == incident_id.strip():

    analysis = investigation.get("analysis") or {}

    st.divider()
    st.subheader("Analysis")

    root_status = analysis.get("root_cause_status", "unconfirmed")

    # Explicit if/else prevents Streamlit from displaying DeltaGenerator objects.
    if root_status != "confirmed":
        st.warning(
            "ROOT CAUSE UNCONFIRMED — verify the evidence before resolving the incident."
        )
    else:
        st.success("Root cause confirmed by engineer.")

    m1, m2, m3 = st.columns(3)

    m1.metric(
        "Category",
        (analysis.get("category") or "—").upper(),
    )

    m2.metric(
        "Severity",
        severity_label(analysis.get("severity")),
    )

    m3.metric(
        "Historical memory",
        "ON" if investigation.get("memory_enabled") else "OFF",
    )

    st.markdown("### Possible causes")

    for cause in analysis.get("possible_causes", []):
        with st.container(border=True):
            st.markdown(
                f"**{cause.get('description', 'Possible cause')}**"
            )

            st.caption(cause.get("id", ""))

            if cause.get("log_evidence"):
                st.write("**Supporting log evidence**")
                st.write(cause["log_evidence"])

    st.markdown("### Investigation steps")

    for index, step in enumerate(
        analysis.get("investigation_steps", []),
        start=1,
    ):
        st.write(f"{index}. {step}")

    st.markdown("### Historical evidence")

    recalled = memory_display_allowed(
        bool(investigation.get("memory_enabled")),
        investigation.get("recalled_memories"),
    )

    if not investigation.get("memory_enabled"):
        st.info(
            "Memory is OFF. No historical memories are displayed "
            "or used in this investigation."
        )

    elif not recalled:
        st.info(
            "No relevant historical memories were returned "
            "for this company and incident."
        )

    else:
        for memory in recalled:
            with st.container(border=True):
                st.markdown(
                    f"**{memory.get('summary', 'Historical incident')}**"
                )

                st.caption(
                    f"Outcome: {outcome_label(memory.get('outcome'))} · "
                    f"Source incident: {memory.get('source_incident_id', '—')}"
                )

                st.write(
                    memory.get(
                        "relevance_reason",
                        "No relevance explanation returned.",
                    )
                )

    st.markdown("### Recommendations")

    st.caption(
        "Each recommendation requires an engineer's explicit outcome. "
        "Nothing is applied to a production system."
    )

    for idx, recommendation in enumerate(
        investigation.get("recommendations", []),
        start=1,
    ):
        rec_id = recommendation.get("id")

        with st.expander(
            f"{idx}. {recommendation.get('title', 'Recommendation')} · "
            f"{outcome_label(recommendation.get('status'))}",
            expanded=True,
        ):
            st.write(recommendation.get("action", ""))
            st.caption(recommendation.get("rationale", ""))

            source_ids = recommendation.get("source_memory_ids", [])

            if source_ids:
                st.caption(
                    "Historical evidence references: "
                    + ", ".join(source_ids)
                )

            outcome = st.selectbox(
                "Record engineer outcome",
                [
                    "confirmed_success",
                    "rejected",
                    "attempted_failed",
                    "modified",
                    "not_investigated",
                ],
                index=4,
                format_func=outcome_label,
                key=f"outcome_{rec_id}",
            )

            reason = None
            confirmed_root_cause = None
            resolution = None
            modified_recommendation = None

            if outcome == "confirmed_success":
                confirmed_root_cause = st.text_input(
                    "Confirmed root cause",
                    key=f"root_{rec_id}",
                )

                resolution = st.text_area(
                    "Successful resolution",
                    key=f"resolution_{rec_id}",
                    height=90,
                )

            elif outcome in {"rejected", "attempted_failed"}:
                reason = st.text_area(
                    "Reason / investigation evidence",
                    key=f"reason_{rec_id}",
                    height=90,
                )

            elif outcome == "modified":
                modified_recommendation = st.text_area(
                    "Modified recommendation",
                    key=f"modified_{rec_id}",
                    height=90,
                )

                reason = (
                    st.text_input(
                        "Optional reason",
                        key=f"modified_reason_{rec_id}",
                    )
                    or None
                )

            else:
                reason = (
                    st.text_input(
                        "Optional note (not a failure)",
                        key=f"not_investigated_{rec_id}",
                    )
                    or None
                )

            if st.button(
                "Save engineer feedback",
                key=f"save_feedback_{rec_id}",
            ):
                payload = {
                    "recommendation_id": rec_id,
                    "outcome": outcome,
                    "reason": reason,
                    "confirmed_root_cause": confirmed_root_cause,
                    "resolution": resolution,
                    "modified_recommendation": modified_recommendation,
                }

                if outcome == "confirmed_success" and (
                    not confirmed_root_cause or not resolution
                ):
                    st.error(
                        "Confirmed success requires both a confirmed "
                        "root cause and a resolution."
                    )

                elif outcome in {"rejected", "attempted_failed"} and not reason:
                    st.error(
                        "This outcome requires a reason and investigation evidence."
                    )

                elif outcome == "modified" and not modified_recommendation:
                    st.error(
                        "Provide the modified recommendation before saving."
                    )

                else:
                    try:
                        with st.spinner("Recording engineer feedback…"):
                            saved = api.submit_feedback(
                                incident_id.strip(),
                                payload,
                            )

                        st.success(
                            saved.get("message", "Feedback recorded.")
                        )

                        if os.getenv(
                            "RECALLX_API_MODE", "mock"
                        ).lower() == "mock":
                            st.caption(
                                "Mock result only: no real Hindsight retention occurred."
                            )

                        # Keep recommendation status aligned with
                        # the authoritative feedback response.
                        current = st.session_state.get(
                            "current_investigation",
                            {},
                        )

                        for stored_rec in current.get("recommendations", []):
                            if stored_rec.get("id") == rec_id:
                                stored_rec["status"] = outcome

                        st.session_state["current_investigation"] = current

                        st.rerun()

                    except APIError as exc:
                        st.error(
                            f"Could not save feedback ({exc.code}): {exc}"
                        )

    warnings = investigation.get("warnings") or []

    for warning in warnings:
        st.caption(f"Note: {warning}")
