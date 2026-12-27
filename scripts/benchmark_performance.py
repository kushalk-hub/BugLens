"""Measure real BugLens performance on the current host and live backend.

Run:
    $env:PYTHONPATH='.'
    .\\.venv\\Scripts\\python.exe scripts/benchmark_performance.py

No synthetic timings are produced. Every number is measured with time.perf_counter
against the configured local GPT-2 model or the live BugLens API.
"""
from __future__ import annotations

import ctypes
import json
import os
import sys
import time
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
sys.path.insert(0, str(ROOT))

API_BASE = os.getenv("BENCH_API_BASE", "http://127.0.0.1:8000/api/v1")


def peak_rss_mb() -> float:
    """Return peak working set size of this process in MiB (Windows)."""
    try:
        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_uint32),
                ("PageFaultCount", ctypes.c_uint32),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        from ctypes import wintypes

        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(counters)
        get_process = ctypes.windll.kernel32.GetCurrentProcess
        get_process.restype = wintypes.HANDLE
        get_memory = ctypes.windll.psapi.GetProcessMemoryInfo
        get_memory.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
            wintypes.DWORD,
        ]
        get_memory.restype = wintypes.BOOL
        ok = get_memory(get_process(), ctypes.byref(counters), counters.cb)
        if ok:
            return round(counters.PeakWorkingSetSize / (1024 * 1024), 1)
    except Exception:
        pass
    return -1.0


def timed(fn, *args, **kwargs):
    t0 = time.perf_counter()
    result = fn(*args, **kwargs)
    return round((time.perf_counter() - t0) * 1000, 1), result


def measure_gpt2():
    from ai.llm.gpt2_local import _load as load_local_model
    from backend.app.services.llm.gpt2_service import generate_investigation_draft, get_gpt2_provider

    provider_ms, provider = timed(get_gpt2_provider)
    if provider is None:
        return {"error": "GPT2_MODEL_PATH not configured", "provider_creation_ms": provider_ms}
    model_load_ms, _ = timed(load_local_model, provider.model_path, provider.device)
    gen_ms, draft = timed(
        generate_investigation_draft,
        title="Nested blueprint prefix lost",
        description="Child blueprint does not inherit parent url_prefix when registering nested blueprints.",
        facts=[
            "BL-001 baseline test tests/test_blueprints.py fails on commit 7916628",
            "register_blueprint(parent, child, url_prefix=None) in src/tinyroute/blueprints.py",
        ],
        duplicate_candidates=[{"title": "BL-001 nested blueprint prefix", "score": 0.92}],
        hypotheses=[{"text": "parent prefix is not propagated when child has no explicit prefix"}],
        fix_recommendations=["combine parent and child url_prefix in register_blueprint"],
    )
    second_ms, _ = timed(
        generate_investigation_draft,
        title="Second cached inference",
        description="Measure warm local GPT-2 inference with singleton model already loaded.",
        facts=["register_blueprint in src/tinyroute/blueprints.py"],
        duplicate_candidates=[],
        hypotheses=[],
        fix_recommendations=[],
    )
    return {
        "model_path": provider.model_path,
        "device": provider.device,
        "provider_creation_ms": provider_ms,
        "model_load_ms": model_load_ms,
        "timeout_seconds": provider.timeout,
        "first_draft_generation_ms": gen_ms,
        "warm_draft_generation_ms": second_ms,
        "status": draft.get("status"),
        "provider_reported_latency_ms": draft.get("latency_ms"),
        "prompt_tokens": draft.get("prompt_tokens"),
        "completion_tokens": draft.get("completion_tokens"),
        "peak_process_rss_mb": peak_rss_mb(),
    }


def api_call(client: httpx.Client, method: str, path: str, **kwargs):
    ms, resp = timed(client.request, method, f"{API_BASE}{path}", **kwargs)
    resp.raise_for_status()
    return ms, resp.json()


def measure_api():
    client = httpx.Client(timeout=180.0)
    out: dict = {"api_base": API_BASE}
    try:
        ms, health = api_call(client, "GET", "/health")
        out["health"] = {"ms": ms, "components": health.get("components")}

        dup_payload = {
            "title": "Nested blueprint prefix lost",
            "description": "Child blueprint does not inherit parent url_prefix when registering nested blueprints.",
            "top_k": 5,
        }
        ms, dup = api_call(client, "POST", "/duplicates/check", json=dup_payload)
        out["duplicate_detection"] = {"ms": ms, "candidates": len(dup.get("candidates", []))}

        ms, search = api_call(client, "POST", "/search", json={"query": "blueprint url_prefix nested", "top_k": 10})
        out["historical_retrieval"] = {
            "ms": ms,
            "results": len(search.get("results", [])),
            "embedding_backend": search.get("embedding_backend"),
        }

        ms, obs = api_call(client, "GET", "/observability/overview")
        out["observability_overview"] = {"ms": ms, "mode": obs.get("mode")}

        def duplicate_call(_index: int) -> float:
            elapsed, _ = timed(
                client.post,
                f"{API_BASE}/duplicates/check",
                json=dup_payload,
                timeout=120.0,
            )
            return elapsed

        concurrent_started = time.perf_counter()
        with ThreadPoolExecutor(max_workers=4) as pool:
            concurrent_ms = list(pool.map(duplicate_call, range(4)))
        out["concurrent_duplicate_detection"] = {
            "requests": len(concurrent_ms),
            "workers": 4,
            "total_ms": round((time.perf_counter() - concurrent_started) * 1000, 1),
            "request_latencies_ms": concurrent_ms,
        }

        # Complete investigation (includes LangGraph, GPT-2 draft, evidence retrieval).
        payload = {
            "title": "Benchmark BL-001 nested blueprint prefix lost",
            "description": "Child blueprint does not inherit parent url_prefix when registering nested blueprints. Expected /shop/items, got /items.",
            "commit_sha": "7916628eeb42cea5f45b4059679bec22bb7f2775",
        }
        t0 = time.perf_counter()
        created = client.post(f"{API_BASE}/investigations", json=payload, timeout=60.0)
        created.raise_for_status()
        inv_id = created.json()["id"]
        for _ in range(120):
            time.sleep(2.0)
            status = client.get(f"{API_BASE}/investigations/{inv_id}", timeout=30.0).json()
            if status.get("status") in {"COMPLETED", "FAILED", "BLOCKED", "NEEDS_REVIEW"}:
                break
        total_ms = round((time.perf_counter() - t0) * 1000, 1)
        report = client.get(f"{API_BASE}/investigations/{inv_id}/report", timeout=60.0).json()
        graph_ms, graph_response = timed(
            client.get, f"{API_BASE}/investigations/{inv_id}/graphify/graph", timeout=60.0
        )
        metric_response = client.get(f"{API_BASE.rsplit('/api/v1', 1)[0]}/metrics")
        graph_metric = {"count": None, "sum_seconds": None}
        for line in metric_response.text.splitlines():
            if line.startswith("buglens_graphify_generation_seconds_count "):
                graph_metric["count"] = int(float(line.rsplit(" ", 1)[-1]))
            elif line.startswith("buglens_graphify_generation_seconds_sum "):
                graph_metric["sum_seconds"] = float(line.rsplit(" ", 1)[-1])
        out["graphify_generation"] = {
            "api_ms": graph_ms,
            "status_code": graph_response.status_code,
            "nodes": len(graph_response.json().get("nodes", [])) if graph_response.is_success else None,
            "edges": (
                len(graph_response.json().get("edges", graph_response.json().get("links", [])))
                if graph_response.is_success else None
            ),
            **graph_metric,
        }
        out["complete_investigation"] = {
            "investigation_id": inv_id,
            "status": status.get("status"),
            "total_ms": total_ms,
            "gpt2_status": (report.get("gpt2_draft") or {}).get("status"),
            "gpt2_latency_ms": (report.get("gpt2_draft") or {}).get("latency_ms"),
            "workflow_trace_nodes": len(report.get("workflow_trace") or []),
            "history_matches": len(report.get("history_matches") or []),
        }

        # Fix proposal + real test execution verification.
        ms, proposal = api_call(client, "POST", f"/investigations/{inv_id}/propose", json={})
        patch = proposal.get("diff", "")
        ms_verify, verification = api_call(
            client, "POST", f"/investigations/{inv_id}/verify", json={"candidate_patch": patch}
        )
        out["fix_verification"] = {
            "propose_ms": ms,
            "verify_ms": ms_verify,
            "verdict": verification.get("verdict"),
            "baseline_ms": (verification.get("baseline_run") or {}).get("duration_ms"),
            "candidate_ms": (verification.get("candidate_run") or {}).get("duration_ms"),
            "baseline_outcome": (verification.get("baseline_run") or {}).get("outcome"),
            "candidate_outcome": (verification.get("candidate_run") or {}).get("outcome"),
        }
        try:
            stats = subprocess.run(
                ["docker", "stats", "--no-stream", "--format", "{{.Name}}|{{.MemUsage}}"],
                capture_output=True, text=True, timeout=15, check=True,
            )
            out["container_memory_snapshot"] = {
                line.split("|", 1)[0]: line.split("|", 1)[1]
                for line in stats.stdout.splitlines() if "|" in line
            }
        except (OSError, subprocess.SubprocessError) as exc:
            out["container_memory_snapshot"] = {"unavailable": str(exc)}
    finally:
        client.close()
    return out


def main():
    result = {
        "measured_at": datetime.now(UTC).isoformat(),
        "host": "13th Gen Intel(R) Core(TM) i5-13420H, 8 cores/12 logical, 16 GB RAM",
        "gpt2_local": measure_gpt2(),
        "live_api": measure_api(),
    }
    out_path = ROOT / "reports" / "performance_benchmark.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
