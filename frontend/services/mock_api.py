"""Synthetic API implementation for independent frontend development.

This module is used only when RECALLX_API_MODE=mock. Its memory and analysis
results are simulated and must never be described as real Hindsight/Groq data.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import re
from uuid import uuid4

from frontend.services.api_client import APIError


COMPANIES = [
    {"id": "technova", "name": "TechNova", "description": "Online order handling"},
    {"id": "cloudworks", "name": "CloudWorks", "description": "Cloud services and APIs"},
]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _mock_redact(text: str) -> tuple[str, dict[str, int]]:
    """Lightweight mock-only preview; backend Privacy Guard remains authoritative."""
    counts: dict[str, int] = {}

    def apply(pattern: str, kind: str, value: str, flags: int = 0) -> None:
        nonlocal text
        regex = re.compile(pattern, flags)
        text, number = regex.subn(value, text)
        if number:
            counts[kind] = counts.get(kind, 0) + number

    apply(r"(?i)(\bpassword\s*[:=]\s*)[^\s,;]+", "password", r"\1[REDACTED:PASSWORD]")
    apply(r"(?i)(\b(?:api[_-]?key|access[_-]?token|secret[_-]?key)\s*[:=]\s*)[^\s,;]+", "api_key", r"\1[REDACTED:API_KEY]")
    apply(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "email", "[REDACTED:EMAIL]")

    def ip_repl(match: re.Match[str]) -> str:
        candidate = match.group(0)
        parts = candidate.split(".")
        if len(parts) == 4 and all(part.isdigit() and 0 <= int(part) <= 255 for part in parts):
            counts["ip"] = counts.get("ip", 0) + 1
            return "[REDACTED:IP]"
        return candidate

    text = re.sub(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])", ip_repl, text)
    return text, counts


class MockAPI:
    mode = "mock"

    def __init__(self) -> None:
        self.incidents: dict[str, dict] = {}
        self.recommendations: dict[str, dict] = {}
        self.feedback: list[dict] = []
        self.memories: list[dict] = []
        self.investigation_jobs: dict[str, dict] = {}

    def health(self) -> dict:
        return {"status": "ok", "version": "1.0.0"}

    def get_companies(self) -> dict:
        return {"items": deepcopy(COMPANIES)}

    def create_incident(self, payload: dict) -> dict:
        clean_text, counts = _mock_redact(payload["content"])
        incident_id = str(uuid4())
        created_at = _now()
        incident = {
            "id": incident_id,
            "company_id": payload["company_id"],
            "title": payload["title"],
            "service_name": payload["service_name"],
            "environment": payload["environment"],
            "source_type": payload["source_type"],
            "sanitized_content": clean_text,
            "created_at": created_at,
            "status": "submitted",
            "category": None,
            "severity": None,
            "possible_causes": [],
            "investigation_steps": [],
            "root_cause_status": "unconfirmed",
            "confirmed_root_cause": None,
            "resolution": None,
            "memory_enabled": None,
        }
        self.incidents[incident_id] = incident
        return {
            "incident": {
                "id": incident_id,
                "company_id": incident["company_id"],
                "title": incident["title"],
                "service_name": incident["service_name"],
                "environment": incident["environment"],
                "source_type": incident["source_type"],
                "created_at": created_at,
                "status": "submitted",
                "sanitized_preview": clean_text[:500],
                "redaction": {"total_redactions": sum(counts.values()), "by_type": counts},
            }
        }

    @staticmethod
    def _analysis_for(incident: dict) -> dict:
        text = (incident.get("sanitized_content") or "").lower()
        title = (incident.get("title") or "").lower()
        combined = text + " " + title
        if "502" in combined or "payment" in combined or "gateway" in combined:
            category, severity = "api", "high"
            causes = [
                {"id": "cause-gateway", "description": "Payment gateway upstream failure", "log_evidence": "HTTP 502 responses indicate an upstream gateway failure."},
                {"id": "cause-proxy", "description": "Reverse proxy or load balancer misconfiguration", "log_evidence": "Inspect upstream routing and proxy error logs around the 502 responses."},
                {"id": "cause-deploy", "description": "Recent deployment or network path regression", "log_evidence": "Correlate the first failure with deployment and network events."},
            ]
            steps = ["Check payment gateway health and upstream response codes", "Inspect proxy and load balancer logs", "Compare failures with recent deployments and network changes"]
            recs = [
                ("Verify payment gateway health", "Check upstream status, latency, and gateway error rates", "HTTP 502 responses are consistent with an upstream gateway failure."),
                ("Inspect proxy routing", "Review proxy upstream targets and load balancer health", "A proxy or routing failure can surface as a 502 response."),
            ]
        else:
            category, severity = "database", "high"
            causes = [
                {"id": "cause-pool", "description": "Possible database connection-pool exhaustion", "log_evidence": "Connection acquisition and timeout messages can be consistent with pool saturation; verify active and idle connection counts."},
                {"id": "cause-network", "description": "Possible network connectivity interruption", "log_evidence": "Timeouts may also result from packet loss, routing changes, or database reachability problems."},
            ]
            steps = ["Inspect active, idle, and waiting database connections", "Check connection-pool limits and acquisition timeouts", "Verify network reachability and database-side connection logs"]
            recs = [
                ("Inspect database connection pool", "Check active, idle, and waiting connections and compare them with configured limits", "A verified historical timeout can support checking pool pressure, but this remains a hypothesis."),
                ("Verify database network path", "Check DNS resolution, TCP connectivity, packet loss, and recent network changes", "Database timeouts can also be caused by network connectivity failures."),
            ]
        return {
            "category": category,
            "severity": severity,
            "possible_causes": causes,
            "investigation_steps": steps,
            "root_cause_status": "unconfirmed",
            "recommendation_templates": recs,
        }

    def investigate(self, incident_id: str, payload: dict) -> dict:
        incident = self.incidents.get(incident_id)
        if not incident:
            raise APIError("Incident not found.", 404, "NOT_FOUND")
        analysis = self._analysis_for(incident)
        recalled: list[dict] = []
        if payload.get("memory_enabled") is True:
            words = set(re.findall(r"[a-z0-9]{4,}", incident["sanitized_content"].lower() + " " + incident["title"].lower()))
            matches = []
            for memory in self.memories:
                if memory["company_id"] != incident["company_id"]:
                    continue
                memory_words = set(re.findall(r"[a-z0-9]{4,}", memory["summary"].lower()))
                overlap = len(words & memory_words)
                if overlap >= 1:
                    matches.append((overlap, memory))
            matches.sort(key=lambda item: item[0], reverse=True)
            for _, memory in matches[:3]:
                recalled.append({
                    "id": memory["id"],
                    "source_incident_id": memory["source_incident_id"],
                    "summary": memory["summary"],
                    "outcome": memory["outcome"],
                    "relevance_reason": "Mock retrieval: matching company, service context, and incident terms.",
                })
        recommendations = []
        for title, action, rationale in analysis.pop("recommendation_templates"):
            rec_id = str(uuid4())
            recommendation = {
                "id": rec_id,
                "incident_id": incident_id,
                "title": title,
                "action": action,
                "rationale": rationale if not recalled else rationale + " Historical evidence is displayed above; verify that its conditions match this incident.",
                "source_memory_ids": [item["id"] for item in recalled],
                "status": "pending",
                "created_at": _now(),
            }
            self.recommendations[rec_id] = recommendation
            recommendations.append({key: recommendation[key] for key in ("id", "title", "action", "rationale", "source_memory_ids", "status")})
        incident.update({
            "status": "investigated",
            "category": analysis["category"],
            "severity": analysis["severity"],
            "possible_causes": analysis["possible_causes"],
            "investigation_steps": analysis["investigation_steps"],
            "memory_enabled": bool(payload.get("memory_enabled")),
        })
        incident["last_analysis"] = deepcopy(analysis)
        incident["last_recalled_memories"] = deepcopy(recalled)
        return {
            "incident_id": incident_id,
            "memory_enabled": bool(payload.get("memory_enabled")),
            "analysis": analysis,
            "recalled_memories": recalled,
            "recommendations": recommendations,
            "warnings": ["DEMO/MOCK DATA: analysis and memory retrieval are simulated."] ,
        }

    def start_investigation_job(self, incident_id: str, payload: dict) -> dict:
        """Simulate an asynchronous investigation without presenting it as live AI."""
        if incident_id not in self.incidents:
            raise APIError("Incident not found.", 404, "NOT_FOUND")
        job_id = str(uuid4())
        result = self.investigate(incident_id, payload)
        stages = [
            ("sanitizing", 12),
            ("recalling_memory", 34),
            ("analysing", 58),
            ("ranking_hypotheses", 86),
            ("complete", 100),
        ]
        self.investigation_jobs[job_id] = {
            "job_id": job_id,
            "incident_id": incident_id,
            "status": "running",
            "stage": "sanitizing",
            "progress": 12,
            "memory_enabled": bool(payload.get("memory_enabled")),
            "result": result,
            "error": None,
            "stages": stages,
            "stage_index": 0,
            "created_at": _now(),
            "updated_at": _now(),
        }
        return self.get_investigation_job(job_id)

    def get_investigation_job(self, job_id: str) -> dict:
        """Advance one synthetic stage per poll; all output remains visibly mock."""
        job = self.investigation_jobs.get(job_id)
        if job is None:
            raise APIError("Investigation job not found.", 404, "NOT_FOUND")
        if job["status"] == "running":
            job["stage_index"] = min(job["stage_index"] + 1, len(job["stages"]) - 1)
            stage, progress = job["stages"][job["stage_index"]]
            job["stage"] = stage
            job["progress"] = progress
            if stage == "complete":
                job["status"] = "complete"
            job["updated_at"] = _now()
        return {
            key: deepcopy(value)
            for key, value in job.items()
            if key not in {"stages", "stage_index"}
        }

    def cancel_investigation_job(self, job_id: str) -> dict:
        """Cancel a synthetic job before exposing its simulated result."""
        job = self.investigation_jobs.get(job_id)
        if job is None:
            raise APIError("Investigation job not found.", 404, "NOT_FOUND")
        if job["status"] != "complete":
            job["status"] = "cancelled"
            job["stage"] = "cancelled"
            job["progress"] = 100
            job["result"] = None
            job["error"] = "Mock investigation cancelled."
            job["updated_at"] = _now()
        return self.get_investigation_job(job_id)

    def submit_feedback(self, incident_id: str, payload: dict) -> dict:
        incident = self.incidents.get(incident_id)
        if not incident:
            raise APIError("Incident not found.", 404, "NOT_FOUND")
        rec_id = payload.get("recommendation_id")
        recommendation = self.recommendations.get(rec_id) if rec_id else None
        if rec_id and (not recommendation or recommendation["incident_id"] != incident_id):
            raise APIError("Recommendation does not belong to this incident.", 400, "INVALID_REQUEST")
        outcome = payload["outcome"]
        reason = payload.get("reason")
        confirmed_root_cause = payload.get("confirmed_root_cause")
        resolution = payload.get("resolution")
        modified_recommendation = payload.get("modified_recommendation")
        if outcome == "confirmed_success" and (not confirmed_root_cause or not resolution):
            raise APIError("confirmed_success requires confirmed_root_cause and resolution.", 422, "VALIDATION_ERROR")
        if outcome in {"rejected", "attempted_failed"} and not reason:
            raise APIError(f"{outcome} requires a reason.", 422, "VALIDATION_ERROR")
        if outcome == "modified" and not modified_recommendation:
            raise APIError("modified requires modified_recommendation.", 422, "VALIDATION_ERROR")
        if outcome not in {"confirmed_success", "rejected", "attempted_failed", "modified", "not_investigated"}:
            raise APIError("Unsupported feedback outcome.", 422, "VALIDATION_ERROR")
        if recommendation:
            recommendation["status"] = outcome
        feedback = {
            "id": str(uuid4()),
            "incident_id": incident_id,
            "recommendation_id": rec_id,
            "outcome": outcome,
            "reason": reason,
            "confirmed_root_cause": confirmed_root_cause,
            "resolution": resolution,
            "modified_recommendation": modified_recommendation,
            "created_at": _now(),
            "memory_retention_status": "retained" if outcome != "not_investigated" else "pending",
        }
        self.feedback.append(feedback)
        if confirmed_root_cause:
            incident["root_cause_status"] = "confirmed"
            incident["confirmed_root_cause"] = confirmed_root_cause
        if resolution:
            incident["resolution"] = resolution
        if outcome == "confirmed_success" or (confirmed_root_cause and resolution):
            incident["status"] = "resolved"
        elif outcome == "attempted_failed":
            incident["status"] = "unresolved"
        # A rejection is recorded as rejection, not as proof that a suggestion is wrong.
        if outcome in {"confirmed_success", "attempted_failed", "modified", "rejected"}:
            summary = f"{incident['title']}: {recommendation['title'] if recommendation else 'investigation outcome'} — {outcome}."
            if confirmed_root_cause:
                summary += f" Verified root cause: {confirmed_root_cause}."
            if resolution:
                summary += f" Resolution: {resolution}."
            if reason:
                summary += f" Context: {reason}."
            self.memories.append({
                "id": f"mock-memory-{uuid4()}",
                "company_id": incident["company_id"],
                "source_incident_id": incident_id,
                "summary": summary,
                "outcome": outcome,
                "relevance_reason": "Synthetic mock memory retained from engineer feedback.",
            })
        return {
            "incident_id": incident_id,
            "recommendation_id": rec_id,
            "outcome": outcome,
            "memory_retained": outcome != "not_investigated",
            "message": "Mock feedback recorded. No real Hindsight write occurred.",
        }

    def get_incident(self, incident_id: str) -> dict:
        incident = self.incidents.get(incident_id)
        if not incident:
            raise APIError("Incident not found.", 404, "NOT_FOUND")
        recs = [deepcopy(item) for item in self.recommendations.values() if item["incident_id"] == incident_id]
        feedback = [deepcopy(item) for item in self.feedback if item["incident_id"] == incident_id]
        visible_incident = {key: value for key, value in incident.items() if key not in {"last_analysis", "last_recalled_memories"}}
        return {
            "incident": deepcopy(visible_incident),
            "analysis": deepcopy(incident.get("last_analysis")),
            "recommendations": recs,
            "feedback": feedback,
        }

    def list_incidents(
        self,
        company_id: str,
        limit: int = 10,
        offset: int = 0,
        q: str = "",
        status: str | None = None,
        severity: str | None = None,
        service: str | None = None,
        sort: str = "newest",
    ) -> dict:
        """Return filtered, paginated incidents from synthetic session state."""
        if company_id not in {"technova", "cloudworks"}:
            raise APIError("Unknown company.", 400, "INVALID_REQUEST")
        if sort not in {"newest", "oldest", "severity"}:
            raise APIError("Unsupported incident sort order.", 422, "VALIDATION_ERROR")
        if status not in {None, "submitted", "investigated", "resolved", "unresolved"}:
            raise APIError("Unsupported incident status filter.", 422, "VALIDATION_ERROR")
        if severity not in {None, "critical", "high", "medium", "low"}:
            raise APIError("Unsupported severity filter.", 422, "VALIDATION_ERROR")

        items = []
        needle = (q or "").strip().lower()
        for item in self.incidents.values():
            if item["company_id"] != company_id:
                continue
            if needle and needle not in " ".join(
                str(item.get(key) or "") for key in ("title", "service_name", "status")
            ).lower():
                continue
            if status and item.get("status") != status:
                continue
            if severity and item.get("severity") != severity:
                continue
            if service and item.get("service_name") != service:
                continue
            items.append({key: item.get(key) for key in (
                "id", "company_id", "title", "service_name", "environment",
                "category", "severity", "status", "root_cause_status",
                "confirmed_root_cause", "resolution", "created_at"
            )})

        if sort == "oldest":
            items.sort(key=lambda item: item.get("created_at") or "")
        elif sort == "severity":
            rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}
            items.sort(key=lambda item: (rank.get(item.get("severity"), 4), item.get("created_at") or ""), reverse=False)
        else:
            items.sort(key=lambda item: item.get("created_at") or "", reverse=True)

        total = len(items)
        safe_limit = max(1, min(int(limit), 100))
        safe_offset = max(0, int(offset))
        return {"items": items[safe_offset:safe_offset + safe_limit], "total": total}

    def search_memories(self, company_id: str, q: str, limit: int = 5) -> dict:
        if company_id not in {"technova", "cloudworks"}:
            raise APIError("Unknown company.", 400, "INVALID_REQUEST")
        query_words = set(re.findall(r"[a-z0-9]{3,}", (q or "").lower()))
        scored = []
        for memory in self.memories:
            if memory["company_id"] != company_id:
                continue
            memory_words = set(re.findall(r"[a-z0-9]{3,}", memory["summary"].lower()))
            overlap = len(query_words & memory_words)
            if not query_words or overlap:
                scored.append((overlap, memory))
        scored.sort(key=lambda item: item[0], reverse=True)
        return {
            "company_id": company_id,
            "items": [
                {key: memory[key] for key in ("id", "source_incident_id", "summary", "outcome", "relevance_reason")}
                for _, memory in scored[:max(1, min(int(limit), 20))]
            ],
        }
