"""LangGraph-orchestrated investigation workflow.

This is the main AI investigation workflow. It uses a real LangGraph StateGraph to
coordinate investigation stages. Nodes reuse existing BugLens services/functions where
possible and degrade gracefully when evidence is unavailable.
"""
from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from ai.workflows import investigation_graph as heuristic_graph
from shared.api_contracts.models import InvestigationPlan


class InvestigationState(TypedDict, total=False):
    investigation_id: str
    project_id: str | None
    title: str
    description: str
    repro_steps: str | None
    stack_trace: str | None
    history_matches: list[dict[str, Any]]
    retrieval_diagnostics: dict[str, Any] | None
    code_locations: list[dict[str, Any]]
    observability: dict[str, Any]
    duplicate_candidates: list[dict[str, Any]]
    facts: list[str]
    hypotheses: list[dict[str, Any]]
    unknowns: list[str]
    fix_recommendations: list[str]
    plan: dict[str, Any]
    node_trace: list[dict[str, Any]]
    errors: list[str]


def _trace(state: InvestigationState, node: str, status: str, detail: str = "") -> list[dict[str, Any]]:
    trace = list(state.get("node_trace") or [])
    trace.append({"node": node, "status": status, "detail": detail})
    return trace


def understand_bug(state: InvestigationState) -> InvestigationState:
    title = (state.get("title") or "").strip()
    desc = (state.get("description") or "").strip()
    stack = (state.get("stack_trace") or "").strip()
    facts = list(state.get("facts") or [])
    if title:
        facts.append(f"Reported issue: {title}")
    if stack:
        first = stack.splitlines()[0][:300]
        facts.append(f"Observed error/trace signal: {first}")
    if desc:
        facts.append("Bug description provided by reporter.")
    unknowns = list(state.get("unknowns") or [])
    if not stack:
        unknowns.append("No stack trace provided.")
    if not state.get("repro_steps"):
        unknowns.append("No reproduction steps provided.")
    return {**state, "facts": facts, "unknowns": unknowns, "node_trace": _trace(state, "understand_bug", "ok")}


def retrieve_history(state: InvestigationState) -> InvestigationState:
    # History matches are pre-fetched by the service (real retrieval module) when available.
    matches = list(state.get("history_matches") or [])
    facts = list(state.get("facts") or [])
    unknowns = list(state.get("unknowns") or [])
    if matches:
        facts.append(f"Retrieved {len(matches)} historical candidate match(es) from indexed sources.")
    else:
        unknowns.append("No historical matches were available (index unavailable or no match).")
    return {**state, "facts": facts, "unknowns": unknowns, "node_trace": _trace(state, "retrieve_history", "ok", f"matches={len(matches)}")}


def detect_duplicates(state: InvestigationState) -> InvestigationState:
    matches = list(state.get("history_matches") or [])
    candidates = []
    for m in matches[:5]:
        score = float(m.get("score", 0) or 0)
        likelihood = "high" if score >= 0.75 else "medium" if score >= 0.45 else "low"
        candidates.append({
            "record_id": m.get("record_id"),
            "title": m.get("title"),
            "score": score,
            "likelihood": likelihood,
            "reason": "Hybrid retrieval similarity (semantic/keyword/fuzzy fusion score). Human confirmation required.",
        })
    facts = list(state.get("facts") or [])
    if candidates:
        facts.append(f"Duplicate detection produced {len(candidates)} candidate(s); top likelihood={candidates[0]['likelihood']}.")
    return {**state, "duplicate_candidates": candidates, "facts": facts, "node_trace": _trace(state, "detect_duplicates", "ok", f"candidates={len(candidates)}")}


def localize_code(state: InvestigationState) -> InvestigationState:
    locations = list(state.get("code_locations") or [])
    facts = list(state.get("facts") or [])
    unknowns = list(state.get("unknowns") or [])
    if locations:
        facts.append(f"Code localization identified {len(locations)} candidate location(s).")
    else:
        unknowns.append("No code locations were localized (no repo mapping or localizer produced no match).")
    return {**state, "facts": facts, "unknowns": unknowns, "node_trace": _trace(state, "localize_code", "ok", f"locations={len(locations)}")}


def analyze_observability(state: InvestigationState) -> InvestigationState:
    obs = state.get("observability") or {"mode": "not_configured"}
    facts = list(state.get("facts") or [])
    mode = obs.get("mode", "not_configured")
    if mode == "simulated":
        facts.append("Observability evidence was generated in explicit simulation mode (no live Prometheus/Loki configured).")
    elif mode == "live":
        facts.append("Live observability evidence was queried from configured services.")
    else:
        facts.append("Observability integration not configured; no live metrics/logs evidence.")
    return {**state, "observability": obs, "facts": facts, "node_trace": _trace(state, "analyze_observability", "ok", f"mode={mode}")}


def generate_rca_fix(state: InvestigationState) -> InvestigationState:
    # Use existing deterministic planner to produce grounded hypotheses/steps.
    plan: InvestigationPlan = heuristic_graph.heuristic_plan(
        title=state.get("title") or "",
        description=state.get("description") or "",
        repro_steps=state.get("repro_steps"),
        stack_trace=state.get("stack_trace"),
        history_matches=[],  # matches already summarized in facts; keep planner stable
        code_locations=[],
    )
    facts = list(state.get("facts") or [])
    hypotheses = [h.model_dump(mode="json") for h in plan.hypotheses]
    fix_recommendations = [s.action for s in plan.suggested_steps if "fix" in s.action.lower() or "verify" in s.action.lower() or "inspect" in s.action.lower()]
    if not fix_recommendations:
        fix_recommendations = [
            "Inspect the top localized code location and the matching historical fix.",
            "Add/execute a failing regression test before applying a fix.",
            "Apply the smallest safe fix and rerun targeted tests.",
        ]
    return {
        **state,
        "facts": facts,
        "hypotheses": hypotheses,
        "fix_recommendations": fix_recommendations[:5],
        "plan": plan.model_dump(mode="json"),
        "node_trace": _trace(state, "generate_rca_fix", "ok", f"hypotheses={len(hypotheses)}"),
    }


def build_report(state: InvestigationState) -> InvestigationState:
    unknowns = list(state.get("unknowns") or [])
    unknowns.append("Root cause remains a hypothesis until reproduced and verified with tests.")
    return {**state, "unknowns": unknowns, "node_trace": _trace(state, "build_report", "ok")}


def build_investigation_graph():
    g = StateGraph(InvestigationState)
    g.add_node("understand_bug", understand_bug)
    g.add_node("retrieve_history", retrieve_history)
    g.add_node("detect_duplicates", detect_duplicates)
    g.add_node("localize_code", localize_code)
    g.add_node("analyze_observability", analyze_observability)
    g.add_node("generate_rca_fix", generate_rca_fix)
    g.add_node("build_report", build_report)
    g.set_entry_point("understand_bug")
    g.add_edge("understand_bug", "retrieve_history")
    g.add_edge("retrieve_history", "detect_duplicates")
    g.add_edge("detect_duplicates", "localize_code")
    g.add_edge("localize_code", "analyze_observability")
    g.add_edge("analyze_observability", "generate_rca_fix")
    g.add_edge("generate_rca_fix", "build_report")
    g.add_edge("build_report", END)
    return g.compile()


_GRAPH = None


def run_langgraph_investigation(state: InvestigationState) -> InvestigationState:
    global _GRAPH
    if _GRAPH is None:
        _GRAPH = build_investigation_graph()
    return _GRAPH.invoke(state)
