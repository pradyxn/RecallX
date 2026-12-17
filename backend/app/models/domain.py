
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


# --------------------------------------------------
# ENUMS: Allowed values in RecallX
# --------------------------------------------------

class SourceType(str, Enum):
    MANUAL = "manual"
    UPLOAD = "upload"


class IncidentStatus(str, Enum):
    SUBMITTED = "submitted"
    INVESTIGATED = "investigated"
    RESOLVED = "resolved"
    UNRESOLVED = "unresolved"


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RootCauseStatus(str, Enum):
    UNCONFIRMED = "unconfirmed"
    CONFIRMED = "confirmed"


class RecommendationStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED_SUCCESS = "confirmed_success"
    REJECTED = "rejected"
    ATTEMPTED_FAILED = "attempted_failed"
    MODIFIED = "modified"
    NOT_INVESTIGATED = "not_investigated"


class FeedbackOutcome(str, Enum):
    CONFIRMED_SUCCESS = "confirmed_success"
    REJECTED = "rejected"
    ATTEMPTED_FAILED = "attempted_failed"
    MODIFIED = "modified"
    NOT_INVESTIGATED = "not_investigated"


class MemoryRetentionStatus(str, Enum):
    PENDING = "pending"
    RETAINED = "retained"
    FAILED = "failed"


# --------------------------------------------------
# COMPANY MODEL
# --------------------------------------------------

@dataclass
class Company:
    id: str
    name: str
    description: str


# --------------------------------------------------
# INCIDENT MODEL
# --------------------------------------------------

@dataclass
class Incident:
    id: str
    company_id: str
    title: str
    service_name: str
    environment: str
    source_type: SourceType
    sanitized_content: str
    created_at: str
    status: IncidentStatus

    category: str | None = None
    severity: Severity | None = None

    possible_causes: list[dict[str, Any]] = field(
        default_factory=list
    )

    investigation_steps: list[str] = field(
        default_factory=list
    )

    root_cause_status: RootCauseStatus = (
        RootCauseStatus.UNCONFIRMED
    )

    confirmed_root_cause: str | None = None
    resolution: str | None = None
    memory_enabled: bool | None = None


# --------------------------------------------------
# RECOMMENDATION MODEL
# --------------------------------------------------

@dataclass
class Recommendation:
    id: str
    incident_id: str
    title: str
    action: str
    rationale: str
    created_at: str

    source_memory_ids: list[str] = field(
        default_factory=list
    )

    status: RecommendationStatus = (
        RecommendationStatus.PENDING
    )


# --------------------------------------------------
# ENGINEER FEEDBACK MODEL
# --------------------------------------------------

@dataclass
class Feedback:
    id: str
    incident_id: str
    recommendation_id: str | None
    outcome: FeedbackOutcome
    created_at: str

    reason: str | None = None
    confirmed_root_cause: str | None = None
    resolution: str | None = None
    modified_recommendation: str | None = None

    memory_retention_status: MemoryRetentionStatus = (
        MemoryRetentionStatus.PENDING
    )
