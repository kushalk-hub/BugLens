"""Duplicate bug detection endpoint.

Uses the existing hybrid retrieval pipeline (semantic + keyword + trigram/fuzzy signals
as exposed by retrieval) and adds an explainable duplicate-likelihood summary.
This is decision support, not automatic duplicate closure.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.app.services import duplicate_service
from backend.app.services.search_service import run_search
from shared.api_contracts.models import SearchRequest
from shared.errors import BugLensError

router = APIRouter()


def _likelihood(score: float) -> str:
    # score is the normalized fusion score from retrieval (not a calibrated probability)
    if score >= 0.75:
        return "high"
    if score >= 0.45:
        return "medium"
    if score > 0:
        return "low"
    return "none"


def _explain(match: dict) -> list[str]:
    reasons: list[str] = []
    if match.get("source_type"):
        reasons.append(f"Matched historical source type: {match['source_type']}")
    if match.get("score", 0) >= 0.75:
        reasons.append("High normalized retrieval score from hybrid search (semantic/keyword/fuzzy fusion).")
    elif match.get("score", 0) >= 0.45:
        reasons.append("Moderate normalized retrieval score from hybrid search.")
    elif match.get("score", 0) > 0:
        reasons.append("Low but non-zero retrieval score; may share symptoms only.")
    if match.get("affected_files"):
        reasons.append(f"Historical record references affected files: {', '.join(match['affected_files'][:3])}")
    if match.get("component"):
        reasons.append(f"Same/related component: {match['component']}")
    if not reasons:
        reasons.append("Returned by hybrid retrieval; inspect snippet and source for confirmation.")
    return reasons


@router.post("/duplicates/check")
def check_duplicates(payload: dict) -> dict:
    """Check a bug report for likely duplicates/similar historical issues.

    Input: {title, description, stack_trace?, top_k?, sources?, project_id?}
    Returns ranked candidates with explainable reasons and a duplicate-likelihood label.
    """
    title = str(payload.get("title") or "").strip()
    description = str(payload.get("description") or "").strip()
    stack_trace = str(payload.get("stack_trace") or "").strip()
    if not title and not description:
        return {
            "query": "",
            "candidates": [],
            "duplicate_likely": False,
            "likelihood": "none",
            "message": "Provide title or description to check for duplicates.",
        }

    query = "\n".join([p for p in [title, description, stack_trace] if p])
    top_k = int(payload.get("top_k") or 5)
    top_k = max(1, min(top_k, 20))
    req = SearchRequest(
        query=query[:10000],
        top_k=top_k,
        sources=payload.get("sources"),
        project_id=payload.get("project_id"),
    )
    try:
        resp = run_search(req)
    except BugLensError as exc:
        # Degrade gracefully: duplicate check cannot use historical index, but return an honest result.
        return {
            "query": title or query[:120],
            "duplicate_likely": False,
            "likelihood": "unknown",
            "top_score": None,
            "candidates": [],
            "retrieval_methods": [],
            "sources_searched": [],
            "sources_unavailable": {"index": str(exc)},
            "generated_at": None,
            "notes": [
                "Historical index unavailable; duplicate check could not run semantic/keyword retrieval.",
                "This is not evidence that no duplicate exists.",
            ],
        }
    results = [r.model_dump(mode="json") for r in resp.results]
    candidates = []
    for r in results:
        likelihood = _likelihood(float(r.get("score", 0) or 0))
        candidates.append({
            **r,
            "duplicate_likelihood": likelihood,
            "reasons": _explain(r),
            "human_action_required": "Confirm or reject this candidate. Similarity is not proof of duplication.",
        })
    top = candidates[0] if candidates else None
    overall = top["duplicate_likelihood"] if top else "none"
    return {
        "query": title or query[:120],
        "duplicate_likely": overall in {"high", "medium"},
        "likelihood": overall,
        "top_score": top.get("score") if top else None,
        "candidates": candidates,
        "retrieval_methods": resp.retrieval_methods,
        "sources_searched": resp.sources_searched,
        "sources_unavailable": resp.sources_unavailable,
        "generated_at": resp.generated_at.isoformat(),
        "notes": [
            "Duplicate likelihood is based on hybrid retrieval similarity signals, not a definitive duplicate decision.",
            "Human review is required before marking an issue as duplicate.",
        ],
    }


class DuplicateDecisionRequest(BaseModel):
    investigation_id: str | None = None
    candidate_record_id: str
    candidate_title: str | None = None
    decision: str
    reviewer: str | None = None
    notes: str | None = None


@router.get("/duplicates/decisions")
def list_duplicate_decisions(investigation_id: str | None = None) -> dict:
    return {"items": duplicate_service.list_decisions(investigation_id=investigation_id)}


@router.post("/duplicates/decisions")
def create_duplicate_decision(payload: DuplicateDecisionRequest) -> dict:
    try:
        item = duplicate_service.record_decision(payload.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"item": item}
