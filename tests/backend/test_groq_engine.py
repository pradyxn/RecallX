
import json
import pytest

from types import SimpleNamespace

from backend.app.services.groq_engine import (
    GroqEngine,
    GroqInvalidResponseError,
    GroqConfigurationError,
)


# --------------------------------------------------
# TEST-ONLY GROQ CLIENT
# --------------------------------------------------

class FakeGroqClient:

    def __init__(self, content):
        self.content = content

        self.chat = SimpleNamespace(
            completions=SimpleNamespace(
                create=self.create
            )
        )

    def create(self, **kwargs):

        self.request_arguments = kwargs

        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=self.content
                    )
                )
            ]
        )


# --------------------------------------------------
# VALID ANALYSIS
# --------------------------------------------------

VALID_ANALYSIS = {
    "category": "database",
    "severity": "high",
    "possible_causes": [
        {
            "id": "cause_1",
            "description": "Possible database connection pool exhaustion.",
            "log_evidence": [
                "Database connection timeout observed."
            ],
        }
    ],
    "investigation_steps": [
        "Inspect active database connections.",
        "Check connection pool utilization.",
    ],
    "root_cause_status": "unconfirmed",
}


def create_engine(response_content):

    fake_client = FakeGroqClient(response_content)

    engine = GroqEngine(
        api_key="test-key",
        model="test-model",
        client=fake_client,
    )

    return engine, fake_client


# --------------------------------------------------
# TESTS
# --------------------------------------------------

def test_valid_analysis_is_parsed():

    engine, _ = create_engine(
        json.dumps(VALID_ANALYSIS)
    )

    result = engine.analyze_incident(
        sanitized_content="Database connection timeout.",
        title="Database timeout",
        service_name="Order Service",
        environment="production",
    )

    assert result.category == "database"
    assert result.severity == "high"
    assert result.root_cause_status == "unconfirmed"


def test_ai_cannot_confirm_root_cause():

    analysis = dict(VALID_ANALYSIS)
    analysis["root_cause_status"] = "confirmed"

    engine, _ = create_engine(
        json.dumps(analysis)
    )

    result = engine.analyze_incident(
        sanitized_content="Connection timeout.",
        title="Database timeout",
        service_name="Order Service",
        environment="production",
    )

    assert result.root_cause_status == "unconfirmed"


def test_invalid_json_is_rejected():

    engine, _ = create_engine(
        "This is not valid JSON"
    )

    with pytest.raises(GroqInvalidResponseError):

        engine.analyze_incident(
            sanitized_content="Database timeout.",
            title="Database timeout",
            service_name="Order Service",
            environment="production",
        )


def test_invalid_severity_is_rejected():

    analysis = dict(VALID_ANALYSIS)
    analysis["severity"] = "extreme"

    engine, _ = create_engine(
        json.dumps(analysis)
    )

    with pytest.raises(GroqInvalidResponseError):

        engine.analyze_incident(
            sanitized_content="Database timeout.",
            title="Database timeout",
            service_name="Order Service",
            environment="production",
        )


def test_empty_incident_content_is_rejected():

    engine, _ = create_engine(
        json.dumps(VALID_ANALYSIS)
    )

    with pytest.raises(ValueError):

        engine.analyze_incident(
            sanitized_content="   ",
            title="Database timeout",
            service_name="Order Service",
            environment="production",
        )


def test_incident_context_is_sent_to_groq():

    engine, fake_client = create_engine(
        json.dumps(VALID_ANALYSIS)
    )

    engine.analyze_incident(
        sanitized_content="Database connection timeout.",
        title="Database timeout",
        service_name="Order Service",
        environment="production",
    )

    arguments = fake_client.request_arguments

    assert arguments["model"] == "test-model"
    assert arguments["response_format"]["type"] == "json_object"

    user_message = arguments["messages"][1]["content"]

    assert "Database timeout" in user_message
    assert "Order Service" in user_message


def test_missing_api_key_is_rejected(monkeypatch):

    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    with pytest.raises(GroqConfigurationError):

        GroqEngine()
