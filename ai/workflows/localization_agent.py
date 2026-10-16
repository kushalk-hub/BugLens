"""Localization agent wrapper: LangGraph graph when available, heuristic fallback otherwise.

The agent ranks repository symbols against a bug report by chaining the three
Task-3 tools (``build_graph_tool`` -> ``query_symbols_tool`` ->
``rank_candidates_tool``). When ``langgraph`` is importable the chain runs as a
compiled three-node ``StateGraph``; otherwise the identical heuristic path calls
the same tools directly. A missing ``langgraph`` dependency never raises.

Bug-report text is untrusted data: it is matched as plain text (regex or
substring, with substring fallback) and ranked by term overlap. It is never
executed, and history ``affected_files`` are ranking hints only, labelled as
such by the scorer, never proof.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import TypedDict

from code_intelligence.graph.models import RepoGraph
from code_intelligence.graph.tools import (
    build_graph_tool,
    query_symbols_tool,
    rank_candidates_tool,
)
from shared.api_contracts.models import (
    CodeLocation,
    HistoryMatch,
    InvestigationCreateRequest,
)


class _AgentState(TypedDict, total=False):
    """Graph state: bug text plus the non-serializable RepoGraph between nodes."""

    bug_title: str
    bug_description: str
    repo_path: str
    history_files: list[str] | None
    graph: RepoGraph
    queried: list[CodeLocation]
    result: list[CodeLocation]


def _resolve_repo_path(repo_path: str | Path | None) -> str:
    """Use ``repo_path`` or fall back to ``SAMPLE_REPO_PATH`` (else the cwd)."""
    if repo_path is None:
        return os.environ.get("SAMPLE_REPO_PATH", ".")
    return str(repo_path)


def _history_files(history: list[HistoryMatch] | None) -> list[str]:
    """Flatten history ``affected_files`` into plain ranking-hint paths."""
    return [path for match in history or [] for path in match.affected_files]


def _build_node(state: _AgentState) -> dict:
    return {"graph": build_graph_tool(state["repo_path"])}


def _query_node(state: _AgentState) -> dict:
    """Exercise the symbol-query tool; informational only, ranking is unchanged."""
    return {"queried": query_symbols_tool(state["graph"], state["bug_title"], top_k=5)}


def _rank_node(state: _AgentState) -> dict:
    return {
        "result": rank_candidates_tool(
            state["bug_title"],
            state["bug_description"],
            state["graph"],
            state.get("history_files"),
        )
    }


def _langgraph_path(
    bug: InvestigationCreateRequest, repo_path: str, history_files: list[str] | None
) -> list[CodeLocation] | None:
    """Run the 3-node LangGraph agent; ``None`` when ``langgraph`` is unavailable."""
    try:
        from langgraph.graph import END, START, StateGraph
        from langgraph.prebuilt import ToolNode
    except ImportError:
        return None
    # Reference the probe import: the fixed build -> query -> rank sequence calls the
    # Task-3 tools directly because the RepoGraph passed between nodes is a live
    # Python object, not JSON-serializable tool-call arguments, so there is no LLM
    # router for a ToolNode message loop to serve. Availability, not message
    # passing, is what the ToolNode import gates.
    _tool_node_probe: object = ToolNode
    assert _tool_node_probe is not None
    workflow = StateGraph(_AgentState)
    workflow.add_node("build", _build_node)
    workflow.add_node("query", _query_node)
    workflow.add_node("rank", _rank_node)
    workflow.add_edge(START, "build")
    workflow.add_edge("build", "query")
    workflow.add_edge("query", "rank")
    workflow.add_edge("rank", END)
    try:
        out = workflow.compile().invoke(
            {
                "bug_title": bug.title,
                "bug_description": bug.description,
                "repo_path": repo_path,
                "history_files": history_files,
            }
        )
    except (ValueError, OSError):
        return []
    return list(out.get("result") or [])


def _heuristic_path(
    bug: InvestigationCreateRequest, repo_path: str, history_files: list[str] | None
) -> list[CodeLocation]:
    """Identical ranking without LangGraph: rank the built graph directly."""
    try:
        graph = build_graph_tool(repo_path)
    except (ValueError, OSError):
        return []
    try:
        return rank_candidates_tool(bug.title, bug.description, graph, history_files) or []
    except (ValueError, OSError):
        return []


def run_localization_agent(
    bug: InvestigationCreateRequest,
    repo_path: str | Path | None = None,
    history: list[HistoryMatch] | None = None,
) -> list[CodeLocation]:
    """Rank repo symbols for ``bug`` via the LangGraph agent or heuristic fallback.

    Args:
        bug: the defect report (treated as untrusted data, never executed).
        repo_path: directory to index; defaults to ``SAMPLE_REPO_PATH`` env.
        history: prior matches; their ``affected_files`` are hints, not proof.

    Returns:
        ranked ``CodeLocation`` candidates, or ``[]`` when the path is invalid
        or nothing reaches the overlap threshold. Never raises for a missing
        ``langgraph`` dependency or a nonexistent path.
    """
    resolved = _resolve_repo_path(repo_path)
    # Normalize once so both paths receive the identical value (empty -> None);
    # parity by construction, not by the scorer treating [] and None alike.
    files = _history_files(history) or None
    ranked = _langgraph_path(bug, resolved, files)
    if ranked is not None:
        return ranked
    return _heuristic_path(bug, resolved, files)
