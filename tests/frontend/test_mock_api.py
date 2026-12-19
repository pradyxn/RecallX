import pytest

from frontend.components.presentation import memory_display_allowed
from frontend.services.mock_api import MockAPI


def create(api, company="technova", title="Database connection timeout", content="database connection timeout"):
    return api.create_incident({
        "company_id": company,
        "title": title,
        "service_name": "order-service",
        "environment": "production-simulated",
        "source_type": "manual",
        "content": content,
    })["incident"]


def test_mock_companies_match_contract():
    assert [item["id"] for item in MockAPI().get_companies()["items"]] == ["technova", "cloudworks"]


def test_mock_submission_returns_sanitized_preview_only():
    api = MockAPI()
    incident = create(api, content="contact=user@example.test password=synthetic-secret")
    assert "user@example.test" not in incident["sanitized_preview"]
    assert "synthetic-secret" not in incident["sanitized_preview"]
    assert incident["redaction"]["total_redactions"] == 2


def test_mock_investigation_memory_off_returns_empty_memories():
    api = MockAPI()
    incident = create(api)
    result = api.investigate(incident["id"], {"memory_enabled": False})
    assert result["memory_enabled"] is False
    assert result["recalled_memories"] == []


def test_mock_feedback_records_success_and_recall_is_company_scoped():
    api = MockAPI()
    first = create(api, "technova", "First database timeout")
    analysis = api.investigate(first["id"], {"memory_enabled": True})
    recommendation = analysis["recommendations"][0]
    api.submit_feedback(first["id"], {
        "recommendation_id": recommendation["id"],
        "outcome": "confirmed_success",
        "reason": "Verified through connection metrics",
        "confirmed_root_cause": "Database connection pool exhaustion",
        "resolution": "Corrected pool configuration",
        "modified_recommendation": None,
    })
    second = create(api, "technova", "Similar database timeout")
    recalled = api.investigate(second["id"], {"memory_enabled": True})["recalled_memories"]
    assert recalled
    cloud = create(api, "cloudworks", "Payment API 502", "payment gateway returned HTTP 502")
    cloud_recalled = api.investigate(cloud["id"], {"memory_enabled": True})["recalled_memories"]
    assert cloud_recalled == []


def test_not_investigated_is_not_marked_as_failure():
    api = MockAPI()
    incident = create(api)
    result = api.investigate(incident["id"], {"memory_enabled": False})
    recommendation = result["recommendations"][0]
    saved = api.submit_feedback(incident["id"], {"recommendation_id": recommendation["id"], "outcome": "not_investigated"})
    assert saved["outcome"] == "not_investigated"
    assert api.recommendations[recommendation["id"]]["status"] == "not_investigated"


def test_memory_off_display_suppresses_returned_items():
    assert memory_display_allowed(False, [{"id": "should-not-show"}]) == []
    assert memory_display_allowed(True, [{"id": "ok"}]) == [{"id": "ok"}]


def test_rejected_suggestion_is_not_recorded_as_attempted_failure():
    api = MockAPI()
    incident = create(api)
    investigation = api.investigate(incident["id"], {"memory_enabled": False})
    recommendation = investigation["recommendations"][0]
    saved = api.submit_feedback(incident["id"], {
        "recommendation_id": recommendation["id"],
        "outcome": "rejected",
        "reason": "Evidence did not support this hypothesis.",
    })
    assert saved["outcome"] == "rejected"
    assert api.recommendations[recommendation["id"]]["status"] == "rejected"
    assert api.feedback[-1]["outcome"] == "rejected"


def test_modified_recommendation_and_attempted_failure_are_distinct():
    api = MockAPI()
    incident = create(api)
    investigation = api.investigate(incident["id"], {"memory_enabled": False})
    first, second = investigation["recommendations"]
    api.submit_feedback(incident["id"], {
        "recommendation_id": first["id"],
        "outcome": "modified",
        "modified_recommendation": "Inspect pool wait duration and database-side limits.",
    })
    api.submit_feedback(incident["id"], {
        "recommendation_id": second["id"],
        "outcome": "attempted_failed",
        "reason": "Connectivity probe confirmed a network route issue.",
        "confirmed_root_cause": "Network connectivity interruption",
        "resolution": "Restored the route.",
    })
    assert api.recommendations[first["id"]]["status"] == "modified"
    assert api.recommendations[second["id"]]["status"] == "attempted_failed"
    assert api.incidents[incident["id"]]["root_cause_status"] == "confirmed"
    assert api.incidents[incident["id"]]["confirmed_root_cause"] == "Network connectivity interruption"


def test_mock_health_matches_frozen_contract():
    assert MockAPI().health() == {"status": "ok", "version": "1.0.0"}


def test_mock_missing_incident_uses_contract_error():
    from frontend.services.api_client import APIError

    api = MockAPI()
    with pytest.raises(APIError) as caught:
        api.get_incident("missing")
    assert caught.value.status_code == 404
    assert caught.value.code == "NOT_FOUND"


def test_mock_feedback_validation_uses_contract_error():
    from frontend.services.api_client import APIError

    api = MockAPI()
    incident = create(api)
    with pytest.raises(APIError) as caught:
        api.submit_feedback(incident["id"], {
            "recommendation_id": None,
            "outcome": "confirmed_success",
        })
    assert caught.value.status_code == 422
    assert caught.value.code == "VALIDATION_ERROR"



def test_mock_incident_history_filters_and_paginates_with_total():
    api = MockAPI()
    create(api, "technova", "Order timeout")
    payment = create(api, "technova", "Payment timeout")
    api.investigate(payment["id"], {"memory_enabled": False})
    create(api, "cloudworks", "Cloud timeout")

    page = api.list_incidents(
        "technova",
        limit=1,
        offset=1,
        q="timeout",
        sort="oldest",
    )
    assert page["total"] == 2
    assert len(page["items"]) == 1
    assert page["items"][0]["company_id"] == "technova"
    assert page["items"][0]["title"] == "Payment timeout"

    severity = api.list_incidents("technova", severity="high")
    assert severity["total"] == 1
    assert severity["items"][0]["title"] == "Payment timeout"
