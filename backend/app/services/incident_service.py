
import json
import sqlite3
import uuid
import logging

logger = logging.getLogger(__name__)

from datetime import datetime, timezone
from typing import Callable, Mapping, Protocol

from backend.app.db.database import get_connection
from backend.app.models.domain import (
    Incident,
    IncidentStatus,
    SourceType,
    Severity,
    RootCauseStatus,
    Recommendation,
    RecommendationStatus,
    Feedback,
    FeedbackOutcome,
    MemoryRetentionStatus,
)
from backend.app.schemas.api import (
    CreateIncidentRequest,
    CreateIncidentResponse,
    RedactionSummary,
    InvestigateIncidentRequest,
    InvestigateIncidentResponse,
    AnalysisResponse,
    RecalledMemory as APIRecalledMemory,
    RecommendationResponse,
    SubmitFeedbackRequest,
    SubmitFeedbackResponse,
)


# --------------------------------------------------
# PRIVACY SCANNER INTERFACE
# --------------------------------------------------

class RedactionResultProtocol(Protocol):
    sanitized_text: str
    redactions_by_type: Mapping[str, int]
    total_redactions: int


class PrivacyScannerProtocol(Protocol):
    def sanitize(self, text: str) -> RedactionResultProtocol:
        ...


# --------------------------------------------------
# SERVICE ERRORS
# --------------------------------------------------

class IncidentServiceError(Exception):
    """Base exception for incident service errors."""


class CompanyNotFoundError(IncidentServiceError):
    """Requested company does not exist."""


class IncidentNotFoundError(IncidentServiceError):
    """Requested incident does not exist."""


class RecommendationNotFoundError(IncidentServiceError):
    """Requested recommendation does not exist."""


class PrivacyScanFailure(IncidentServiceError):
    """Privacy scanning failed."""


class IncidentPersistenceError(IncidentServiceError):
    """Incident could not be saved."""


class InvestigationFailure(IncidentServiceError):
    """Investigation could not be completed."""


class FeedbackPersistenceError(IncidentServiceError):
    """Feedback could not be saved."""


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def current_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def generate_id() -> str:
    return str(uuid.uuid4())


def row_to_incident(row) -> Incident:
    return Incident(
        id=row["id"],
        company_id=row["company_id"],
        title=row["title"],
        service_name=row["service_name"],
        environment=row["environment"],
        source_type=SourceType(row["source_type"]),
        sanitized_content=row["sanitized_content"],
        created_at=row["created_at"],
        status=IncidentStatus(row["status"]),
        category=row["category"],
        severity=(
            Severity(row["severity"])
            if row["severity"]
            else None
        ),
        possible_causes=json.loads(row["possible_causes"]),
        investigation_steps=json.loads(row["investigation_steps"]),
        root_cause_status=RootCauseStatus(
            row["root_cause_status"]
        ),
        confirmed_root_cause=row["confirmed_root_cause"],
        resolution=row["resolution"],
        memory_enabled=(
            bool(row["memory_enabled"])
            if row["memory_enabled"] is not None
            else None
        ),
    )


def row_to_recommendation(row) -> Recommendation:
    return Recommendation(
        id=row["id"],
        incident_id=row["incident_id"],
        title=row["title"],
        action=row["action"],
        rationale=row["rationale"],
        created_at=row["created_at"],
        source_memory_ids=json.loads(row["source_memory_ids"]),
        status=RecommendationStatus(row["status"]),
    )


# --------------------------------------------------
# INCIDENT SERVICE
# --------------------------------------------------

class IncidentService:

    def __init__(
        self,
        privacy_scanner: PrivacyScannerProtocol,
        groq_engine=None,
        hindsight_memory=None,
    ):
        self.privacy_scanner = privacy_scanner
        self._groq_engine = groq_engine
        self._hindsight_memory = hindsight_memory

    # --------------------------------------------------
    # LAZY SERVICE INITIALIZATION
    # --------------------------------------------------

    def _get_groq_engine(self):
        if self._groq_engine is None:
            from backend.app.services.groq_engine import GroqEngine
            self._groq_engine = GroqEngine()

        return self._groq_engine

    def _get_hindsight_memory(self):
        if self._hindsight_memory is None:
            from backend.app.services.hindsight_memory import (
                HindsightMemory,
            )
            self._hindsight_memory = HindsightMemory()

        return self._hindsight_memory

    # --------------------------------------------------
    # CREATE INCIDENT
    # --------------------------------------------------

    def create_incident(
        self,
        request: CreateIncidentRequest,
    ) -> CreateIncidentResponse:

        # Privacy scanning must happen before persistence.

        try:
            result = self.privacy_scanner.sanitize(
                request.content
            )

            sanitized_content = result.sanitized_text
            redactions_by_type = dict(
                result.redactions_by_type
            )
            total_redactions = result.total_redactions

            if (
                not isinstance(sanitized_content, str)
                or not sanitized_content.strip()
            ):
                raise ValueError("Invalid sanitized content.")

            if (
                not isinstance(total_redactions, int)
                or isinstance(total_redactions, bool)
                or total_redactions < 0
            ):
                raise ValueError("Invalid redaction count.")

            for redaction_type, count in redactions_by_type.items():
                if (
                    not isinstance(redaction_type, str)
                    or not isinstance(count, int)
                    or isinstance(count, bool)
                    or count < 0
                ):
                    raise ValueError("Invalid redaction summary.")

        except Exception:
            raise PrivacyScanFailure(
                "Privacy scanning failed. The incident was not saved."
            ) from None

        incident_id = generate_id()
        created_at = current_timestamp()

        # Persist only sanitized content.

        try:
            with get_connection() as connection:

                company = connection.execute(
                    "SELECT id FROM companies WHERE id = ?",
                    (request.company_id,),
                ).fetchone()

                if company is None:
                    raise CompanyNotFoundError(
                        "The requested company does not exist."
                    )

                connection.execute(
                    """
                    INSERT INTO incidents (
                        id,
                        company_id,
                        title,
                        service_name,
                        environment,
                        source_type,
                        sanitized_content,
                        created_at,
                        status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        incident_id,
                        request.company_id,
                        request.title,
                        request.service_name,
                        request.environment,
                        request.source_type,
                        sanitized_content,
                        created_at,
                        "submitted",
                    ),
                )

        except CompanyNotFoundError:
            raise

        except sqlite3.Error:
            raise IncidentPersistenceError(
                "The incident could not be saved."
            ) from None

        return CreateIncidentResponse(
            id=incident_id,
            company_id=request.company_id,
            title=request.title,
            service_name=request.service_name,
            environment=request.environment,
            source_type=request.source_type,
            created_at=created_at,
            status="submitted",
            sanitized_preview=sanitized_content[:500],
            redaction=RedactionSummary(
                total_redactions=total_redactions,
                by_type=redactions_by_type,
            ),
        )

    # --------------------------------------------------
    # GET INCIDENT
    # --------------------------------------------------

    def _load_incident(self, incident_id: str) -> Incident:

        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM incidents
                WHERE id = ?
                """,
                (incident_id,),
            ).fetchone()

        if row is None:
            raise IncidentNotFoundError(
                "Incident not found."
            )

        return row_to_incident(row)

    # --------------------------------------------------
    # INVESTIGATE INCIDENT
    # --------------------------------------------------

    def investigate_incident(
        self,
        incident_id: str,
        request: InvestigateIncidentRequest,
        progress_callback: Callable[[str], None] | None = None,
    ) -> InvestigateIncidentResponse:

        if progress_callback:
            progress_callback("sanitizing")
        incident = self._load_incident(incident_id)

        warnings = []
        recalled_memories = []
        memory_context = []

        # 1. Recall only when explicitly enabled.

        if progress_callback:
            progress_callback("recalling_memory")

        if request.memory_enabled:

            try:
                memory_results = self._get_hindsight_memory().recall(
                    company_id=incident.company_id,
                    query=(
                        f"{incident.title}. "
                        f"Service: {incident.service_name}. "
                        f"{f'Category: {incident.category}. ' if incident.category else ''}"
                        f"Environment: {incident.environment}. "
                        f"{incident.sanitized_content}"
                    ),
                    limit=5,
                )

                for memory in memory_results:

                    memory_id = getattr(memory, "id", None)
                    memory_summary = getattr(
                        memory,
                        "summary",
                        None,
                    )
                    memory_type = getattr(
                        memory,
                        "memory_type",
                        "unknown",
                    )
                    source_incident_id = getattr(
                        memory,
                        "source_incident_id",
                        None,
                    )
                    memory_outcome = (
                        getattr(memory, "outcome", None)
                        or "unknown"
                    )

                    # Do not inject incomplete memory records.

                    if not memory_id or not memory_summary:
                        warnings.append(
                            "An incomplete recalled memory was skipped."
                        )
                        continue

                    memory_context.append({
                        "id": str(memory_id),
                        "summary": str(memory_summary),
                        "memory_type": str(memory_type),
                        "outcome": str(memory_outcome),
                        "source_incident_id": source_incident_id,
                    })

                    # Never invent a source incident ID.

                    if not source_incident_id:
                        warnings.append(
                            "A recalled memory lacked source incident "
                            "metadata and was not included in the "
                            "API memory list."
                        )
                        continue

                    recalled_memories.append(
                        APIRecalledMemory(
                            id=str(memory_id),
                            source_incident_id=str(
                                source_incident_id
                            ),
                            summary=str(memory_summary),
                            outcome=str(memory_outcome),
                            relevance_reason=(
                                "Retrieved by Hindsight for the "
                                "current incident query. Retrieval "
                                "scores, when available, indicate "
                                "retrieval relevance, not proof that "
                                "historical facts are verified."
                            ),
                            tags=list(getattr(memory, "tags", ()) or ()),
                            service_name=getattr(
                                memory, "service_name", None
                            ),
                            category=getattr(memory, "category", None),
                            environment=getattr(
                                memory, "environment", None
                            ),
                            scores=getattr(memory, "scores", None),
                            proof_count=getattr(
                                memory, "proof_count", None
                            ),
                        )
                    )

            except Exception:
                warnings.append(
                    "Hindsight recall was unavailable. "
                    "Investigation continued without historical memories."
                )

        # Memory OFF skips recall completely.
        # Feedback retention remains independently available.

        # 2. Ask Groq to analyze the incident.

        if progress_callback:
            progress_callback("analysing")

        try:
            investigation = (
                self._get_groq_engine().analyze_investigation(
                    sanitized_content=incident.sanitized_content,
                    title=incident.title,
                    service_name=incident.service_name,
                    environment=incident.environment,
                    recalled_memories=memory_context,
                )
            )

        except Exception as exc:
            logger.exception("Groq investigation failed: %s", exc)
            raise InvestigationFailure(
                "AI investigation failed. Please retry."
            ) from exc

        analysis = investigation.analysis

        if progress_callback:
            progress_callback("ranking_hypotheses")

        # 3. Save analysis and recommendations together.

        recommendation_responses = []
        created_at = current_timestamp()

        try:
            with get_connection() as connection:

                connection.execute(
                    """
                    UPDATE incidents
                    SET
                        status = ?,
                        category = ?,
                        severity = ?,
                        possible_causes = ?,
                        investigation_steps = ?,
                        root_cause_status = ?,
                        memory_enabled = ?
                    WHERE id = ?
                    """,
                    (
                        "investigated",
                        analysis.category,
                        analysis.severity,
                        json.dumps(
                            [
                                cause.model_dump()
                                for cause in analysis.possible_causes
                            ]
                        ),
                        json.dumps(analysis.investigation_steps),
                        "unconfirmed",
                        int(request.memory_enabled),
                        incident_id,
                    ),
                )

                available_memory_ids = {
                    item["id"]
                    for item in memory_context
                }

                for draft in investigation.recommendations:

                    recommendation_id = generate_id()

                    valid_memory_ids = [
                        memory_id
                        for memory_id in draft.source_memory_ids
                        if memory_id in available_memory_ids
                    ]

                    connection.execute(
                        """
                        INSERT INTO recommendations (
                            id,
                            incident_id,
                            title,
                            action,
                            rationale,
                            source_memory_ids,
                            status,
                            created_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            recommendation_id,
                            incident_id,
                            draft.title,
                            draft.action,
                            draft.rationale,
                            json.dumps(valid_memory_ids),
                            "pending",
                            created_at,
                        ),
                    )

                    recommendation_responses.append(
                        RecommendationResponse(
                            id=recommendation_id,
                            title=draft.title,
                            action=draft.action,
                            rationale=draft.rationale,
                            source_memory_ids=valid_memory_ids,
                            status="pending",
                        )
                    )

        except sqlite3.Error:
            raise IncidentPersistenceError(
                "Investigation results could not be saved."
            ) from None

        return InvestigateIncidentResponse(
            incident_id=incident_id,
            memory_enabled=request.memory_enabled,
            analysis=analysis,
            recalled_memories=recalled_memories,
            recommendations=recommendation_responses,
            warnings=warnings,
        )

    # --------------------------------------------------
    # SUBMIT ENGINEER FEEDBACK
    # --------------------------------------------------

    def submit_feedback(
        self,
        incident_id: str,
        request: SubmitFeedbackRequest,
    ) -> SubmitFeedbackResponse:

        incident = self._load_incident(incident_id)

        recommendation = None

        # 1. Verify recommendation ownership.

        if request.recommendation_id:

            with get_connection() as connection:
                row = connection.execute(
                    """
                    SELECT *
                    FROM recommendations
                    WHERE id = ? AND incident_id = ?
                    """,
                    (
                        request.recommendation_id,
                        incident_id,
                    ),
                ).fetchone()

            if row is None:
                raise RecommendationNotFoundError(
                    "Recommendation not found for this incident."
                )

            recommendation = row_to_recommendation(row)

        # 2. Sanitize every feedback text field before persistence.
        # Fail closed: if scanning fails, nothing is saved to SQLite or Hindsight.

        def sanitize_feedback_field(value):
            if value is None:
                return None

            try:
                result = self.privacy_scanner.sanitize(value)
                sanitized = result.sanitized_text
                redactions_by_type = dict(result.redactions_by_type)
                total_redactions = result.total_redactions

                if not isinstance(sanitized, str):
                    raise ValueError("Invalid sanitized feedback.")

                if (
                    not isinstance(total_redactions, int)
                    or isinstance(total_redactions, bool)
                    or total_redactions < 0
                ):
                    raise ValueError("Invalid redaction count.")

                for redaction_type, count in redactions_by_type.items():
                    if (
                        not isinstance(redaction_type, str)
                        or not isinstance(count, int)
                        or isinstance(count, bool)
                        or count < 0
                    ):
                        raise ValueError("Invalid redaction summary.")

                return sanitized

            except Exception:
                raise PrivacyScanFailure(
                    "Privacy scanning failed. Feedback was not saved."
                ) from None

        sanitized_reason = sanitize_feedback_field(request.reason)
        sanitized_root_cause = sanitize_feedback_field(
            request.confirmed_root_cause
        )
        sanitized_resolution = sanitize_feedback_field(request.resolution)
        sanitized_modified_recommendation = sanitize_feedback_field(
            request.modified_recommendation
        )

        # 3. Build feedback using sanitized values only.

        outcome = FeedbackOutcome(request.outcome)

        feedback_id = generate_id()
        created_at = current_timestamp()

        feedback = Feedback(
            id=feedback_id,
            incident_id=incident_id,
            recommendation_id=request.recommendation_id,
            outcome=outcome,
            created_at=created_at,
            reason=sanitized_reason,
            confirmed_root_cause=sanitized_root_cause,
            resolution=sanitized_resolution,
            modified_recommendation=sanitized_modified_recommendation,
            memory_retention_status=MemoryRetentionStatus.PENDING,
        )

        # 3. Save engineer feedback first.
        # Hindsight failure must never erase this record.

        try:
            with get_connection() as connection:

                connection.execute(
                    """
                    INSERT INTO feedback (
                        id,
                        incident_id,
                        recommendation_id,
                        outcome,
                        reason,
                        confirmed_root_cause,
                        resolution,
                        modified_recommendation,
                        created_at,
                        memory_retention_status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        feedback.id,
                        feedback.incident_id,
                        feedback.recommendation_id,
                        feedback.outcome.value,
                        feedback.reason,
                        feedback.confirmed_root_cause,
                        feedback.resolution,
                        feedback.modified_recommendation,
                        feedback.created_at,
                        "pending",
                    ),
                )

                if recommendation:

                    connection.execute(
                        """
                        UPDATE recommendations
                        SET status = ?
                        WHERE id = ? AND incident_id = ?
                        """,
                        (
                            outcome.value,
                            recommendation.id,
                            incident_id,
                        ),
                    )

                # Only engineer-confirmed success confirms root cause.

                if outcome == FeedbackOutcome.CONFIRMED_SUCCESS:

                    connection.execute(
                        """
                        UPDATE incidents
                        SET
                            status = 'resolved',
                            root_cause_status = 'confirmed',
                            confirmed_root_cause = ?,
                            resolution = ?
                        WHERE id = ?
                        """,
                        (
                            feedback.confirmed_root_cause,
                            feedback.resolution,
                            incident_id,
                        ),
                    )

                elif outcome == FeedbackOutcome.ATTEMPTED_FAILED:

                    connection.execute(
                        """
                        UPDATE incidents
                        SET status = 'unresolved'
                        WHERE id = ?
                        """,
                        (incident_id,),
                    )

        except sqlite3.Error:
            raise FeedbackPersistenceError(
                "Engineer feedback could not be saved."
            ) from None

        # 4. Retain eligible feedback in Hindsight.
        # Retention is independent of the recall ON/OFF setting.

        if outcome == FeedbackOutcome.NOT_INVESTIGATED:

            return SubmitFeedbackResponse(
                incident_id=incident_id,
                recommendation_id=request.recommendation_id,
                outcome=outcome.value,
                memory_retained=False,
                message=(
                    "Feedback saved. Not investigated outcomes "
                    "are not retained as failures."
                ),
            )

        try:
            retained = self._get_hindsight_memory().retain_feedback(
                incident=incident,
                feedback=feedback,
                recommendation=recommendation,
            )

            retention_status = (
                "retained" if retained else "failed"
            )

        except Exception:
            retained = False
            retention_status = "failed"

        # 5. Update retention status without losing saved feedback.

        try:
            with get_connection() as connection:
                connection.execute(
                    """
                    UPDATE feedback
                    SET memory_retention_status = ?
                    WHERE id = ?
                    """,
                    (
                        retention_status,
                        feedback_id,
                    ),
                )

        except sqlite3.Error:
            retained = False

        if retained:
            message = (
                "Engineer feedback saved and retained in Hindsight."
            )
        else:
            message = (
                "Engineer feedback saved in SQLite, but Hindsight "
                "retention failed or could not be confirmed."
            )

        return SubmitFeedbackResponse(
            incident_id=incident_id,
            recommendation_id=request.recommendation_id,
            outcome=outcome.value,
            memory_retained=retained,
            message=message,
        )
