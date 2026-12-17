"""Measure retrieval and memory ON/OFF analysis using the actual API.

No feedback is posted, so evaluation cases do not contaminate their own recall
comparison. Root-cause correctness and time-to-useful-diagnosis are left for
manual review; API latency is measured separately.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import time
from datetime import datetime, timezone

import httpx

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "data"

RETRIEVAL_CASES = [
    {"company_id": "technova", "query": "order-service database connection acquisition timeout pool saturation", "expected_title": "First database connection timeout"},
    {"company_id": "technova", "query": "similar order database timeout active connections waiting requests", "expected_title": "Similar order database timeout"},
    {"company_id": "cloudworks", "query": "payment gateway upstream HTTP 502 bad gateway proxy", "expected_title": "Payment API gateway HTTP 502"},
    {"company_id": "technova", "query": "database host unreachable packet loss application subnet network route", "expected_title": "Database timeout caused by network connectivity"},
    {"company_id": "technova", "query": "order persistence connection timeout database pool wait queue", "expected_title": "First database connection timeout"},
]

ANALYSIS_CASES = [
    {"company_id": "technova", "title": "Evaluation: order database timeout", "service_name": "order-service", "content": "ERROR db_acquire_timeout active=40 idle=0 waiting=18 max=40", "expected_root_cause": "Database connection-pool exhaustion"},
    {"company_id": "cloudworks", "title": "Evaluation: payment API 502", "service_name": "payment-api", "content": "ERROR payment-gateway HTTP 502 upstream bad gateway", "expected_root_cause": "Payment gateway upstream failure"},
    {"company_id": "technova", "title": "Evaluation: database network timeout", "service_name": "order-service", "content": "ERROR database connect timeout; network monitor packet loss 38 percent", "expected_root_cause": "Network connectivity interruption"},
    {"company_id": "technova", "title": "Evaluation: checkout connection timeout", "service_name": "checkout-service", "content": "WARN waiting for database connection; acquire timeout after 3000ms", "expected_root_cause": "Database connection-pool exhaustion"},
    {"company_id": "cloudworks", "title": "Evaluation: gateway upstream timeout", "service_name": "payment-api", "content": "WARN proxy upstream timeout; ERROR HTTP 502 route payment authorize", "expected_root_cause": "Payment gateway upstream failure"},
]


def call(client: httpx.Client, method: str, path: str, **kwargs) -> dict:
    response = client.request(method, path, **kwargs)
    try:
        data = response.json()
    except ValueError as exc:
        raise RuntimeError(f"Non-JSON response from {path} (HTTP {response.status_code}).") from exc
    if response.is_error:
        err = data.get("error", {}) if isinstance(data, dict) else {}
        raise RuntimeError(f"{err.get('code', response.status_code)}: {err.get('message', 'API request failed')}")
    return data


def find_expected_id(client: httpx.Client, company_id: str, expected_title: str) -> str | None:
    history = call(client, "GET", f"/api/v1/companies/{company_id}/incidents", params={"limit": 100}).get("items", [])
    for item in history:
        if item.get("title") == expected_title:
            return item.get("id")
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(OUTPUT_DIR / "memory_evaluation.json"))
    parser.add_argument("--non-interactive", action="store_true", help="Skip manual timing and root-cause review prompts.")
    args = parser.parse_args()

    if os.getenv("RECALLX_API_MODE", "mock").lower() != "real":
        parser.error("Set RECALLX_API_MODE=real. Evaluation must use actual FastAPI and Hindsight results.")
    base_url = os.getenv("FRONTEND_BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "real_api",
        "retrieval_cases": [],
        "analysis_cases": [],
        "recall_at_1": None,
        "recall_at_1_denominator": 0,
        "root_cause_accuracy": {"correct": None, "reviewed": 0, "note": "Requires manual correctness review; not inferred from wording."},
        "time_to_useful_diagnosis": {"measurements": [], "note": "Manual reviewer timing; skipped in non-interactive mode."},
        "measured_api_latency_ms": [],
    }
    with httpx.Client(base_url=base_url, timeout=60.0) as client:
        health = call(client, "GET", "/healthz")
        if health.get("status") != "ok":
            raise RuntimeError("Backend health check failed.")

        retrieval_hits = 0
        retrieval_measured = 0
        for case in RETRIEVAL_CASES:
            started = time.perf_counter()
            expected_id = find_expected_id(client, case["company_id"], case["expected_title"])
            result = call(client, "GET", "/api/v1/memories/search", params={"company_id": case["company_id"], "q": case["query"], "limit": 5})
            elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            items = result.get("items", [])
            first_id = items[0].get("source_incident_id") if items else None
            hit = (first_id == expected_id) if expected_id else None
            if expected_id:
                retrieval_measured += 1
                retrieval_hits += int(hit)
            report["retrieval_cases"].append({
                **case,
                "expected_source_incident_id": expected_id,
                "top_source_incident_id": first_id,
                "retrieved_count": len(items),
                "recall_at_1_hit": hit if expected_id else None,
                "manual_review_required": expected_id is None,
                "elapsed_ms": elapsed_ms,
            })
        report["recall_at_1_denominator"] = retrieval_measured
        report["recall_at_1"] = round(retrieval_hits / retrieval_measured, 4) if retrieval_measured else None

        root_correct = 0
        root_reviewed = 0
        for index, case in enumerate(ANALYSIS_CASES, start=1):
            created = call(client, "POST", "/api/v1/incidents", json={
                "company_id": case["company_id"],
                "title": case["title"],
                "service_name": case["service_name"],
                "environment": "evaluation-simulated",
                "source_type": "manual",
                "content": case["content"],
            })
            incident_id = created["incident"]["id"]
            run_results = {}
            for enabled in (False, True):
                started = time.perf_counter()
                investigation = call(client, "POST", f"/api/v1/incidents/{incident_id}/investigate", json={"memory_enabled": enabled})
                api_elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
                predicted = [item.get("description", "") for item in investigation.get("analysis", {}).get("possible_causes", [])]
                manual_useful_ms = None
                useful = None
                if not args.non_interactive:
                    before = time.perf_counter()
                    print(f"\nCase {index}/5 · memory={'ON' if enabled else 'OFF'}")
                    print("Expected cause (for reviewer):", case["expected_root_cause"])
                    print("Predicted causes:", json.dumps(predicted, ensure_ascii=False, indent=2))
                    answer = input("Press Enter when a useful diagnosis is identified; type 'skip' to omit timing: ").strip().lower()
                    if answer != "skip":
                        manual_useful_ms = round((time.perf_counter() - before + api_elapsed_ms / 1000) * 1000, 2)
                        useful = True
                    correctness = input("Was the predicted cause sufficiently correct? [y/n/skip]: ").strip().lower()
                    if correctness in {"y", "n"}:
                        root_reviewed += 1
                        root_correct += int(correctness == "y")
                run_results["memory_on" if enabled else "memory_off"] = {
                    "predicted_causes": predicted,
                    "recalled_memory_count": len(investigation.get("recalled_memories", [])),
                    "api_elapsed_ms": api_elapsed_ms,
                    "manual_useful_diagnosis_elapsed_ms": manual_useful_ms,
                    "manual_useful_diagnosis_marked": useful,
                }
                report["measured_api_latency_ms"].append({"case": index, "memory_enabled": enabled, "elapsed_ms": api_elapsed_ms})
            report["analysis_cases"].append({**case, "incident_id": incident_id, **run_results})

    report["root_cause_accuracy"] = {
        "correct": root_correct if root_reviewed else None,
        "reviewed": root_reviewed,
        "accuracy": round(root_correct / root_reviewed, 4) if root_reviewed else None,
        "note": "Manual reviewer judgments only; skipped cases are excluded.",
    }
    report["time_to_useful_diagnosis"]["measurements"] = [
        {"case": case["title"], "memory_off_ms": case["memory_off"]["manual_useful_diagnosis_elapsed_ms"], "memory_on_ms": case["memory_on"]["manual_useful_diagnosis_elapsed_ms"]}
        for case in report["analysis_cases"]
    ]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "output": str(output),
        "recall_at_1": report["recall_at_1"],
        "root_cause_accuracy": report["root_cause_accuracy"],
        "retrieval_cases": len(report["retrieval_cases"]),
        "analysis_cases": len(report["analysis_cases"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
