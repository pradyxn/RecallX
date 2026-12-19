
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


# --------------------------------------------------
# BASE MODEL
# --------------------------------------------------

class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --------------------------------------------------
# ERROR RESPONSES
# --------------------------------------------------

class ErrorDetails(APIModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(APIModel):
    error: ErrorDetails


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

class HealthResponse(APIModel):
    status: Literal["ok"]
    version: str


# --------------------------------------------------
# COMPANY RESPONSES
# --------------------------------------------------

class CompanyResponse(APIModel):
    id: Literal["technova", "cloudworks"]
    name: str
    description: str


class CompaniesResponse(APIModel):
    items: list[CompanyResponse]


# --------------------------------------------------
# INCIDENT SUBMISSION
# --------------------------------------------------

class CreateIncidentRequest(APIModel):
    company_id: Literal["technova", "cloudworks"]
    title: str = Field(min_length=1, max_length=200)
    service_name: str = Field(min_length=1, max_length=150)
    environment: str = Field(min_length=1, max_length=100)

    source_type: Literal["manual", "upload"]
    content: str = Field(min_length=1)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Incident content cannot be empty.")
        return value


class RedactionSummary(APIModel):
    total_redactions: int = Field(ge=0)
    by_type: dict[str, int]


class CreateIncidentResponse(APIModel):
    id: str
    company_id: Literal["technova", "cloudworks"]
    title: str
    service_name: str
    environment: str
    source_type: Literal["manual", "upload"]
    created_at: str
    status: Literal["submitted"]
    sanitized_preview: str = Field(max_length=500)
    redaction: RedactionSummary


# --------------------------------------------------
# INVESTIGATION REQUEST
# --------------------------------------------------

class InvestigateIncidentRequest(APIModel):
    memory_enabled: bool


# --------------------------------------------------
# AI ANALYSIS
# --------------------------------------------------

class PossibleCause(APIModel):
    id: str
    description: str
    log_evidence: list[str] = Field(default_factory=list)


class AnalysisResponse(APIModel):
    category: str | None = None
    severity: Literal[
        "critical", "high", "medium", "low"
    ] | None = None

    possible_causes: list[PossibleCause] = Field(
        default_factory=list
    )

    investigation_steps: list[str] = Field(
        default_factory=list
    )

    root_cause_status: Literal[
        "unconfirmed", "confirmed"
    ] = "unconfirmed"


# --------------------------------------------------
# RECALLED HINDSIGHT MEMORIES
# --------------------------------------------------

class RecalledMemory(APIModel):
    id: str
    source_incident_id: str
    summary: str
    outcome: str
    relevance_reason: str
    tags: list[str] = Field(default_factory=list)
    service_name: str | None = None
    category: str | None = None
    environment: str | None = None
    scores: dict[str, float | None] | None = None
    proof_count: int | None = Field(default=None, ge=0)


# --------------------------------------------------
# RECOMMENDATIONS
# --------------------------------------------------

RecommendationStatusValue = Literal[
    "pending",
    "confirmed_success",
    "rejected",
    "attempted_failed",
    "modified",
    "not_investigated",
]


class RecommendationResponse(APIModel):
    id: str
    title: str
    action: str
    rationale: str

    source_memory_ids: list[str] = Field(
        default_factory=list
    )

    status: RecommendationStatusValue = "pending"


# --------------------------------------------------
# INVESTIGATION RESPONSE
# --------------------------------------------------

class InvestigateIncidentResponse(APIModel):
    incident_id: str
    memory_enabled: bool
    analysis: AnalysisResponse

    recalled_memories: list[RecalledMemory] = Field(
        default_factory=list
    )

    recommendations: list[RecommendationResponse] = Field(
        default_factory=list
    )

    warnings: list[str] = Field(default_factory=list)


# --------------------------------------------------
# ENGINEER FEEDBACK REQUEST
# --------------------------------------------------

FeedbackOutcomeValue = Literal[
    "confirmed_success",
    "rejected",
    "attempted_failed",
    "modified",
    "not_investigated",
]


class SubmitFeedbackRequest(APIModel):
    recommendation_id: str | None = None

    outcome: FeedbackOutcomeValue

    reason: str | None = Field(default=None, min_length=1)

    confirmed_root_cause: str | None = Field(
        default=None, min_length=1
    )

    resolution: str | None = Field(
        default=None, min_length=1
    )

    modified_recommendation: str | None = Field(
        default=None, min_length=1
    )

    @model_validator(mode="after")
    def validate_feedback_requirements(self):
        if self.outcome == "confirmed_success":
            if not self.confirmed_root_cause:
                raise ValueError(
                    "Confirmed success requires a confirmed root cause."
                )

            if not self.resolution:
                raise ValueError(
                    "Confirmed success requires a resolution."
                )

        elif self.outcome in {"rejected", "attempted_failed"}:
            if not self.reason:
                raise ValueError(
                    "Rejected or failed recommendations require a reason."
                )

        elif self.outcome == "modified":
            if not self.modified_recommendation:
                raise ValueError(
                    "Modified feedback requires the modified recommendation."
                )

        return self


# --------------------------------------------------
# ENGINEER FEEDBACK RESPONSE
# --------------------------------------------------

class SubmitFeedbackResponse(APIModel):
    incident_id: str
    recommendation_id: str | None
    outcome: FeedbackOutcomeValue
    memory_retained: bool
    message: str


# --------------------------------------------------
# STORED INCIDENT DETAILS
# --------------------------------------------------

class IncidentRecordResponse(APIModel):
    id: str
    company_id: Literal["technova", "cloudworks"]
    title: str
    service_name: str
    environment: str

    source_type: Literal["manual", "upload"]
    created_at: str

    status: Literal[
        "submitted", "investigated", "resolved", "unresolved"
    ]

    category: str | None = None

    severity: Literal[
        "critical", "high", "medium", "low"
    ] | None = None

    possible_causes: list[dict[str, Any]] = Field(
        default_factory=list
    )

    investigation_steps: list[str] = Field(
        default_factory=list
    )

    root_cause_status: Literal[
        "unconfirmed", "confirmed"
    ]

    confirmed_root_cause: str | None = None
    resolution: str | None = None
    memory_enabled: bool | None = None


class FeedbackRecordResponse(APIModel):
    id: str
    incident_id: str
    recommendation_id: str | None
    outcome: FeedbackOutcomeValue

    reason: str | None = None
    confirmed_root_cause: str | None = None
    resolution: str | None = None
    modified_recommendation: str | None = None

    created_at: str

    memory_retention_status: Literal[
        "pending", "retained", "failed"
    ]


class IncidentDetailResponse(APIModel):
    incident: IncidentRecordResponse
    analysis: AnalysisResponse | None = None

    recommendations: list[RecommendationResponse] = Field(
        default_factory=list
    )

    feedback: list[FeedbackRecordResponse] = Field(
        default_factory=list
    )


# --------------------------------------------------
# INCIDENT HISTORY
# --------------------------------------------------

class IncidentHistoryItem(APIModel):
    id: str
    company_id: Literal["technova", "cloudworks"]
    title: str
    service_name: str
    environment: str
    created_at: str
    severity: Literal["critical", "high", "medium", "low"] | None = None

    status: Literal[
        "submitted", "investigated", "resolved", "unresolved"
    ]


class IncidentHistoryResponse(APIModel):
    items: list[IncidentHistoryItem]
    total: int = 0


# --------------------------------------------------
# MEMORY SEARCH RESPONSE
# --------------------------------------------------

class MemorySearchResponse(APIModel):
    items: list[RecalledMemory] = Field(
        default_factory=list
    )
