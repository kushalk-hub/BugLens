"""Evidence adapters: history retrieval and (optional) code localization.

Both integrations degrade gracefully: when a subsystem is unavailable the
investigation continues with no evidence rather than failing the request.

``search_evidence`` is the seam tests stub; it returns matches *and* the
retrieval diagnostics that explain how they were produced. ``search_history``
remains as the simpler matches-only view.
"""

from __future__ import annotations

import logging
from typing import Any

from shared.api_contracts.models import (
    CodeLocation,
    HistoryMatch,
    InvestigationCreateRequest,
    RetrievalDiagnostics,
)

logger = logging.getLogger(__name__)


def build_query(request: InvestigationCreateRequest) -> str:
    """Combine the free-text fields of a report into one retrieval query."""

    parts = [
        request.title,
        request.description,
        request.repro_steps or "",
        request.stack_trace or "",
    ]
    return "\n".join(part for part in parts if part).strip()


def _diagnostics(outcome: Any) -> RetrievalDiagnostics:
    """Project a ``RetrievalOutcome`` onto the persisted contract."""

    return RetrievalDiagnostics(
        retrieval_methods=list(outcome.retrieval_methods),
        reranker=outcome.reranker,
        embedding_backend=outcome.embedding_backend,
        sources_requested=outcome.sources_requested,
        sources_searched=list(outcome.sources_searched),
        sources_unavailable=dict(outcome.sources_unavailable),
        failures=list(outcome.failures),
        fused_candidates=outcome.fused_candidates,
        returned=len(outcome.matches),
        ok=outcome.ok,
    )


def search_evidence(
    query: str, sources: list[str] | None = None, project_id: str | None = None
) -> tuple[list[HistoryMatch], RetrievalDiagnostics]:
    """Run the hybrid pipeline for ``query`` and report how it went."""

    from retrieval.hybrid_search.search import search_history_detailed as _search

    outcome = _search(query, sources=sources, project_id=project_id)
    return list(outcome.matches), _diagnostics(outcome)


def search_history(query: str, sources: list[str] | None = None) -> list[HistoryMatch]:
    """Matches-only view of :func:`search_evidence` (thin seam for testing)."""

    return search_evidence(query, sources)[0]


def retrieve_evidence(
    request: InvestigationCreateRequest,
) -> tuple[list[HistoryMatch], RetrievalDiagnostics]:
    """Retrieve evidence for a bug report, honouring any requested source filter."""

    query = build_query(request)
    if not query:
        return [], RetrievalDiagnostics()
    try:
        return search_evidence(
            query,
            list(request.sources) if request.sources else None,
            project_id=request.project_id,
        )
    except Exception:
        logger.exception("History retrieval failed; continuing without matches.")
        return [], RetrievalDiagnostics(
            ok=False,
            failures=["retrieval: the search index could not be reached"],
        )


def retrieve_history_matches(request: InvestigationCreateRequest) -> list[HistoryMatch]:
    """Matches-only view of :func:`retrieve_evidence`."""

    return retrieve_evidence(request)[0]


def localize(
    request: InvestigationCreateRequest, matches: list[HistoryMatch]
) -> list[CodeLocation]:
    """Ask code intelligence for candidate locations, if it is available."""

    try:
        from code_intelligence.localization import localize as _localize
    except Exception:
        return []
    try:
        return list(_localize(request, matches))
    except Exception:
        logger.exception("Code localization failed; continuing without locations.")
        return []
