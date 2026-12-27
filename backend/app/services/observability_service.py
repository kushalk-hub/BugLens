"""Observability intelligence: Prometheus/Loki integration with explicit simulation fallback.

This module NEVER presents simulated data as real production telemetry. Every response
includes a `mode` field: "live", "simulated", or "not_configured".
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from backend.app.core.config import get_settings


def _now() -> datetime:
    return datetime.now(UTC)


def _simulated_metrics() -> dict[str, Any]:
    """Deterministic, clearly-labeled sample metrics for demo/simulation mode."""
    now = _now()
    points = []
    for i in range(12):
        ts = now - timedelta(minutes=5 * (11 - i))
        # stable sample shape (not random) so demos are reproducible
        points.append({
            "timestamp": ts.isoformat(),
            "error_rate": round(0.01 + (i % 4) * 0.015, 4),
            "latency_p95_ms": 120 + (i % 5) * 35,
            "cpu_percent": 32 + (i % 3) * 9,
            "memory_percent": 58 + (i % 4) * 4,
        })
    return {
        "mode": "simulated",
        "label": "SIMULATED DATA - not from a live Prometheus instance",
        "source": None,
        "summary": {
            "error_rate": points[-1]["error_rate"],
            "latency_p95_ms": points[-1]["latency_p95_ms"],
            "cpu_percent": points[-1]["cpu_percent"],
            "memory_percent": points[-1]["memory_percent"],
            "status": "degraded",
        },
        "series": points,
        "generated_at": now.isoformat(),
    }


def _simulated_logs() -> dict[str, Any]:
    now = _now()
    entries = [
        {"timestamp": (now - timedelta(minutes=8)).isoformat(), "level": "ERROR", "service": "checkout-api",
         "message": "NullReferenceError: Cannot read property 'id' of undefined at checkout.py:84",
         "correlation_id": "req-sim-001"},
        {"timestamp": (now - timedelta(minutes=7)).isoformat(), "level": "WARN", "service": "checkout-api",
         "message": "Slow query detected duration_ms=1840 query=SELECT * FROM orders WHERE user_id=$1",
         "correlation_id": "req-sim-002"},
        {"timestamp": (now - timedelta(minutes=5)).isoformat(), "level": "ERROR", "service": "payments",
         "message": "TimeoutError: upstream payment gateway timed out after 5000ms",
         "correlation_id": "req-sim-003"},
        {"timestamp": (now - timedelta(minutes=3)).isoformat(), "level": "INFO", "service": "checkout-api",
         "message": "Health check recovered after transient DB connection error",
         "correlation_id": "req-sim-004"},
    ]
    return {
        "mode": "simulated",
        "label": "SIMULATED DATA - not from a live Loki instance",
        "source": None,
        "entries": entries,
        "patterns": [
            {"pattern": "NullReferenceError / undefined property", "count": 1, "severity": "error"},
            {"pattern": "Slow query / latency spike", "count": 1, "severity": "warning"},
            {"pattern": "Upstream timeout", "count": 1, "severity": "error"},
        ],
        "generated_at": now.isoformat(),
    }


async def get_prometheus_metrics(query: str = "up") -> dict[str, Any]:
    settings = get_settings()
    base = (settings.prometheus_url or "").strip().rstrip("/")
    if not base:
        if settings.observability_simulation_allowed:
            return _simulated_metrics()
        return {"mode": "not_configured", "label": "Prometheus URL not configured", "source": None,
                "summary": {}, "series": [], "generated_at": _now().isoformat()}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{base}/api/v1/query", params={"query": query})
            resp.raise_for_status()
            payload = resp.json()
        return {
            "mode": "live",
            "label": "Live Prometheus query result",
            "source": base,
            "query": query,
            "result": payload.get("data", {}).get("result", []),
            "generated_at": _now().isoformat(),
        }
    except Exception as exc:
        if settings.observability_simulation_allowed:
            data = _simulated_metrics()
            data["fallback_reason"] = f"Live Prometheus query failed: {exc.__class__.__name__}"
            data["source"] = base
            return data
        return {"mode": "error", "label": f"Prometheus query failed: {exc.__class__.__name__}",
                "source": base, "summary": {}, "series": [], "generated_at": _now().isoformat()}


async def get_loki_logs(query: str = '{job="buglens"}', limit: int = 50) -> dict[str, Any]:
    settings = get_settings()
    base = (settings.loki_url or "").strip().rstrip("/")
    if not base:
        if settings.observability_simulation_allowed:
            return _simulated_logs()
        return {"mode": "not_configured", "label": "Loki URL not configured", "source": None,
                "entries": [], "patterns": [], "generated_at": _now().isoformat()}
    try:
        now = _now()
        params = {
            "query": query,
            "limit": str(max(1, min(limit, 200))),
            "start": str(int((now - timedelta(minutes=30)).timestamp() * 1_000_000_000)),
            "end": str(int(now.timestamp() * 1_000_000_000)),
        }
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{base}/loki/api/v1/query_range", params=params)
            resp.raise_for_status()
            payload = resp.json()
        streams = payload.get("data", {}).get("result", [])
        entries = []
        for stream in streams:
            labels = stream.get("stream", {})
            for ts, line in stream.get("values", []):
                entries.append({
                    "timestamp": ts,
                    "level": labels.get("level", "INFO"),
                    "service": labels.get("service", labels.get("job", "unknown")),
                    "message": line,
                })
        return {
            "mode": "live",
            "label": "Live Loki query result",
            "source": base,
            "query": query,
            "entries": entries[:limit],
            "patterns": [],
            "generated_at": now.isoformat(),
        }
    except Exception as exc:
        if settings.observability_simulation_allowed:
            data = _simulated_logs()
            data["fallback_reason"] = f"Live Loki query failed: {exc.__class__.__name__}"
            data["source"] = base
            return data
        return {"mode": "error", "label": f"Loki query failed: {exc.__class__.__name__}",
                "source": base, "entries": [], "patterns": [], "generated_at": _now().isoformat()}


async def get_observability_overview() -> dict[str, Any]:
    settings = get_settings()
    # Counters provide useful live values even immediately after startup, unlike
    # rate() queries which need at least two scrape samples before they resolve.
    prom = await get_prometheus_metrics(
        "sum by (route, status)(buglens_http_requests_total)"
    )
    logs = await get_loki_logs(limit=20)
    prom_configured = bool((settings.prometheus_url or "").strip())
    loki_configured = bool((settings.loki_url or "").strip())
    # overall mode: live only if any source is live; simulated if fallback; not_configured if none configured
    modes = {prom.get("mode"), logs.get("mode")}
    if "live" in modes:
        overall = "live"
    elif prom_configured or loki_configured:
        overall = "degraded"
    elif settings.observability_simulation_allowed:
        overall = "simulated"
    else:
        overall = "not_configured"
    return {
        "mode": overall,
        "prometheus": {
            "configured": prom_configured,
            "url_set": prom_configured,
            "mode": prom.get("mode"),
        },
        "loki": {
            "configured": loki_configured,
            "url_set": loki_configured,
            "mode": logs.get("mode"),
        },
        "metrics": prom,
        "logs": logs,
        "generated_at": _now().isoformat(),
        "notes": [
            "Simulated data is explicitly labeled and must not be treated as production telemetry."
            if overall in {"simulated", "degraded"} else
            "Live observability data was queried from configured services."
        ],
    }
