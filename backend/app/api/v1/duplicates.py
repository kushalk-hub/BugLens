"""Duplicate detection endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from backend.app.services.duplicate_service import list_decisions, record_decision
from backend.app.services.search_service import run_search
from shared.api_contracts.models import SearchRequest

router = APIRouter()


class DuplicateCheckRequest(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    description: str = ""
    stack_trace: str | None = None
    top_k: int = Field(default=5, ge=1, le=20)


class DuplicateDecisionRequest(BaseModel):
    investigation_id: str | None = None
    candidate_record_id: str = Field(min_length=1)
    candidate_title: str | None = None
    decision: str = Field(description="CONFIRMED_DUPLICATE | REJECTED | RELATED")
    reviewer: str = "unknown"
    notes: str = ""


def _likelihood(score: float | None) -> str:
    if score is None:
        return "unknown"
    if score >= 0.85:
        return "high"
    if score >= 0.65:
        return "medium"
    if score >= 0.45:
        return "low"
    return "unlikely"


@router.post("/duplicates/check")
def check_duplicates(request: DuplicateCheckRequest) -> dict:
    query = " ".join(part for part in [request.title, request.description, request.stack_trace or ""] if part).strip()
    try:
        response = run_search(SearchRequest(query=query, top_k=request.top_k))
    except Exception as exc:
        return {
            "query": query,
            "top_score": None,
            "likelihood": "unknown",
            "candidates": [],
            "notes": [f"Duplicate check unavailable: {exc}"],
        }

    candidates = []
    for match in response.results:
        candidates.append(
            {
                "record_id": match.record_id,
                "source_type": match.source_type.value,
                "title": match.title,
                "source_url": match.source_url,
                "score": match.score,
                "snippet": match.snippet,
                "duplicate_likelihood": _likelihood(match.score),
                "reasons": [
                    reason
                    for reason in [
                        "semantic/vector or lexical overlap from hybrid retrieval" if match.score is not None else None,
                        "stack-trace-like text present in candidate" if "traceback" in (match.snippet or "").lower() else None,
                        "same source family may indicate recurrence" if match.source_type else None,
                    ]
                    if reason
                ],
            }
        )

    top_score = candidates[0]["score"] if candidates else None
    notes = []
    if response.failures:
        notes.append("Retrieval diagnostics indicate degraded or failed search; duplicate result may be incomplete.")
    if response.sources_unavailable:
        notes.append("Some historical sources were unavailable during duplicate check.")
    if not candidates:
        notes.append("No similar historical candidates were returned by the current index.")

    return {
        "query": query,
        "top_score": top_score,
        "likelihood": _likelihood(top_score),
        "candidates": candidates,
        "notes": notes,
        "diagnostics": {
            "retrieval_methods": response.retrieval_methods,
            "sources_searched": response.sources_searched,
            "sources_unavailable": response.sources_unavailable,
            "failures": response.failures,
            "embedding_backend": response.embedding_backend,
            "fused_candidates": response.fused_candidates,
        },
    }


@router.get("/duplicates/decisions")
def get_duplicate_decisions(investigation_id: str | None = Query(default=None)) -> dict:
    try:
        return {"items": list_decisions(investigation_id=investigation_id)}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Duplicate decision store unavailable: {exc}") from exc


@router.post("/duplicates/decisions")
def post_duplicate_decision(payload: DuplicateDecisionRequest) -> dict:
    try:
        return {"item": record_decision(payload.model_dump())}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Duplicate decision store unavailable: {exc}") from exc
