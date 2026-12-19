
"""Seed the four canonical incidents through the public FastAPI contract.

Run with RECALLX_API_MODE=real after Maitreyi's backend and Hindsight setup are
available. This script never writes directly to SQLite or Hindsight.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

import httpx

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "demo_incidents"


def request_json(client: httpx.Client, method: str, path: str, **kwargs) -> dict:
    response = client.request(method, path, **kwargs)
    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError(
            f"Backend returned non-JSON response for {path} (HTTP {response.status_code})."
        ) from exc

    if response.is_error:
        error = payload.get("error", {}) if isinstance(payload, dict) else {}
        raise RuntimeError(
            f"{error.get('code', response.status_code)}: "
            f"{error.get('message', 'Request failed')}"
        )
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Seed the canonical synthetic RecallX scenarios."
    )
    parser.add_argument(
        "--intake-only",
        action="store_true",
        help="Create four incident records without running AI or retaining memory.",
    )
    args = parser.parse_args()

    mode = os.getenv("RECALLX_API_MODE", "mock").lower()

    if os.getenv("RECALLX_ENABLE_DEMO_SEED", "false").strip().lower() != "true":
        print(
            "Refusing to seed: set RECALLX_ENABLE_DEMO_SEED=true explicitly.",
            file=sys.stderr,
        )
        return 2

    if mode != "real":
        print(
            "Refusing to seed: set RECALLX_API_MODE=real. "
            "The mock API is in-memory and does not persist across processes.",
            file=sys.stderr,
        )
        return 2

    base_url = os.getenv(
        "FRONTEND_BACKEND_URL", "http://127.0.0.1:8000"
    ).rstrip("/")

    manifest = json.loads(
        (DATA_DIR / "manifest.json").read_text(encoding="utf-8")
    )

    if manifest.get("synthetic") is not True:
        raise RuntimeError("Demo manifest must be explicitly marked synthetic.")

    with httpx.Client(base_url=base_url, timeout=45.0) as client:
        health = request_json(client, "GET", "/healthz")
        if health.get("status") != "ok":
            raise RuntimeError("FastAPI health check did not return status=ok.")

        # Seeding is allowed only when both company scopes are empty.
        for company_id in ("technova", "cloudworks"):
            existing = request_json(
                client,
                "GET",
                f"/api/v1/companies/{company_id}/incidents",
                params={"limit": 1},
            )
            if existing.get("items"):
                raise RuntimeError(
                    f"Refusing to seed: {company_id} already contains incident records."
                )

        for index, item in enumerate(manifest["incidents"], start=1):
            log_text = (DATA_DIR / item["file"]).read_text(encoding="utf-8")

            created = request_json(
                client,
                "POST",
                "/api/v1/incidents",
                json={
                    "company_id": item["company_id"],
                    "title": item["title"],
                    "service_name": item["service_name"],
                    "environment": manifest["environment"],
                    "source_type": "upload",
                    "content": log_text,
                },
            )

            incident = created["incident"]
            incident_id = incident["id"]
            print(f"[{index}/4] submitted {item['title']} ({incident_id})")

            if args.intake_only:
                continue

            investigation = request_json(
                client,
                "POST",
                f"/api/v1/incidents/{incident_id}/investigate",
                json={"memory_enabled": True},
            )

            recommendations = investigation.get("recommendations", [])
            if not recommendations:
                print(
                    "  No recommendations returned; incident remains "
                    "submitted/investigated without seeded feedback."
                )
                continue

            # Canonical outcomes: TechNova pool successes, the first
            # CloudWorks gateway success after its no-memory investigation,
            # and a contextual unsuccessful pool recommendation for the
            # TechNova network incident.
            chosen = recommendations[0]

            if index == 3:
                # The first CloudWorks investigation still runs before this
                # feedback is retained, so it cannot recall its own outcome.
                feedback = {
                    "recommendation_id": chosen["id"],
                    "outcome": "confirmed_success",
                    "reason": (
                        "Synthetic demonstration engineer verified the "
                        "gateway upstream failure."
                    ),
                    "confirmed_root_cause": item["expected_root_cause"],
                    "resolution": item["expected_resolution"],
                    "modified_recommendation": None,
                }
            elif index in {1, 2}:
                feedback = {
                    "recommendation_id": chosen["id"],
                    "outcome": "confirmed_success",
                    "reason": (
                        "Synthetic demonstration engineer verified the "
                        "evidence and resolution."
                    ),
                    "confirmed_root_cause": item["expected_root_cause"],
                    "resolution": item["expected_resolution"],
                    "modified_recommendation": None,
                }
            else:
                # The pool-oriented recommendation was investigated, but
                # network diagnostics identified the actual cause.
                feedback = {
                    "recommendation_id": chosen["id"],
                    "outcome": "attempted_failed",
                    "reason": (
                        "Pool metrics were within expected limits; synthetic "
                        "network telemetry showed packet loss on the "
                        "application-to-database route."
                    ),
                    "confirmed_root_cause": item["expected_root_cause"],
                    "resolution": item["expected_resolution"],
                    "modified_recommendation": None,
                }

            saved = request_json(
                client,
                "POST",
                f"/api/v1/incidents/{incident_id}/feedback",
                json=feedback,
            )
            print(
                f"  feedback={saved.get('outcome')} "
                f"memory_retained={saved.get('memory_retained')}"
            )

    if args.intake_only:
        print(
            "Four synthetic incident records loaded through the public API. "
            "No AI investigation or Hindsight retention was triggered."
        )
    else:
        print(
            "Demo seed requests completed through the public API. "
            "Verify actual Hindsight retention in Memory Explorer before "
            "the presentation."
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
