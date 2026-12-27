"""Observability intelligence endpoints (Prometheus/Loki) with explicit simulation mode."""
from __future__ import annotations

from fastapi import APIRouter, Query

from backend.app.services import observability_service

router = APIRouter()


@router.get("/observability/overview")
async def observability_overview() -> dict:
    """Return observability overview. Mode is 'live', 'degraded', 'simulated', or 'not_configured'."""
    return await observability_service.get_observability_overview()


@router.get("/observability/metrics")
async def observability_metrics(query: str = Query(default="up", max_length=500)) -> dict:
    """Query Prometheus (live when configured) or return explicitly-labeled simulated metrics."""
    return await observability_service.get_prometheus_metrics(query=query)


@router.get("/observability/logs")
async def observability_logs(
    query: str = Query(default='{job="buglens"}', max_length=500),
    limit: int = Query(default=50, ge=1, le=200),
) -> dict:
    """Query Loki (live when configured) or return explicitly-labeled simulated logs."""
    return await observability_service.get_loki_logs(query=query, limit=limit)
