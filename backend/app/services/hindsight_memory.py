
"""
RecallX Hindsight memory integration.

Only sanitized incident context and engineer feedback
are eligible for persistent memory.
"""

from dataclasses import dataclass
import math
from typing import Any

from hindsight_client import Hindsight

from backend.app.core.config import get_settings
from backend.app.models.domain import (
    Incident,
    Feedback,
    Recommendation,
    FeedbackOutcome,
)
from backend.app.services.company_memory import (
    get_company_memory_config,
    get_hindsight_bank_id,
    normalize_company_id,
)


class HindsightConfigurationError(RuntimeError):
    """Raised when Hindsight configuration is incomplete."""


class HindsightOperationError(RuntimeError):
    """Raised when a Hindsight operation fails."""


def _optional_metadata_string(
    metadata: dict[str, Any],
    key: str,
) -> str | None:
    """Return a non-empty metadata string, ignoring malformed values."""

    value = metadata.get(key)

    if not isinstance(value, str):
        return None

    value = value.strip()
    return value or None


def _optional_finite_score(value: Any) -> float | None:
    """Return a finite numeric score, ignoring malformed values."""

    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None

    try:
        score = float(value)
    except (OverflowError, ValueError):
        return None

    return score if math.isfinite(score) else None


@dataclass(frozen=True)
class RecalledMemory:
    id: str
    summary: str
    memory_type: str
    source_incident_id: str | None = None
    outcome: str = "unknown"
    tags: tuple[str, ...] = ()
    service_name: str | None = None
    category: str | None = None
    environment: str | None = None
    scores: dict[str, float | None] | None = None
    proof_count: int | None = None


class HindsightMemory:
    """Company-isolated Hindsight memory operations."""

    def __init__(
        self,
        client: Any | None = None,
    ) -> None:
        self.settings = get_settings()
        self._client = client

    def _get_client(self) -> Any:
        """Create one reusable Hindsight client."""

        if self._client is not None:
            return self._client

        if not self.settings.hindsight_base_url:
            raise HindsightConfigurationError(
                "Hindsight base URL is not configured."
            )

        if not self.settings.hindsight_api_key:
            raise HindsightConfigurationError(
                "Hindsight API key is not configured."
            )

        try:
            self._client = Hindsight(
                base_url=self.settings.hindsight_base_url,
                api_key=self.settings.hindsight_api_key,
                timeout=30.0,
            )
        except Exception as exc:
            raise HindsightOperationError(
                "Could not initialize Hindsight."
            ) from exc

        return self._client

    def _get_bank_id(self, company_id: str) -> str:
        """Resolve a bank using approved server-side configuration."""

        company_id = normalize_company_id(company_id)
        config = get_company_memory_config(company_id)

        bank_id = get_hindsight_bank_id(company_id)

        if not bank_id:
            raise HindsightConfigurationError(
                f"Hindsight bank is not configured for "
                f"{config.company_id}."
            )

        return bank_id

    def retain_feedback(
        self,
        incident: Incident,
        feedback: Feedback,
        recommendation: Recommendation | None = None,
    ) -> bool:
        """
        Retain sanitized incident context and engineer feedback.

        NOT_INVESTIGATED is never retained as a failure.
        """

        if feedback.incident_id != incident.id:
            raise ValueError(
                "Feedback does not belong to this incident."
            )

        outcome = feedback.outcome

        if outcome == FeedbackOutcome.NOT_INVESTIGATED:
            return False

        if (
            outcome == FeedbackOutcome.CONFIRMED_SUCCESS
            and (
                not feedback.confirmed_root_cause
                or not feedback.resolution
            )
        ):
            raise ValueError(
                "Successful feedback requires a confirmed "
                "root cause and resolution."
            )

        if (
            outcome in {
                FeedbackOutcome.REJECTED,
                FeedbackOutcome.ATTEMPTED_FAILED,
            }
            and not feedback.reason
        ):
            raise ValueError(
                "Rejected and failed feedback require a reason."
            )

        if (
            outcome == FeedbackOutcome.MODIFIED
            and not feedback.modified_recommendation
        ):
            raise ValueError(
                "Modified feedback requires the modified action."
            )

        if recommendation and (
            recommendation.incident_id != incident.id
        ):
            raise ValueError(
                "Recommendation does not belong to this incident."
            )

        company_id = normalize_company_id(incident.company_id)
        bank_id = self._get_bank_id(company_id)

        original_action = (
            recommendation.action
            if recommendation
            else "No linked recommendation"
        )

        content_parts = [
            f"Incident: {incident.title}",
            f"Service: {incident.service_name}",
            f"Environment: {incident.environment}",
            f"Company: {company_id}",
            f"Outcome: {outcome.value}",
            f"Original recommendation: {original_action}",
        ]

        # This field must already have passed through PrivacyGuard.
        if incident.sanitized_content:
            content_parts.append(
                "Sanitized incident details: "
                f"{incident.sanitized_content}"
            )

        if incident.category:
            content_parts.append(
                f"Category: {incident.category}"
            )

        if feedback.confirmed_root_cause:
            content_parts.append(
                "Engineer-confirmed root cause: "
                f"{feedback.confirmed_root_cause}"
            )

        if feedback.resolution:
            content_parts.append(
                f"Verified resolution: {feedback.resolution}"
            )

        if feedback.reason:
            content_parts.append(
                f"Engineer feedback context: {feedback.reason}"
            )

        if feedback.modified_recommendation:
            content_parts.append(
                "Modified recommendation: "
                f"{feedback.modified_recommendation}"
            )

        if outcome == FeedbackOutcome.ATTEMPTED_FAILED:
            content_parts.append(
                "Learning: This attempted action did not resolve "
                "this incident. Preserve the incident context; "
                "do not generalize this failure to every service."
            )

        if outcome == FeedbackOutcome.REJECTED:
            content_parts.append(
                "Learning: The engineer rejected this recommendation. "
                "This does not by itself prove the recommendation "
                "was technically incorrect."
            )

        content = "\n".join(content_parts)

        metadata = {
            "company_id": company_id,
            "source_incident_id": incident.id,
            "service_name": incident.service_name,
            "category": incident.category or "",
            "environment": incident.environment,
            "original_recommendation": original_action,
            "outcome": outcome.value,
            "confirmed_root_cause": (
                feedback.confirmed_root_cause or ""
            ),
            "resolution": feedback.resolution or "",
            "failure_context": (
                feedback.reason
                if outcome == FeedbackOutcome.ATTEMPTED_FAILED
                else ""
            ),
        }

        try:
            response = self._get_client().retain(
                bank_id=bank_id,
                content=content,
                context=(
                    "RecallX engineer-confirmed incident feedback. "
                    "Use this as contextual operational learning."
                ),
                metadata=metadata,
                tags=[
                    f"service:{incident.service_name.strip().lower()}",
                    *(
                        [f"category:{incident.category.strip().lower()}"]
                        if incident.category and incident.category.strip()
                        else []
                    ),
                    f"environment:{incident.environment.strip().lower()}",
                    f"outcome:{outcome.value}",
                ],
                document_id=f"recallx-{feedback.id}",
                retain_async=False,
            )

            if not response.success:
                raise HindsightOperationError(
                    "Hindsight did not confirm memory retention."
                )

            return True

        except HindsightOperationError:
            raise

        except Exception as exc:
            raise HindsightOperationError(
                "Hindsight could not retain incident feedback."
            ) from exc

    def recall(
        self,
        company_id: str,
        query: str,
        limit: int = 5,
    ) -> list[RecalledMemory]:
        """Recall relevant memories from the approved company bank."""

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Recall query cannot be empty.")

        if not isinstance(limit, int) or isinstance(limit, bool):
            raise ValueError("Recall limit must be an integer.")

        if not 1 <= limit <= 20:
            raise ValueError(
                "Recall limit must be between 1 and 20."
            )

        # Normalize once and use the same company identity
        # for bank selection and returned-memory validation.
        requested_company_id = normalize_company_id(company_id)
        bank_id = self._get_bank_id(requested_company_id)

        try:
            response = self._get_client().recall(
                bank_id=bank_id,
                query=query.strip(),
                budget="mid",
                rerank={"prune": True, "dedup": True},
            )

            results: list[RecalledMemory] = []

            raw_results = getattr(response, "results", None) or []

            for memory in raw_results:

                metadata = getattr(
                    memory,
                    "metadata",
                    None,
                ) or {}

                # Normalize optional SDK metadata defensively.
                if isinstance(metadata, dict):
                    metadata_dict = metadata
                elif hasattr(metadata, "model_dump"):
                    metadata_dict = metadata.model_dump()
                elif hasattr(metadata, "__dict__"):
                    metadata_dict = vars(metadata)
                else:
                    metadata_dict = {}

                if not isinstance(metadata_dict, dict):
                    metadata_dict = {}

                # Tenant attribution:
                # - Explicit company metadata must be valid and match.
                # - Explicit foreign-company memories are rejected.
                # - Legacy memories without this field remain eligible
                #   because retrieval was already scoped to the
                #   approved company-specific bank.
                if "company_id" in metadata_dict:
                    raw_memory_company = metadata_dict.get("company_id")

                    if (
                        not isinstance(raw_memory_company, str)
                        or not raw_memory_company.strip()
                    ):
                        continue

                    try:
                        memory_company_id = normalize_company_id(
                            raw_memory_company
                        )
                    except ValueError:
                        continue

                    if memory_company_id != requested_company_id:
                        continue

                raw_tags = getattr(memory, "tags", None)

                if isinstance(raw_tags, (list, tuple)):
                    tags = tuple(
                        tag.strip()
                        for tag in raw_tags
                        if isinstance(tag, str) and tag.strip()
                    )
                else:
                    tags = ()

                raw_scores = getattr(memory, "scores", None)

                if isinstance(raw_scores, dict):
                    scores_dict = raw_scores
                elif hasattr(raw_scores, "model_dump"):
                    scores_dict = raw_scores.model_dump()
                elif hasattr(raw_scores, "__dict__"):
                    scores_dict = vars(raw_scores)
                else:
                    scores_dict = {}

                if not isinstance(scores_dict, dict):
                    scores_dict = {}

                score_names = (
                    "final",
                    "semantic",
                    "keyword",
                    "reranker",
                )

                scores = {
                    name: _optional_finite_score(scores_dict.get(name))
                    for name in score_names
                }

                raw_proof_count = getattr(
                    memory,
                    "proof_count",
                    None,
                )

                proof_count = (
                    raw_proof_count
                    if isinstance(raw_proof_count, int)
                    and not isinstance(raw_proof_count, bool)
                    and raw_proof_count >= 0
                    else None
                )

                results.append(
                    RecalledMemory(
                        id=str(getattr(memory, "id", "") or ""),
                        summary=str(getattr(memory, "text", "") or ""),
                        memory_type=str(
                            getattr(memory, "type", "unknown")
                            or "unknown"
                        ),
                        source_incident_id=_optional_metadata_string(
                            metadata_dict,
                            "source_incident_id",
                        ),
                        outcome=str(
                            metadata_dict.get("outcome", "unknown")
                            or "unknown"
                        ),
                        tags=tags,
                        service_name=_optional_metadata_string(
                            metadata_dict,
                            "service_name",
                        ),
                        category=_optional_metadata_string(
                            metadata_dict,
                            "category",
                        ),
                        environment=_optional_metadata_string(
                            metadata_dict,
                            "environment",
                        ),
                        scores=(
                            scores
                            if any(
                                value is not None
                                for value in scores.values()
                            )
                            else None
                        ),
                        proof_count=proof_count,
                    )
                )

                # Apply the limit after tenant filtering.
                if len(results) >= limit:
                    break

            return results

        except HindsightOperationError:
            raise

        except Exception as exc:
            raise HindsightOperationError(
                "Hindsight could not recall memories."
            ) from exc
