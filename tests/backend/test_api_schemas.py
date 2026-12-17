
import pytest
from pydantic import ValidationError

from backend.app.schemas.api import (
    CreateIncidentRequest,
    InvestigateIncidentRequest,
    SubmitFeedbackRequest,
)


def test_valid_incident_request():
    request = CreateIncidentRequest(
        company_id="technova",
        title="Database timeout",
        service_name="Order Service",
        environment="production",
        source_type="manual",
        content="Database connections are timing out.",
    )

    assert request.company_id == "technova"
    assert request.source_type == "manual"


def test_invalid_company_is_rejected():
    with pytest.raises(ValidationError):
        CreateIncidentRequest(
            company_id="unknown-company",
            title="Test incident",
            service_name="Test Service",
            environment="production",
            source_type="manual",
            content="Test incident content.",
        )


def test_empty_incident_content_is_rejected():
    with pytest.raises(ValidationError):
        CreateIncidentRequest(
            company_id="technova",
            title="Test incident",
            service_name="Test Service",
            environment="production",
            source_type="manual",
            content="   ",
        )


def test_extra_incident_fields_are_rejected():
    with pytest.raises(ValidationError):
        CreateIncidentRequest(
            company_id="technova",
            title="Test incident",
            service_name="Test Service",
            environment="production",
            source_type="manual",
            content="Test content",
            bank_id="unauthorized-bank",
        )


def test_memory_setting_must_be_boolean():
    request = InvestigateIncidentRequest(
        memory_enabled=True
    )

    assert request.memory_enabled is True


def test_confirmed_success_requires_root_cause_and_resolution():
    with pytest.raises(ValidationError):
        SubmitFeedbackRequest(
            outcome="confirmed_success",
            confirmed_root_cause="Database pool exhaustion",
        )


def test_valid_confirmed_success():
    request = SubmitFeedbackRequest(
        outcome="confirmed_success",
        confirmed_root_cause="Database pool exhaustion",
        resolution="Increased database pool capacity.",
    )

    assert request.outcome == "confirmed_success"


def test_rejected_recommendation_requires_reason():
    with pytest.raises(ValidationError):
        SubmitFeedbackRequest(
            outcome="rejected"
        )


def test_attempted_failed_requires_reason():
    with pytest.raises(ValidationError):
        SubmitFeedbackRequest(
            outcome="attempted_failed"
        )


def test_valid_attempted_failed_feedback():
    request = SubmitFeedbackRequest(
        outcome="attempted_failed",
        reason="The proposed pool configuration did not fix the issue.",
    )

    assert request.outcome == "attempted_failed"


def test_modified_feedback_requires_modified_recommendation():
    with pytest.raises(ValidationError):
        SubmitFeedbackRequest(
            outcome="modified"
        )


def test_valid_modified_feedback():
    request = SubmitFeedbackRequest(
        outcome="modified",
        modified_recommendation="Check network connectivity first.",
    )

    assert request.outcome == "modified"


def test_not_investigated_is_not_marked_as_failure():
    request = SubmitFeedbackRequest(
        outcome="not_investigated"
    )

    assert request.outcome == "not_investigated"
    assert request.reason is None
