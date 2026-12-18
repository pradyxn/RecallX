
import json

from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.app.db.database import get_connection

from backend.app.schemas.api import (
    CreateIncidentRequest,
    CreateIncidentResponse,
    InvestigateIncidentRequest,
    InvestigateIncidentResponse,
    SubmitFeedbackRequest,
    SubmitFeedbackResponse,
    IncidentDetailResponse,
    IncidentRecordResponse,
    AnalysisResponse,
    RecommendationResponse,
    FeedbackRecordResponse,
    IncidentHistoryResponse,
    IncidentHistoryItem,
)

from backend.app.services.incident_service import (
    IncidentService,
    CompanyNotFoundError,
    IncidentNotFoundError,
    RecommendationNotFoundError,
    PrivacyScanFailure,
    IncidentPersistenceError,
    InvestigationFailure,
    FeedbackPersistenceError,
)


router = APIRouter()


# --------------------------------------------------
# PRIVACY SCANNER DEPENDENCY
# --------------------------------------------------

def get_incident_service() -> IncidentService:
    """
    Create the incident service using Pradyun's PrivacyGuard.

    Fail closed if privacy scanning is unavailable.
    """

    try:
        from backend.app.security.privacy_guard import PrivacyGuard

        scanner = PrivacyGuard()

        return IncidentService(
            privacy_scanner=scanner
        )

    except ImportError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Privacy scanning is not configured yet.",
        ) from None

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Privacy scanning is unavailable.",
        ) from None


# --------------------------------------------------
# CREATE INCIDENT
# --------------------------------------------------

@router.post(
    "/incidents",
    response_model=CreateIncidentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_incident(
    request: CreateIncidentRequest,
    service: IncidentService = Depends(get_incident_service),
):
    """Submit an incident after successful privacy scanning."""

    try:
        return service.create_incident(request)

    except CompanyNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The requested company does not exist.",
        ) from None

    except PrivacyScanFailure:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Privacy scanning failed. Incident was not saved.",
        ) from None

    except IncidentPersistenceError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The incident could not be saved.",
        ) from None


# --------------------------------------------------
# INVESTIGATE INCIDENT
# --------------------------------------------------

@router.post(
    "/incidents/{incident_id}/investigate",
    response_model=InvestigateIncidentResponse,
)
def investigate_incident(
    incident_id: str,
    request: InvestigateIncidentRequest,
    service: IncidentService = Depends(get_incident_service),
):
    """
    Investigate an incident using Groq and optional Hindsight recall.

    Memory OFF skips historical retrieval.
    Engineer feedback retention remains a separate operation.
    """

    try:
        return service.investigate_incident(
            incident_id=incident_id,
            request=request,
        )

    except IncidentNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found.",
        ) from None

    except InvestigationFailure:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI investigation failed. Please retry.",
        ) from None

    except IncidentPersistenceError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Investigation results could not be saved.",
        ) from None


# --------------------------------------------------
# SUBMIT ENGINEER FEEDBACK
# --------------------------------------------------

@router.post(
    "/incidents/{incident_id}/feedback",
    response_model=SubmitFeedbackResponse,
)
def submit_incident_feedback(
    incident_id: str,
    request: SubmitFeedbackRequest,
    service: IncidentService = Depends(get_incident_service),
):
    """
    Save engineer feedback and attempt Hindsight retention.

    SQLite feedback is preserved even if Hindsight is unavailable.
    """

    try:
        return service.submit_feedback(
            incident_id=incident_id,
            request=request,
        )

    except IncidentNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found.",
        ) from None

    except RecommendationNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recommendation not found for this incident.",
        ) from None

    except PrivacyScanFailure:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Privacy scanning failed. Feedback was not saved.",
        ) from None

    except FeedbackPersistenceError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Engineer feedback could not be saved.",
        ) from None


# --------------------------------------------------
# GET INCIDENT DETAILS
# --------------------------------------------------

@router.get(
    "/incidents/{incident_id}",
    response_model=IncidentDetailResponse,
)
def get_incident_details(incident_id: str):
    """Retrieve one incident with analysis, recommendations and feedback."""

    try:
        with get_connection() as connection:

            incident = connection.execute(
                """
                SELECT *
                FROM incidents
                WHERE id = ?
                """,
                (incident_id,),
            ).fetchone()

            if incident is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Incident not found.",
                )

            recommendations = connection.execute(
                """
                SELECT *
                FROM recommendations
                WHERE incident_id = ?
                ORDER BY created_at
                """,
                (incident_id,),
            ).fetchall()

            feedback = connection.execute(
                """
                SELECT *
                FROM feedback
                WHERE incident_id = ?
                ORDER BY created_at
                """,
                (incident_id,),
            ).fetchall()

        incident_data = dict(incident)

        possible_causes = json.loads(
            incident_data.get("possible_causes") or "[]"
        )

        investigation_steps = json.loads(
            incident_data.get("investigation_steps") or "[]"
        )

        # Check investigation status rather than relying on
        # category or severity, either of which may legitimately be null.
        analysis = None

        if incident_data["status"] != "submitted":
            analysis = AnalysisResponse(
                category=incident_data.get("category"),
                severity=incident_data.get("severity"),
                possible_causes=possible_causes,
                investigation_steps=investigation_steps,
                root_cause_status=incident_data.get(
                    "root_cause_status",
                    "unconfirmed",
                ),
            )

        incident_response = IncidentRecordResponse(
            id=incident_data["id"],
            company_id=incident_data["company_id"],
            title=incident_data["title"],
            service_name=incident_data["service_name"],
            environment=incident_data["environment"],
            source_type=incident_data["source_type"],
            created_at=incident_data["created_at"],
            status=incident_data["status"],
            category=incident_data.get("category"),
            severity=incident_data.get("severity"),
            possible_causes=possible_causes,
            investigation_steps=investigation_steps,
            root_cause_status=incident_data["root_cause_status"],
            confirmed_root_cause=incident_data.get(
                "confirmed_root_cause"
            ),
            resolution=incident_data.get("resolution"),
            memory_enabled=(
                bool(incident_data["memory_enabled"])
                if incident_data.get("memory_enabled") is not None
                else None
            ),
        )

        recommendation_items = [
            RecommendationResponse(
                id=row["id"],
                title=row["title"],
                action=row["action"],
                rationale=row["rationale"],
                source_memory_ids=json.loads(
                    row["source_memory_ids"] or "[]"
                ),
                status=row["status"],
            )
            for row in recommendations
        ]

        feedback_items = [
            FeedbackRecordResponse(
                id=row["id"],
                incident_id=row["incident_id"],
                recommendation_id=row["recommendation_id"],
                outcome=row["outcome"],
                reason=row["reason"],
                confirmed_root_cause=row["confirmed_root_cause"],
                resolution=row["resolution"],
                modified_recommendation=row["modified_recommendation"],
                created_at=row["created_at"],
                memory_retention_status=row["memory_retention_status"],
            )
            for row in feedback
        ]

        return IncidentDetailResponse(
            incident=incident_response,
            analysis=analysis,
            recommendations=recommendation_items,
            feedback=feedback_items,
        )

    except HTTPException:
        raise

    except (ValueError, TypeError, KeyError):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Stored incident data could not be read.",
        ) from None

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve incident details.",
        ) from None


# --------------------------------------------------
# GET COMPANY INCIDENT HISTORY
# --------------------------------------------------

@router.get(
    "/companies/{company_id}/incidents",
    response_model=IncidentHistoryResponse,
)
def get_company_incidents(
    company_id: str,
    limit: int = 50,
    offset: int = 0,
    q: str = "",
    status_filter: str | None = Query(default=None, alias="status"),
    severity: str | None = None,
    service_filter: str | None = Query(default=None, alias="service"),
    sort: str = "newest",
):
    """Return a filtered company-scoped page and total matching record count."""
    if company_id not in {"technova", "cloudworks"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported company ID.",
        )
    if not 1 <= limit <= 100:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Limit must be between 1 and 100.",
        )
    if offset < 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Offset must be zero or greater.",
        )
    if len(q) > 160:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Search text must be 160 characters or fewer.",
        )
    if status_filter not in {None, "submitted", "investigated", "resolved", "unresolved"}:
        raise HTTPException(status_code=422, detail="Unsupported incident status filter.")
    if severity not in {None, "critical", "high", "medium", "low"}:
        raise HTTPException(status_code=422, detail="Unsupported severity filter.")
    if sort not in {"newest", "oldest", "severity"}:
        raise HTTPException(status_code=422, detail="Unsupported incident sort order.")

    clauses = ["company_id = ?"]
    parameters: list[object] = [company_id]
    if q.strip():
        clauses.append("(title LIKE ? OR service_name LIKE ? OR status LIKE ?)")
        term = f"%{q.strip()}%"
        parameters.extend((term, term, term))
    if status_filter:
        clauses.append("status = ?")
        parameters.append(status_filter)
    if severity:
        clauses.append("severity = ?")
        parameters.append(severity)
    if service_filter:
        clauses.append("service_name = ?")
        parameters.append(service_filter)

    where_sql = " AND ".join(clauses)
    order_sql = {
        "newest": "created_at DESC",
        "oldest": "created_at ASC",
        "severity": (
            "CASE severity WHEN 'critical' THEN 0 WHEN 'high' THEN 1 "
            "WHEN 'medium' THEN 2 WHEN 'low' THEN 3 ELSE 4 END, created_at DESC"
        ),
    }[sort]

    try:
        with get_connection() as connection:
            total = connection.execute(
                f"SELECT COUNT(*) FROM incidents WHERE {where_sql}",
                parameters,
            ).fetchone()[0]
            rows = connection.execute(
                f"""
                SELECT
                    id,
                    company_id,
                    title,
                    service_name,
                    environment,
                    created_at,
                    status,
                    severity
                FROM incidents
                WHERE {where_sql}
                ORDER BY {order_sql}
                LIMIT ? OFFSET ?
                """,
                [*parameters, limit, offset],
            ).fetchall()

        return IncidentHistoryResponse(
            total=total,
            items=[
                IncidentHistoryItem(
                    id=row["id"],
                    company_id=row["company_id"],
                    title=row["title"],
                    service_name=row["service_name"],
                    environment=row["environment"],
                    created_at=row["created_at"],
                    status=row["status"],
                    severity=row["severity"],
                )
                for row in rows
            ],
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve company incident history.",
        ) from None
