"""Agent-callable Graphify tools (stdlib only, no LangGraph, no LLM, no network).

Thin wrappers over the repo-graph builder (Task 1) and the deterministic
localizer (Task 2) with plain function signatures, so the ``ai/`` layer can
adapt them into LangGraph ``Tool`` bodies in Task 4.
"""

from __future__ import annotations

import re

from code_intelligence.graph.builder import build_repo_graph
from code_intelligence.graph.models import RepoGraph
from code_intelligence.symbols.localize import localize
from code_intelligence.symbols.model import Symbol
from shared.api_contracts.models import (
    CodeLocation,
    HistoryMatch,
    InvestigationCreateRequest,
)


def build_graph_tool(repo_path: str) -> RepoGraph:
    """Index the ``*.py`` files under ``repo_path`` into a ``RepoGraph`` for later use.

    Args: ``repo_path`` is a path relative to the working directory (must stay inside it).
    Returns: the built ``RepoGraph``. Raises ``ValueError`` for paths escaping the root or
    non-directories; malformed or oversize files are skipped and counted, never fatal.
    """
    return build_repo_graph(repo_path)


def query_symbols_tool(graph: RepoGraph, query: str, top_k: int = 5) -> list[CodeLocation]:
    """Find up to ``top_k`` graph nodes whose symbol name or file path matches ``query``.

    Args: ``graph`` is a previously built ``RepoGraph``; ``query`` is a case-insensitive
    regular expression (falling back to a plain substring when it does not compile);
    ``top_k`` caps the hits. Returns: matching ``CodeLocation`` entries in graph order
    with ``reason`` set to ``"symbol match: <query>"`` (``[]`` when nothing matches).
    """
    if not query or top_k <= 0:
        return []
    try:
        pattern = re.compile(query, re.IGNORECASE)

        def _hit(target: str) -> bool:
            return pattern.search(target) is not None
    except re.error:
        needle = query.lower()

        def _hit(target: str) -> bool:
            return needle in target.lower()

    hits: list[CodeLocation] = []
    for node in graph.nodes:
        if not _hit(f"{node.symbol or ''} {node.file_path}"):
            continue
        hits.append(
            CodeLocation(
                file_path=node.file_path,
                symbol=node.symbol,
                start_line=node.start_line,
                end_line=node.end_line,
                reason=f"symbol match: {query}",
            )
        )
        if len(hits) >= top_k:
            break
    return hits


def rank_candidates_tool(
    bug_title: str,
    bug_description: str,
    graph: RepoGraph,
    history_files: list[str] | None = None,
) -> list[CodeLocation]:
    """Rank an already-built graph's symbols against a bug report, or return ``[]``.

    Args: ``bug_title`` and ``bug_description`` describe the defect; ``graph`` is a
    previously built ``RepoGraph`` scored directly (no re-indexing); ``history_files``
    optionally lists previously affected paths, used only as synthetic ranking hints
    labelled as such, never as proof. Returns: ranked ``CodeLocation`` candidates.
    """
    bug = InvestigationCreateRequest(title=bug_title, description=bug_description)
    history = [
        HistoryMatch(
            record_id=f"history-hint-{i}",
            title="history hint; not proof",
            affected_files=[path],
        )
        for i, path in enumerate(history_files or [])
    ]
    symbols = [
        Symbol(
            file_path=node.file_path,
            name=node.symbol,
            kind=node.kind,
            start_line=node.start_line,
            end_line=node.end_line,
        )
        for node in graph.nodes
        if node.kind in ("function", "class") and node.symbol
    ]
    return localize(bug, history=history, symbols=symbols)
