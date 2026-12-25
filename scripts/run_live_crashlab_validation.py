"""Live validation: run CrashLab and BugLens as separate processes and test via real HTTP.

This satisfies the "separate website/process + real HTTP" requirement in a local environment.

Usage:
  python scripts/run_live_crashlab_validation.py

Outputs:
  reports/live_crashlab_results.json
  CRASH_TESTING_REPORT.md (updated with live HTTP run)
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable


def wait_http(url: str, timeout_s: float = 30.0) -> None:
    deadline = time.time() + timeout_s
    last = None
    while time.time() < deadline:
        try:
            r = httpx.get(url, timeout=2.0)
            # 503 can mean "app up but DB down" (BugLens health) - still ready for HTTP testing.
            if r.status_code < 500 or r.status_code == 503:
                return
            last = f"status={r.status_code}"
        except Exception as e:
            last = str(e)
        time.sleep(0.5)
    raise RuntimeError(f"Service not ready: {url} ({last})")


def start_process(cmd: list[str], env: dict[str, str], name: str) -> subprocess.Popen:
    log_path = ROOT / "reports" / f"{name}.log"
    log_path.parent.mkdir(exist_ok=True)
    log_file = open(log_path, "w", encoding="utf-8")
    p = subprocess.Popen(cmd, cwd=str(ROOT), env=env, stdout=log_file, stderr=subprocess.STDOUT, text=True)
    return p


def main():
    reports_dir = ROOT / "reports"
    reports_dir.mkdir(exist_ok=True)

    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    env["INVESTIGATION_REPOSITORY"] = "memory"
    env["AUTH_ENABLED"] = "false"
    env["DATABASE_URL"] = "sqlite+aiosqlite:///./buglens_demo.db"

    # start CrashLab (separate process/website)
    crash_proc = start_process([PY, "-m", "uvicorn", "crashlab.app:app", "--host", "127.0.0.1", "--port", "8099"], env, "crashlab")
    # start BugLens (separate process)
    buglens_proc = start_process([PY, "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8000"], env, "buglens")
    try:
        wait_http("http://127.0.0.1:8099/health", 30)
        wait_http("http://127.0.0.1:8000/api/v1/health", 60)

        crash = httpx.Client(base_url="http://127.0.0.1:8099", timeout=10.0)
        buglens = httpx.Client(base_url="http://127.0.0.1:8000/api/v1", timeout=30.0)

        scenarios = [
            {"id":"CRASH-001","category":"backend exception","method":"GET","url":"/users/1","json":None,"expected":"200 user profile","title":"User profile endpoint crashes on missing role field"},
            {"id":"CRASH-002","category":"backend exception","method":"POST","url":"/checkout","json":{"user_id":"1","order_id":"100","coupon_code":"SAVE20"},"expected":"200 checkout total","title":"Checkout crashes when coupon code is unknown"},
            {"id":"CRASH-003","category":"backend type error","method":"POST","url":"/checkout","json":{"user_id":"1","order_id":"100","coupon_code":"SAVE10"},"expected":"200 checkout total","title":"Checkout crashes with TypeError when quantity is missing"},
            {"id":"CRASH-004","category":"invalid input","method":"GET","url":"/reports/export?format=pdf","json":None,"expected":"200 export","title":"Export report crashes on unsupported format"},
            {"id":"CRASH-005","category":"performance","method":"GET","url":"/slow?delay_ms=1200","json":None,"expected":"response under 300ms","title":"Slow endpoint exceeds acceptable latency budget"},
            {"id":"CRASH-006","category":"database/dependency","method":"GET","url":"/db/orders/100","json":None,"expected":"200 order","title":"DB order lookup fails with connection timeout"},
            {"id":"CRASH-007","category":"duplicate symptom","method":"GET","url":"/users/1","json":None,"expected":"200 user profile","title":"User profile endpoint crashes again (duplicate symptom)"},
            {"id":"CRASH-008","category":"duplicate symptom","method":"POST","url":"/checkout","json":{"user_id":"1","order_id":"100","coupon_code":"SAVE20"},"expected":"200 checkout total","title":"Checkout coupon crash repeats for SAVE20 (duplicate symptom)"},
            {"id":"CRASH-009","category":"invalid input","method":"GET","url":"/search?q=","json":None,"expected":"200 search results","title":"Search crashes on empty query"},
            {"id":"CRASH-010","category":"authentication","method":"POST","url":"/login","json":{"username":"ada","password":"wrong"},"expected":"200 login token","title":"Login returns 401 for invalid credentials (auth failure case)"},
            {"id":"CRASH-011","category":"authentication/bug","method":"GET","url":"/admin/stats","json":None,"expected":"403 without key / 200 with key","title":"Admin stats crashes when API key header is missing"},
            {"id":"CRASH-012","category":"backend exception","method":"GET","url":"/orders/999/invoice","json":None,"expected":"200 invoice","title":"Invoice endpoint crashes for missing order"},
            {"id":"CRASH-013","category":"dependency failure","method":"GET","url":"/external/shipping","json":None,"expected":"200 shipping quote","title":"Shipping quote fails when upstream dependency times out"},
            {"id":"CRASH-014","category":"data integrity/regression","method":"POST","url":"/orders/100/refund","json":None,"expected":"200 refund with non-negative total","title":"Refund endpoint allows negative total (business logic regression)"},
            {"id":"CRASH-015","category":"config/feature flag","method":"GET","url":"/feature/flag?name=missing_flag","json":None,"expected":"200 flag state","title":"Feature flag lookup crashes for unknown flag"},
            {"id":"CRASH-016","category":"frontend integration contract","method":"GET","url":"/users/2","json":None,"expected":"200 user profile","title":"Frontend user page breaks when API user is missing (404/KeyError)"},
            {"id":"CRASH-017","category":"timeout/performance","method":"GET","url":"/slow?delay_ms=2500","json":None,"expected":"response under 500ms","title":"Slow endpoint causes near-timeout latency"},
            {"id":"CRASH-018","category":"db/dependency","method":"GET","url":"/db/orders/999","json":None,"expected":"graceful not-found or order","title":"DB-backed order endpoint crashes instead of handling missing record"},
            {"id":"CRASH-019","category":"duplicate symptom different endpoint","method":"GET","url":"/orders/100/invoice","json":None,"expected":"200 invoice","title":"Invoice crashes due to missing currency field (similar schema bug)"},
            {"id":"CRASH-020","category":"non-duplicate control","method":"GET","url":"/health","json":None,"expected":"200 healthy","title":"Health endpoint control case (no crash)"},
        ]

        results = []
        for s in scenarios:
            t0 = time.perf_counter()
            try:
                if s["method"] == "GET":
                    resp = crash.get(s["url"])
                else:
                    resp = crash.post(s["url"], json=s["json"])
                elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
                try:
                    body = resp.json()
                except Exception:
                    body = {"text": resp.text[:1000]}
            except Exception as e:
                elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
                resp = None
                body = {"client_error": str(e)}

            status_code = resp.status_code if resp is not None else 0
            is_failure = status_code >= 500 or (s["category"].startswith("timeout") and elapsed_ms > 500) or (s["id"] == "CRASH-010" and status_code == 401) or (s["id"] == "CRASH-014" and status_code == 200)
            # CRASH-014 is a logic/regression failure even if HTTP 200

            bug_payload = {
                "title": s["title"],
                "description": f"Live CrashLab scenario {s['id']} ({s['category']}). {s['method']} {s['url']} returned {status_code} in {elapsed_ms}ms. Expected: {s['expected']}.",
                "repro_steps": f"1. Start CrashLab on :8099\n2. Send {s['method']} {s['url']}\n3. Observe response/logs.",
                "stack_trace": json.dumps(body, ensure_ascii=False)[:4000],
                "source": "MANUAL",
            }

            # BugLens duplicate check over HTTP
            dup = {}
            try:
                d = buglens.post("/duplicates/check", json={"title": bug_payload["title"], "description": bug_payload["description"], "stack_trace": bug_payload["stack_trace"], "top_k": 5})
                dup = d.json()
            except Exception as e:
                dup = {"error": str(e)}

            # BugLens investigation creation over HTTP
            inv = {}
            inv_status = 0
            try:
                ir = buglens.post("/investigations", json=bug_payload)
                inv_status = ir.status_code
                inv = ir.json()
            except Exception as e:
                inv = {"error": str(e)}

            # Fetch investigation status/report if created
            inv_id = inv.get("id")
            report_status = None
            report_summary = None
            if inv_id:
                # allow brief time for background thread (if any)
                time.sleep(0.2)
                try:
                    sr = buglens.get(f"/investigations/{inv_id}")
                    if sr.status_code == 200:
                        inv_state = sr.json()
                        report_status = inv_state.get("status")
                except Exception:
                    pass
                try:
                    rr = buglens.get(f"/investigations/{inv_id}/report")
                    if rr.status_code == 200:
                        rep = rr.json()
                        report_summary = {
                            "status": rep.get("status"),
                            "history_matches": len(rep.get("history_matches", [])),
                            "hypotheses": len(rep.get("hypotheses", [])),
                            "facts": len(rep.get("facts", [])),
                        }
                    else:
                        report_summary = {"error_status": rr.status_code, "body": rr.text[:300]}
                except Exception as e:
                    report_summary = {"error": str(e)}

            results.append({
                "scenario_id": s["id"],
                "category": s["category"],
                "title": s["title"],
                "endpoint": f"{s['method']} {s['url']}",
                "expected": s["expected"],
                "actual_status_code": status_code,
                "elapsed_ms": elapsed_ms,
                "actual_body": body,
                "failure_detected": is_failure,
                "buglens_duplicate_check": {
                    "http_status": 200 if "likelihood" in dup else None,
                    "likelihood": dup.get("likelihood"),
                    "duplicate_likely": dup.get("duplicate_likely"),
                    "candidate_count": len(dup.get("candidates", [])) if isinstance(dup.get("candidates"), list) else None,
                    "notes": dup.get("notes"),
                },
                "buglens_investigation": {
                    "create_http_status": inv_status,
                    "investigation_id": inv_id,
                    "initial_status": inv.get("status"),
                    "polled_status": report_status,
                    "report_summary": report_summary,
                },
            })

        # risk and observability via HTTP
        risk = buglens.get("/risk/project").json()
        obs = buglens.get("/observability/overview").json()
        # crashlab logs via HTTP
        crash_logs = crash.get("/logs?limit=20").json()

        summary = {
            "generated_at": datetime.now(UTC).isoformat(),
            "mode": "live_http_separate_processes",
            "crashlab_base_url": "http://127.0.0.1:8099",
            "buglens_base_url": "http://127.0.0.1:8000/api/v1",
            "total_scenarios": len(results),
            "failures_detected": sum(1 for r in results if r["failure_detected"]),
            "investigations_created": sum(1 for r in results if r["buglens_investigation"].get("investigation_id")),
            "duplicate_checks_with_response": sum(1 for r in results if r["buglens_duplicate_check"].get("http_status") == 200),
            "reports_available": sum(1 for r in results if isinstance(r["buglens_investigation"].get("report_summary"), dict) and r["buglens_investigation"]["report_summary"].get("status")),
            "risk_snapshot": {"score": risk.get("score"), "category": risk.get("category"), "investigation_count": risk.get("investigation_count")},
            "observability_mode": obs.get("mode"),
            "results": results,
            "crashlab_log_sample": crash_logs.get("items", [])[-10:],
        }
        (reports_dir / "live_crashlab_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

        # Markdown report
        lines = []
        lines += ["# Crash Testing Report (Live HTTP / Separate Processes)", "", f"Generated: {summary['generated_at']}", ""]
        lines += ["## Environment", "", "- CrashLab: separate FastAPI process on `http://127.0.0.1:8099` (real HTTP)", "- BugLens: separate FastAPI process on `http://127.0.0.1:8000/api/v1` (real HTTP)", f"- Observability mode: {summary['observability_mode']}", ""]
        lines += ["## Summary", "", f"- Total scenarios: {summary['total_scenarios']}", f"- Failures detected: {summary['failures_detected']}", f"- Investigations created: {summary['investigations_created']}", f"- Duplicate checks (HTTP 200): {summary['duplicate_checks_with_response']}", f"- Reports available: {summary['reports_available']}", f"- Project risk score: {risk.get('score')} ({risk.get('category')})", ""]
        lines += ["## Scenario Results", ""]
        for r in results:
            lines += [f"### {r['scenario_id']} - {r['category']}", f"- Title: {r['title']}", f"- Endpoint: `{r['endpoint']}`", f"- Expected: {r['expected']}", f"- Actual: HTTP {r['actual_status_code']} in {r['elapsed_ms']}ms", f"- Body: `{json.dumps(r['actual_body'])[:400]}`", f"- Duplicate check: likelihood={r['buglens_duplicate_check'].get('likelihood')} candidates={r['buglens_duplicate_check'].get('candidate_count')}", f"- Investigation: id={r['buglens_investigation'].get('investigation_id')} create_status={r['buglens_investigation'].get('create_http_status')} polled={r['buglens_investigation'].get('polled_status')}", ""]
        lines += ["## CrashLab Log Sample (real HTTP service logs)", "", "```json", json.dumps(summary["crashlab_log_sample"], indent=2)[:8000], "```", ""]
        lines += ["## Limitations", "", "- Ran locally as separate processes (not Docker containers) in this environment; Docker compose service for CrashLab is provided.", "- BugLens used in-memory repository and no live Postgres/pgvector index in this run; duplicate check degrades to unknown when index unavailable.", "- Observability was simulated unless Prometheus/Loki configured.", "- Fix verification/demo approval workflow not fully automated against CrashLab code patches in this run.", ""]
        (ROOT / "CRASH_TESTING_REPORT.md").write_text("\n".join(lines), encoding="utf-8")

        print(json.dumps({k:v for k,v in summary.items() if k not in ('results','crashlab_log_sample')}, indent=2))
        print(f"Wrote {reports_dir / 'live_crashlab_results.json'}")
    finally:
        for p in (buglens_proc, crash_proc):
            try:
                p.terminate()
                p.wait(timeout=5)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass


if __name__ == "__main__":
    main()
