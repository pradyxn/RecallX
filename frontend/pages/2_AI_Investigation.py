"""Engineer-led investigation workspace with paired memory comparison and feedback."""

from __future__ import annotations

from datetime import datetime, timezone

import streamlit as st

from frontend.components.theme import apply_theme, page_hero
from frontend.components.ui import empty_state, glass_card
from frontend.components.presentation import memory_display_allowed, outcome_label, severity_label
from frontend.components.pdf_export import markdown_to_pdf
from frontend.services.api_client import APIError, get_api, list_company_incidents


st.set_page_config(page_title="AI Investigation | RecallX", page_icon="◈", layout="wide")
apply_theme("Investigate")
page_hero(
    "INVESTIGATION WORKSPACE",
    "Investigate with context.",
    "Review ranked hypotheses, compare company history, and record what an engineer verified. AI output remains unconfirmed until reviewed.",
)

api = get_api()
company_id = st.session_state.get("workspace", "technova")
preferred_id = st.session_state.get("current_incident_id", "")

try:
    recent = list_company_incidents(api, company_id, limit=100).get("items", [])
except APIError:
    recent = []

if not recent:
    empty_state(
        "No incidents in this workspace yet",
        "Submit an incident first. Saved incidents appear here automatically.",
    )
    st.page_link("pages/1_Submit_Incident.py", label="Submit an incident →")
    st.stop()

search = st.text_input("Search incidents", placeholder="Title, service, severity or status")
needle = search.strip().lower()
filtered = [
    item for item in recent
    if needle in " ".join(str(item.get(key) or "") for key in (
        "title", "service_name", "severity", "status", "id"
    )).lower()
]
if not filtered:
    empty_state("No matching incidents", "Try a shorter search or clear the search field.")
    st.stop()


def _relative_time(value: str | None) -> str:
    if not value:
        return "time unknown"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        seconds = max(0, int((datetime.now(timezone.utc) - parsed).total_seconds()))
        if seconds < 60:
            return "just now"
        if seconds < 3600:
            return f"{seconds // 60}m ago"
        if seconds < 86400:
            return f"{seconds // 3600}h ago"
        return f"{seconds // 86400}d ago"
    except (TypeError, ValueError):
        return value


def _formatted_timestamp(value: str | None) -> str:
    if not value:
        return "time unknown"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).strftime("%d %b %Y, %H:%M UTC")
    except (TypeError, ValueError):
        return value


by_id = {item["id"]: item for item in filtered if item.get("id")}
incident_ids = list(by_id)
default_index = incident_ids.index(preferred_id) if preferred_id in incident_ids else 0


def _incident_label(identifier: str) -> str:
    item = by_id[identifier]
    return (
        f"{item.get('title', 'Incident')} · {item.get('service_name', 'service')} · "
        f"{severity_label(item.get('severity'))} · "
        f"{str(item.get('status', 'submitted')).upper()} · "
        f"{_relative_time(item.get('created_at'))}"
    )


selected_id = st.selectbox(
    "Recent incidents",
    incident_ids,
    index=default_index,
    format_func=_incident_label,
)
st.session_state["current_incident_id"] = selected_id

try:
    incident_snapshot = api.get_incident(selected_id)
    incident = incident_snapshot.get("incident", {})
except APIError:
    st.error("This incident could not be loaded. Refresh the history and retry.")
    st.stop()

with glass_card():
    st.markdown(f"### {incident.get('title', 'Incident')}")
    company_id_display = str(incident.get("company_id", ""))
    company_id_display = {
        "cloudworks": "CloudWorks",
        "technova": "TechNova",
    }.get(company_id_display.lower(), company_id_display.replace("_", " ").title())
    st.caption(
        f"{company_id_display} · "
        f"{incident.get('service_name', 'Unknown service')} · "
        f"{incident.get('environment', 'Unknown environment')} · "
        f"{_formatted_timestamp(incident.get('created_at'))}"
    )
    status_col, severity_col, root_col = st.columns(3)
    status_col.metric("Status", str(incident.get("status", "submitted")).upper())
    severity_col.metric("Severity", severity_label(incident.get("severity")))
    root_col.metric("Root cause", str(incident.get("root_cause_status", "unconfirmed")).upper())

memory_enabled = st.toggle(
    "Use historical company memory",
    value=True,
    help="OFF skips Hindsight retrieval and supplies no historical context.",
)
run_col, compare_col = st.columns([1, 1])
with run_col:
    run_clicked = st.button("Run investigation", type="primary", use_container_width=True)
with compare_col:
    compare_clicked = st.button(
        "Compare Memory ON vs OFF",
        use_container_width=True,
        key="compare_memory_on_off",
    )

if run_clicked:
    try:
        job = api.start_investigation_job(
            selected_id,
            {"memory_enabled": memory_enabled},
        )
        st.session_state["active_investigation_job"] = job["job_id"]
        st.session_state["active_investigation_incident"] = selected_id
        st.rerun()
    except APIError:
        st.error("The investigation could not be queued. Check service status and retry.")

if compare_clicked:
    try:
        with st.status("Running paired investigations", expanded=True) as progress:
            progress.write("Run 1 of 2 · Memory ON: company-scoped recall and analysis.")
            on_result = api.investigate(selected_id, {"memory_enabled": True})
            progress.write("Run 2 of 2 · Memory OFF: analysis without recalled history.")
            off_result = api.investigate(selected_id, {"memory_enabled": False})
            progress.update(label="Memory comparison ready", state="complete", expanded=False)
        paired = st.session_state.setdefault("impact_runs", {})
        paired[selected_id] = {True: on_result, False: off_result}
        st.session_state["current_investigation"] = on_result if memory_enabled else off_result
        st.toast("Memory ON/OFF pair completed", icon="✅")
    except APIError:
        st.error("The paired comparison failed. One or both investigations may need to be retried.")


_STAGE_LABELS = {
    "queued": "Queued",
    "sanitizing": "Sanitizing evidence",
    "recalling_memory": "Recalling company memory",
    "analysing": "Analysing incident signals",
    "ranking_hypotheses": "Ranking hypotheses",
    "complete": "Complete",
    "cancel_requested": "Cancellation requested",
    "cancelled": "Cancelled",
    "failed": "Could not complete",
}


@st.fragment(run_every=1)
def _render_investigation_progress(job_id: str, job_incident_id: str) -> None:
    """Poll job progress independently so cancellation remains interactive."""
    try:
        job = api.get_investigation_job(job_id)
    except APIError:
        st.error("The investigation status could not be refreshed.")
        if st.button("Retry status", key=f"retry_job_{job_id}"):
            st.rerun()
        return

    job_status = job.get("status", "running")
    stage = job.get("stage", "queued")
    progress = max(0, min(100, int(job.get("progress", 0))))
    with st.container(border=True):
        st.markdown(f"**{_STAGE_LABELS.get(stage, 'Processing')}**")
        st.progress(progress, text=f"{progress}% · {_STAGE_LABELS.get(stage, stage)}")
        st.caption(
            "Stages: Sanitizing → Recalling memory → Analysing → Ranking hypotheses"
        )
        if job_status in {"queued", "running", "cancel_requested"}:
            if job_status == "cancel_requested":
                st.info(
                    "Cancellation requested. A current provider request cannot be "
                    "interrupted; RecallX will stop before saving results."
                )
            elif st.button("Cancel investigation", key=f"cancel_job_{job_id}"):
                try:
                    cancelled = api.cancel_investigation_job(job_id)
                    if cancelled.get("status") == "cancel_requested":
                        st.toast("Cancellation requested", icon="⏹")
                    elif cancelled.get("status") in {"complete", "failed", "cancelled"}:
                        st.info("This investigation has already finished.")
                    else:
                        st.info("Investigation is already saving its results; cancellation is no longer safe.")
                    st.rerun(scope="fragment")
                except APIError:
                    st.error("The cancellation request could not be sent.")
        elif job_status == "complete":
            result = job.get("result")
            if result:
                st.session_state["current_investigation"] = result
                st.session_state["current_incident_id"] = job_incident_id
                paired = st.session_state.setdefault("impact_runs", {})
                paired.setdefault(job_incident_id, {})[
                    bool(job.get("memory_enabled"))
                ] = result
                st.session_state.pop("active_investigation_job", None)
                st.session_state.pop("active_investigation_incident", None)
                st.toast("Investigation complete · verify every hypothesis", icon="✅")
                st.rerun()
            else:
                st.error("The backend completed the job without an investigation result.")
        elif job_status == "cancelled":
            st.info("Investigation cancelled before results were saved.")
            st.session_state.pop("active_investigation_job", None)
            st.session_state.pop("active_investigation_incident", None)
        elif job_status == "failed":
            st.error(job.get("error") or "The investigation failed. Retry from the selected incident.")


active_job = st.session_state.get("active_investigation_job")
active_job_incident = st.session_state.get("active_investigation_incident")
if active_job and active_job_incident == selected_id:
    st.subheader("Live investigation progress")
    _render_investigation_progress(active_job, selected_id)

runs = st.session_state.get("impact_runs", {}).get(selected_id, {})
if runs:
    st.subheader("Memory impact")
    off = runs.get(False)
    on = runs.get(True)
    if off and on:
        off_causes = [item.get("description", "") for item in (off.get("analysis") or {}).get("possible_causes", [])]
        on_causes = [item.get("description", "") for item in (on.get("analysis") or {}).get("possible_causes", [])]
        added_causes = [cause for cause in on_causes if cause not in off_causes]
        changed = any(
            left != right for left, right in zip(off_causes, on_causes)
        ) or len(off_causes) != len(on_causes)
        a, b, c = st.columns(3)
        a.metric("Without memory", len(off_causes), help="Ranked hypotheses returned without historical context.")
        b.metric("With memory", len(on_causes), help="Ranked hypotheses returned with company history enabled.")
        c.metric("Additional hypotheses", len(added_causes))
        left, right = st.columns(2)
        with left:
            st.markdown("**Memory OFF**")
            for index, cause in enumerate(off_causes, 1):
                st.write(f"{index}. {cause}")
        with right:
            st.markdown("**Memory ON**")
            for index, cause in enumerate(on_causes, 1):
                st.write(f"{index}. {cause}")
        if added_causes:
            st.info("New hypotheses surfaced with memory: " + " · ".join(added_causes))
        elif changed:
            st.info("Memory changed the hypothesis ordering or set. Compare both evidence lists before drawing a conclusion.")
        else:
            st.caption("The hypothesis list was unchanged in this pair. Memory may still provide relevant historical evidence.")
        extra_memories = memory_display_allowed(True, on.get("recalled_memories"))
        if extra_memories:
            st.markdown("**Historical evidence available only in the Memory ON run**")
            for memory in extra_memories:
                st.write(f"• {memory.get('summary', 'Historical record')}")
        st.caption("This is a paired observation, not a claim that memory improved accuracy or diagnosis time.")

investigation = st.session_state.get("current_investigation")
if investigation and investigation.get("incident_id") == selected_id:
    analysis = investigation.get("analysis") or {}
    st.divider()
    st.warning("UNCONFIRMED HYPOTHESES — AI output is investigative guidance. An engineer must verify the root cause and any recommendation.")
    warnings = investigation.get("warnings") or []
    for warning in warnings:
        warning_text = str(warning)
        if "Hindsight" in warning_text or "memory" in warning_text.lower():
            st.info("Memory unavailable; this investigation was analysed without historical company context.")
        else:
            st.caption(warning_text)

    m1, m2, m3 = st.columns(3)
    m1.metric("Category", str(analysis.get("category") or "—").upper())
    m2.metric("Severity", severity_label(analysis.get("severity")))
    m3.metric("Historical memories", len(memory_display_allowed(
        bool(investigation.get("memory_enabled")),
        investigation.get("recalled_memories"),
    )))
    st.subheader("Ranked hypotheses")
    for index, cause in enumerate(analysis.get("possible_causes", []), 1):
        with st.container(border=True):
            st.markdown(f"**{index:02d} · {cause.get('description', 'Possible cause')}**")
            evidence = cause.get("log_evidence")
            if isinstance(evidence, list):
                for line in evidence:
                    st.write(f"• {line}")
            elif evidence:
                st.write(evidence)
            else:
                st.caption("No supporting log evidence was returned.")
    st.subheader("Investigation steps")
    for index, step in enumerate(analysis.get("investigation_steps", []), 1):
        st.write(f"{index}. {step}")

    recalled = memory_display_allowed(
        bool(investigation.get("memory_enabled")),
        investigation.get("recalled_memories"),
    )
    st.subheader("Historical evidence")
    if not investigation.get("memory_enabled"):
        st.info("Memory is OFF. No historical memory was retrieved or included in this analysis.")
    elif not recalled:
        st.caption("No relevant historical memories were returned for this company and incident.")
    for memory in recalled:
        with st.container(border=True):
            st.markdown(f"**{memory.get('summary', 'Historical incident')}**")
            st.caption(
                f"{outcome_label(memory.get('outcome'))} · "
                f"Source {memory.get('source_incident_id', 'not supplied')}"
            )
            st.write(memory.get("relevance_reason", "Retrieved from company-scoped history."))

    recommendations = investigation.get("recommendations", [])
    st.subheader("Recommendations")
    st.caption("No remediation is executed. Record only the outcome an engineer actually observed.")
    outcome_buttons = [
        ("confirmed_success", "Confirmed"),
        ("rejected", "Rejected"),
        ("attempted_failed", "Attempted · failed"),
        ("modified", "Modified"),
        ("not_investigated", "Not investigated"),
    ]

    for index, recommendation in enumerate(recommendations, 1):
        rec_id = recommendation.get("id")
        with st.expander(
            f"{index:02d} · {recommendation.get('title', 'Recommendation')} · "
            f"{outcome_label(recommendation.get('status'))}",
            expanded=index == 1,
        ):
            st.write(recommendation.get("action", ""))
            st.caption(recommendation.get("rationale", ""))
            cols = st.columns(5)
            for col, (outcome_value, outcome_text) in zip(cols, outcome_buttons):
                with col:
                    if st.button(outcome_text, key=f"choose_{rec_id}_{outcome_value}", use_container_width=True):
                        st.session_state[f"feedback_choice_{rec_id}"] = outcome_value
            selected_outcome = st.session_state.get(f"feedback_choice_{rec_id}")
            if not selected_outcome:
                st.caption("Choose the observed outcome to reveal only the relevant feedback fields.")
                continue

            reason = None
            confirmed_root_cause = None
            resolution = None
            modified_recommendation = None
            if selected_outcome == "confirmed_success":
                confirmed_root_cause = st.text_input("Engineer-confirmed root cause", key=f"root_{rec_id}")
                resolution = st.text_area("Verified resolution", key=f"resolution_{rec_id}", height=90)
            elif selected_outcome in {"rejected", "attempted_failed"}:
                reason = st.text_area("Reason and evidence", key=f"reason_{rec_id}", height=90)
            elif selected_outcome == "modified":
                modified_recommendation = st.text_area("Modified recommendation", key=f"modified_{rec_id}", height=90)
                reason = st.text_input("Optional reason", key=f"modified_reason_{rec_id}") or None
            elif selected_outcome == "not_investigated":
                reason = st.text_input("Optional note", key=f"not_investigated_{rec_id}") or None

            if st.button("Save engineer feedback", key=f"save_{rec_id}", type="primary"):
                payload = {
                    "recommendation_id": rec_id,
                    "outcome": selected_outcome,
                    "reason": reason,
                    "confirmed_root_cause": confirmed_root_cause,
                    "resolution": resolution,
                    "modified_recommendation": modified_recommendation,
                }
                if selected_outcome == "confirmed_success" and not (confirmed_root_cause and resolution):
                    st.error("A confirmed outcome requires both the verified root cause and resolution.")
                elif selected_outcome in {"rejected", "attempted_failed"} and not reason:
                    st.error("Add the evidence or reason for this outcome.")
                elif selected_outcome == "modified" and not modified_recommendation:
                    st.error("Describe the modified recommendation before saving.")
                else:
                    try:
                        saved = api.submit_feedback(selected_id, payload)
                        if saved.get("memory_retained"):
                            st.success("Saved to records · Retained in memory")
                        elif selected_outcome == "not_investigated":
                            st.info("Saved to records · Not retained as a failure")
                        else:
                            st.warning(
                                saved.get(
                                    "message",
                                    "Saved to records · Memory retention is pending or unavailable",
                                )
                            )
                        st.session_state.pop(f"feedback_choice_{rec_id}", None)
                    except APIError:
                        st.error("Feedback could not be saved. Privacy scanning may have failed; no unsanitized feedback was stored.")

    # Build a postmortem from the sanitized record, analysis, recommendations and saved feedback.
    try:
        full_record = api.get_incident(selected_id)
    except APIError:
        full_record = incident_snapshot
    feedback_items = full_record.get("feedback", []) or []
    lines = [
        f"# Postmortem: {incident.get('title', 'Incident')}",
        "",
        f"- Company: {incident.get('company_id', '')}",
        f"- Service: {incident.get('service_name', '')}",
        f"- Environment: {incident.get('environment', '')}",
        f"- Status: {incident.get('status', '')}",
        f"- Created: {incident.get('created_at', '')}",
        "",
        "## Timeline",
        f"- Incident submitted: {incident.get('created_at', 'Not available')}",
        *[f"- Feedback recorded: {entry.get('created_at', '')} — {outcome_label(entry.get('outcome'))}" for entry in feedback_items],
        "",
        "## Evidence and hypotheses",
        *[f"- **{cause.get('description', 'Hypothesis')}** — {cause.get('log_evidence', 'No evidence supplied')}" for cause in analysis.get('possible_causes', [])],
        "",
        "## Recommended actions",
        *[f"- **{rec.get('title', 'Recommendation')}** — {rec.get('action', '')} (status: {outcome_label(rec.get('status'))})" for rec in recommendations],
        "",
        "## Verified outcome and lessons",
        *(
            [
                f"- {outcome_label(entry.get('outcome'))}: "
                f"{entry.get('confirmed_root_cause') or entry.get('resolution') or entry.get('modified_recommendation') or entry.get('reason') or 'No detail recorded.'}"
                for entry in feedback_items
            ]
            if feedback_items
            else ["- No engineer-verified outcome has been recorded yet."]
        ),
        "",
        "> AI-generated hypotheses remain unconfirmed until an engineer verifies them.",
    ]
    report = "\n".join(lines)
    st.divider()
    st.subheader("Postmortem export")
    st.caption("The report uses sanitized incident and feedback records. Review it before sharing.")
    st.code(report, language="markdown")
    st.download_button(
        "Download report (.md)",
        data=report.encode("utf-8"),
        file_name=f"recallx-postmortem-{selected_id[:8]}.md",
        mime="text/markdown",
        use_container_width=True,
    )
    st.download_button(
        "Download report (.pdf)",
        data=markdown_to_pdf(report),
        file_name=f"recallx-postmortem-{selected_id[:8]}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
