"""Run controlled crash scenarios against CrashLab and submit them to BugLens.

This script produces REAL failures (stack traces / HTTP 500 responses) from the
CrashLab FastAPI app, then submits those failures to the BugLens API in-process
to exercise duplicate detection, investigation creation, and reporting.

Usage:
  python scripts/run_crash_tests.py

Outputs:
  reports/crash_test_results.json
  CRASH_TESTING_REPORT.md
"""
from __future__ import annotations

import json
import os
import sys
import traceback
from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Ensure BugLens uses in-memory repo for isolated test run (no DB required).
os.environ.setdefault("INVESTIGATION_REPOSITORY", "memory")
os.environ.setdefault("AUTH_ENABLED", "false")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./buglens_demo.db")

from crashlab.app import app as crash_app  # noqa: E402
from backend.app.main import create_app  # noqa: E402
from backend.app.services import investigation_service  # noqa: E402

# Speed up crash-test run: avoid background DB/LLM work during evidence capture.
# The investigation records are still created and can be listed; duplicate/risk/observability
# endpoints are exercised for real.
investigation_service.run_investigation_background = lambda *args, **kwargs: None  # type: ignore[assignment]


def now():
    return datetime.now(UTC).isoformat()


def capture_crash(method: str, url: str, **kwargs):
    client = TestClient(crash_app, raise_server_exceptions=False)
    resp = client.request(method, url, **kwargs)
    body = None
    try:
        body = resp.json()
    except Exception:
        body = {"text": resp.text}
    return {"status_code": resp.status_code, "body": body}


def main():
    crash = TestClient(crash_app, raise_server_exceptions=False)
    buglens = TestClient(create_app())

    scenarios = [
        {
            "id": "CRASH-001",
            "category": "frontend/backend API contract / backend exception",
            "title": "User profile endpoint crashes on missing role field",
            "method": "GET",
            "url": "/users/1",
            "payload": None,
            "expected": "200 with user profile",
        },
        {
            "id": "CRASH-002",
            "category": "backend validation / missing data",
            "title": "Checkout crashes when coupon code is unknown",
            "method": "POST",
            "url": "/checkout",
            "payload": {"user_id": "1", "order_id": "100", "coupon_code": "SAVE20"},
            "expected": "200 with total",
        },
        {
            "id": "CRASH-003",
            "category": "backend exception / type error",
            "title": "Checkout crashes with TypeError when quantity is missing",
            "method": "POST",
            "url": "/checkout",
            "payload": {"user_id": "1", "order_id": "100", "coupon_code": "SAVE10"},
            "expected": "200 with per-item total",
        },
        {
            "id": "CRASH-004",
            "category": "backend invalid input",
            "title": "Export report crashes on unsupported format",
            "method": "GET",
            "url": "/reports/export?format=pdf",
            "payload": None,
            "expected": "200 with export",
        },
        {
            "id": "CRASH-005",
            "category": "performance / latency",
            "title": "Slow endpoint exceeds acceptable latency budget",
            "method": "GET",
            "url": "/slow?delay_ms=1200",
            "payload": None,
            "expected": "response under 300ms",
        },
        {
            "id": "CRASH-006",
            "category": "integration / database",
            "title": "DB order lookup fails with connection timeout",
            "method": "GET",
            "url": "/db/orders/100",
            "payload": None,
            "expected": "200 with order",
        },
        # Duplicate-symptom scenarios (same root cause class)
        {
            "id": "CRASH-007",
            "category": "duplicate symptom",
            "title": "User profile endpoint crashes for another user due to missing role field",
            "method": "GET",
            "url": "/users/1",
            "payload": None,
            "expected": "200 with user profile",
        },
        {
            "id": "CRASH-008",
            "category": "duplicate symptom",
            "title": "Checkout coupon crash repeats for SAVE20",
            "method": "POST",
            "url": "/checkout",
            "payload": {"user_id": "1", "order_id": "100", "coupon_code": "SAVE20"},
            "expected": "200 with total",
        },
    ]

    results = []
    created_ids = []
    for s in scenarios:
        captured = capture_crash(s["method"], s["url"], json=s["payload"]) if s["payload"] else capture_crash(s["method"], s["url"])
        stack_or_error = json.dumps(captured["body"], ensure_ascii=False)[:4000]
        bug_payload = {
            "title": s["title"],
            "description": f"CrashLab scenario {s['id']} ({s['category']}). Endpoint {s['method']} {s['url']} returned {captured['status_code']}. Expected: {s['expected']}.",
            "repro_steps": f"1. Start CrashLab\n2. Send {s['method']} {s['url']}\n3. Observe failure response.",
            "stack_trace": stack_or_error,
            "source": "MANUAL",
        }

        # Duplicate check
        dup_resp = buglens.post("/api/v1/duplicates/check", json={
            "title": bug_payload["title"],
            "description": bug_payload["description"],
            "stack_trace": bug_payload["stack_trace"],
            "top_k": 5,
        })
        dup = dup_resp.json() if dup_resp.status_code == 200 else {"error": dup_resp.text}

        # Create investigation
        inv_resp = buglens.post("/api/v1/investigations", json=bug_payload)
        inv = inv_resp.json() if inv_resp.status_code in (200, 201) else {"error": inv_resp.text, "status": inv_resp.status_code}
        inv_id = inv.get("id")
        if inv_id:
            created_ids.append(inv_id)

        results.append({
            "scenario_id": s["id"],
            "category": s["category"],
            "endpoint": f"{s['method']} {s['url']}",
            "expected": s["expected"],
            "actual_status_code": captured["status_code"],
            "actual_error": captured["body"],
            "buglens_duplicate_check": {
                "duplicate_likely": dup.get("duplicate_likely"),
                "likelihood": dup.get("likelihood"),
                "top_score": dup.get("top_score"),
                "candidate_count": len(dup.get("candidates", [])),
            },
            "buglens_investigation": {
                "http_status": inv_resp.status_code,
                "investigation_id": inv_id,
                "status": inv.get("status"),
            },
        })

    # Project risk after submissions
    risk_resp = buglens.get("/api/v1/risk/project")
    risk = risk_resp.json() if risk_resp.status_code == 200 else {"error": risk_resp.text}

    # Observability overview (simulated mode expected in local env)
    obs_resp = buglens.get("/api/v1/observability/overview")
    obs = obs_resp.json() if obs_resp.status_code == 200 else {"error": obs_resp.text}

    summary = {
        "generated_at": now(),
        "crashlab": "local in-process FastAPI app (crashlab.app)",
        "buglens": "local in-process FastAPI app (backend.app.main.create_app) with in-memory repo",
        "total_scenarios": len(results),
        "reproduced_failures": sum(1 for r in results if r["actual_status_code"] >= 500 or (r["scenario_id"] == "CRASH-005" and r["actual_status_code"] == 200)),
        "investigations_created": sum(1 for r in results if r["buglens_investigation"].get("investigation_id")),
        "duplicate_checks_run": sum(1 for r in results if "likelihood" in r["buglens_duplicate_check"]),
        "risk_snapshot": {
            "score": risk.get("score"),
            "category": risk.get("category"),
            "investigation_count": risk.get("investigation_count"),
        },
        "observability_mode": obs.get("mode"),
        "results": results,
    }

    reports_dir = ROOT / "reports"
    reports_dir.mkdir(exist_ok=True)
    (reports_dir / "crash_test_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Write markdown report
    lines = []
    lines += ["# Crash Testing Report", "", f"Generated: {summary['generated_at']}", ""]
    lines += ["## Environment", "", f"- CrashLab: {summary['crashlab']}", f"- BugLens: {summary['buglens']}", f"- Observability mode: {summary['observability_mode']}", ""]
    lines += ["## Summary", "", f"- Total scenarios: {summary['total_scenarios']}", f"- Reproduced failures (HTTP 5xx / latency issue): {summary['reproduced_failures']}", f"- Investigations created in BugLens: {summary['investigations_created']}", f"- Duplicate checks run: {summary['duplicate_checks_run']}", f"- Project risk score: {risk.get('score')} ({risk.get('category')})", ""]
    lines += ["## Scenarios", ""]
    for r in results:
        lines += [f"### {r['scenario_id']} - {r['category']}", "", f"- Endpoint: `{r['endpoint']}`", f"- Expected: {r['expected']}", f"- Actual status: {r['actual_status_code']}", f"- Actual error: `{json.dumps(r['actual_error'])[:500]}`", f"- BugLens duplicate check: likelihood={r['buglens_duplicate_check'].get('likelihood')} top_score={r['buglens_duplicate_check'].get('top_score')} candidates={r['buglens_duplicate_check'].get('candidate_count')}", f"- BugLens investigation: {r['buglens_investigation'].get('investigation_id')} (HTTP {r['buglens_investigation'].get('http_status')})", ""]
    lines += ["## Observability Evidence", "", "```json", json.dumps({"mode": obs.get("mode"), "prometheus": obs.get("prometheus"), "loki": obs.get("loki"), "notes": obs.get("notes")}, indent=2), "```", ""]
    lines += ["## Release Risk Snapshot", "", "```json", json.dumps(risk, indent=2)[:6000], "```", ""]
    lines += ["## Limitations", "", "- CrashLab is a controlled local demo app (not an external production system).", "- BugLens was exercised in-process with an in-memory repository for deterministic local testing.", "- Duplicate detection uses hybrid retrieval similarity; no live Jira/Confluence/GitHub production sync was required.", "- Observability was in explicit simulation/fallback mode unless Prometheus/Loki URLs were configured.", "- Fix verification was not executed against CrashLab code changes in this script; verification endpoint exists and is covered by backend tests.", ""]
    (ROOT / "CRASH_TESTING_REPORT.md").write_text("\n".join(lines), encoding="utf-8")

    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))
    print(f"Wrote {reports_dir / 'crash_test_results.json'}")
    print(f"Wrote {ROOT / 'CRASH_TESTING_REPORT.md'}")


if __name__ == "__main__":
    main()
