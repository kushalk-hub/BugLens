"""Evidence adapters: history retrieval and (optional) code localization.

Both integrations degrade gracefully: when a subsystem is unavailable the
investigation continues with no evidence rather than failing the request.
"""

from __future__ import annotations

import logging

from shared.api_contracts.models import CodeLocation, HistoryMatch, InvestigationCreateRequest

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


def search_history(query: str) -> list[HistoryMatch]:
    """Run the retrieval pipeline for ``query`` (thin seam for testing)."""

    from retrieval.hybrid_search.search import search_history as _search

    return list(_search(query))


def retrieve_history_matches(request: InvestigationCreateRequest) -> list[HistoryMatch]:
    query = build_query(request)
    if not query:
        return []
    try:
        return search_history(query)
    except Exception:
        logger.exception("History retrieval failed; continuing without matches.")
        return []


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
