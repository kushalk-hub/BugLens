"""Root-cause evidence retrieval (§6).

A dedicated entry point for "what did we do the last time something like this
happened?" It runs the same hybrid pipeline as :mod:`search`, but:

* defaults the source filter to **RCA** and **Confluence** (the two sources that
  hold post-mortem material) instead of searching everything;
* can restrict results to documents that actually carry a structured
  ``root_cause`` / ``resolution``, so an RCA pass does not come back padded with
  Confluence pages that mention the incident but explain nothing.

Nothing here bypasses the pipeline: source availability, stage failures and the
reranker mode are still reported in the returned :class:`RetrievalOutcome`.
"""

from __future__ import annotations

from collections.abc import Iterable

import psycopg

from retrieval.hybrid_search.search import (
    RetrievalOutcome,
    search_history_detailed,
)
from shared.api_contracts.models import HistoryMatch

#: Sources that normally contain post-mortem material.
RCA_SOURCES: tuple[str, ...] = ("RCA", "CONFLUENCE")

#: How many extra candidates to ask for when filtering to structured RCA docs.
_STRUCTURAL_OVERFETCH = 3


def has_structured_root_cause(match: HistoryMatch) -> bool:
    """True when the match explains what went wrong or how it was fixed."""

    return bool((match.root_cause or "").strip() or (match.resolution or "").strip())


def select_structured(
    matches: Iterable[HistoryMatch], *, structured_only: bool
) -> list[HistoryMatch]:
    """Apply the structured-RCA filter (pure, so it is easy to test)."""

    if not structured_only:
        return list(matches)
    return [match for match in matches if has_structured_root_cause(match)]


def search_root_causes_detailed(
    query: str,
    top_k: int | None = None,
    conn: psycopg.Connection | None = None,
    *,
    sources: Iterable[str] | None = None,
    structured_only: bool = False,
    investigation_id: str | None = None,
) -> RetrievalOutcome:
    """Retrieve root-cause evidence for a bug query, with full diagnostics.

    Args:
        query: bug title + description.
        top_k: maximum results (before the ``structured_only`` trim).
        conn: reuse an existing connection.
        sources: override the default :data:`RCA_SOURCES` filter.
        structured_only: keep only matches that carry a root cause or resolution.
        investigation_id: persist ``source_references`` for this investigation.
    """

    requested = list(sources) if sources is not None else list(RCA_SOURCES)
    fetch = top_k
    if fetch is not None and structured_only:
        fetch = fetch * _STRUCTURAL_OVERFETCH

    outcome = search_history_detailed(
        query, fetch, conn, investigation_id=investigation_id, sources=requested
    )
    if structured_only:
        outcome.matches = select_structured(outcome.matches, structured_only=True)
        if top_k is not None:
            outcome.matches = outcome.matches[:top_k]
    return outcome


def search_root_causes(
    query: str,
    top_k: int | None = None,
    conn: psycopg.Connection | None = None,
    *,
    sources: Iterable[str] | None = None,
    structured_only: bool = False,
) -> list[HistoryMatch]:
    """Matches-only view of :func:`search_root_causes_detailed`."""

    return search_root_causes_detailed(
        query, top_k, conn, sources=sources, structured_only=structured_only
    ).matches


__all__ = [
    "RCA_SOURCES",
    "has_structured_root_cause",
    "search_root_causes",
    "search_root_causes_detailed",
    "select_structured",
]
