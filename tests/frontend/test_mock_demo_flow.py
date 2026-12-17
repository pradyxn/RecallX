import json
from pathlib import Path

from frontend.services.mock_api import MockAPI

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "demo_incidents"


def test_four_incident_demo_flow_and_company_isolation():
    api = MockAPI()
    manifest = json.loads((DATA_DIR / "manifest.json").read_text(encoding="utf-8"))
    incidents = []

    for index, item in enumerate(manifest["incidents"], start=1):
        content = (DATA_DIR / item["file"]).read_text(encoding="utf-8")
        created = api.create_incident({
            "company_id": item["company_id"],
            "title": item["title"],
            "service_name": item["service_name"],
            "environment": manifest["environment"],
            "source_type": "upload",
            "content": content,
        })["incident"]
        incidents.append(created)
        investigation = api.investigate(created["id"], {"memory_enabled": True})

        if index == 1:
            assert investigation["recalled_memories"] == []
            first_rec = investigation["recommendations"][0]
            api.submit_feedback(created["id"], {
                "recommendation_id": first_rec["id"],
                "outcome": "confirmed_success",
                "reason": "Synthetic engineer validated pool saturation.",
                "confirmed_root_cause": item["expected_root_cause"],
                "resolution": item["expected_resolution"],
                "modified_recommendation": None,
            })
        elif index == 2:
            assert investigation["recalled_memories"]
            second_rec = investigation["recommendations"][0]
            api.submit_feedback(created["id"], {
                "recommendation_id": second_rec["id"],
                "outcome": "confirmed_success",
                "reason": "Similar issue verified by connection metrics.",
                "confirmed_root_cause": item["expected_root_cause"],
                "resolution": item["expected_resolution"],
                "modified_recommendation": None,
            })
        elif index == 3:
            # CloudWorks has no prior memory at its first investigation; no
            # TechNova incident is permitted to cross the company boundary.
            assert investigation["recalled_memories"] == []
            payment_rec = investigation["recommendations"][0]
            api.submit_feedback(created["id"], {
                "recommendation_id": payment_rec["id"],
                "outcome": "confirmed_success",
                "reason": "Synthetic engineer verified upstream gateway health.",
                "confirmed_root_cause": item["expected_root_cause"],
                "resolution": item["expected_resolution"],
                "modified_recommendation": None,
            })
        elif index == 4:
            assert investigation["recalled_memories"]
            pool_rec = investigation["recommendations"][0]
            api.submit_feedback(created["id"], {
                "recommendation_id": pool_rec["id"],
                "outcome": "attempted_failed",
                "reason": "Pool metrics were healthy; network telemetry showed packet loss.",
                "confirmed_root_cause": item["expected_root_cause"],
                "resolution": item["expected_resolution"],
                "modified_recommendation": None,
            })
            detail = api.get_incident(created["id"])
            assert detail["incident"]["root_cause_status"] == "confirmed"
            assert detail["incident"]["confirmed_root_cause"] == item["expected_root_cause"]
            assert detail["recommendations"][0]["status"] == "attempted_failed"

    technova = api.search_memories("technova", "database timeout", 10)["items"]
    cloudworks = api.search_memories("cloudworks", "database timeout", 10)["items"]
    assert technova
    assert cloudworks == []


def test_memory_off_stays_empty_after_a_company_has_learned():
    api = MockAPI()
    first = api.create_incident({
        "company_id": "technova", "title": "First DB timeout", "service_name": "order-service",
        "environment": "production-simulated", "source_type": "manual", "content": "database timeout pool wait",
    })["incident"]
    first_inv = api.investigate(first["id"], {"memory_enabled": True})
    rec = first_inv["recommendations"][0]
    api.submit_feedback(first["id"], {
        "recommendation_id": rec["id"], "outcome": "confirmed_success",
        "reason": "Verified", "confirmed_root_cause": "Pool exhaustion", "resolution": "Fixed pool",
    })
    second = api.create_incident({
        "company_id": "technova", "title": "Second DB timeout", "service_name": "order-service",
        "environment": "production-simulated", "source_type": "manual", "content": "database timeout pool wait",
    })["incident"]
    off = api.investigate(second["id"], {"memory_enabled": False})
    assert off["recalled_memories"] == []
    assert off["memory_enabled"] is False
