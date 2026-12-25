"""Transparent, deterministic release-risk assessment.

The score is rule-based and explainable. It is NOT a statistical/probabilistic prediction.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from backend.app.repositories.investigation_repository import InvestigationRepository
from shared.enums.status import InvestigationStatus, TestOutcome, VerificationStatus


def _clamp(v: float) -> float:
    return max(0.0, min(100.0, round(v, 1)))


def compute_investigation_risk(record: dict[str, Any]) -> dict[str, Any]:
    """Compute risk for one investigation record dict (from metrics/listing shape)."""
    score = 10.0
    factors: list[dict[str, Any]] = []

    status = str(record.get("status", "")).upper()
    verification = str(record.get("verification_status", "") or "").upper()

    if status in {InvestigationStatus.FAILED.value, "FAILED"}:
        score += 35
        factors.append({"factor": "investigation_failed", "weight": 35, "evidence": "Investigation ended in FAILED state."})
    elif status in {InvestigationStatus.RUNNING.value, InvestigationStatus.PENDING.value, "RUNNING", "PENDING"}:
        score += 15
        factors.append({"factor": "investigation_incomplete", "weight": 15, "evidence": f"Investigation is still {status.lower()}."})
    else:
        factors.append({"factor": "investigation_complete", "weight": 0, "evidence": "Investigation reached a terminal state."})

    if verification in {VerificationStatus.BLOCKED.value, "BLOCKED"}:
        score += 20
        factors.append({"factor": "verification_blocked", "weight": 20, "evidence": "Verification is blocked; no passing evidence."})
    elif verification in {VerificationStatus.NOT_VERIFIED.value, "NOT_VERIFIED", "REGRESSED"}:
        score += 25
        factors.append({"factor": "not_verified", "weight": 25, "evidence": "Verification did not confirm a fix (not verified/regressed)."})
    elif verification in {VerificationStatus.NEEDS_REVIEW.value, "NEEDS_REVIEW"}:
        score += 10
        factors.append({"factor": "needs_review", "weight": 10, "evidence": "Verification requires human review."})
    elif verification in {VerificationStatus.VERIFIED.value, "VERIFIED"}:
        score -= 15
        factors.append({"factor": "verified", "weight": -15, "evidence": "Verification passed with evidence."})
    else:
        score += 10
        factors.append({"factor": "verification_unknown", "weight": 10, "evidence": "No verification verdict recorded."})

    # Test outcome signals (if present)
    for tr in record.get("test_runs", []) or []:
        outcome = str(tr.get("outcome", "")).upper()
        if outcome in {TestOutcome.FAILED.value, "FAILED"}:
            score += 10
            factors.append({"factor": "failing_test", "weight": 10, "evidence": f"Test run {tr.get('id','?')} failed."})
            break
        if outcome in {"ERROR", TestOutcome.INCONCLUSIVE.value, "INCONCLUSIVE"}:
            score += 8
            factors.append({"factor": "test_inconclusive", "weight": 8, "evidence": f"Test run {tr.get('id','?')} was inconclusive/error."})
            break

    # Limitations increase uncertainty
    limitations = record.get("limitations") or []
    if len(limitations) >= 3:
        score += 5
        factors.append({"factor": "high_uncertainty", "weight": 5, "evidence": f"{len(limitations)} limitations recorded; evidence is incomplete."})

    score = _clamp(score)
    if score >= 70:
        category = "high"
    elif score >= 40:
        category = "medium"
    else:
        category = "low"

    recommendations = []
    if category == "high":
        recommendations.append("Block release until verification passes and regressions are resolved.")
        recommendations.append("Review affected components and run targeted regression tests.")
    elif category == "medium":
        recommendations.append("Require human review and passing verification before release.")
        recommendations.append("Monitor observability signals for related errors after deploy.")
    else:
        recommendations.append("Proceed with normal review; keep verification evidence attached.")

    return {
        "score": score,
        "category": category,
        "method": "deterministic_rule_based_v1",
        "factors": factors,
        "recommendations": recommendations,
        "disclaimer": "This score is a transparent rule-based heuristic derived from recorded investigation evidence. It is not a statistical probability of failure.",
    }


def compute_project_risk(records: list[dict[str, Any]], project_id: str | None = None) -> dict[str, Any]:
    now = _now()
    per = []
    for r in records:
        per.append({
            "investigation_id": r.get("id"),
            "title": r.get("title"),
            "status": r.get("status"),
            "verification_status": r.get("verification_status"),
            **compute_investigation_risk(r),
        })
    # project score: weighted toward worst cases but reflects distribution
    if per:
        scores = [p["score"] for p in per]
        # 70% max + 30% average to emphasize high-risk items
        project_score = _clamp(max(scores) * 0.7 + (sum(scores) / len(scores)) * 0.3)
    else:
        project_score = 0.0
        scores = []

    if project_score >= 70:
        category = "high"
    elif project_score >= 40:
        category = "medium"
    else:
        category = "low"

    high_risk = [p for p in per if p["category"] == "high"]
    return {
        "project_id": project_id,
        "score": project_score,
        "category": category,
        "method": "deterministic_rule_based_v1",
        "investigation_count": len(per),
        "high_risk_count": len(high_risk),
        "high_risk_investigations": [{"investigation_id": p["investigation_id"], "title": p.get("title"), "score": p["score"]} for p in high_risk[:10]],
        "investigations": per,
        "generated_at": now.isoformat(),
        "disclaimer": "This score is a transparent rule-based heuristic derived from recorded investigation evidence. It is not a statistical probability of failure.",
    }


def _now():
    return datetime.now(UTC)
