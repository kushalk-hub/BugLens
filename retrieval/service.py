"""High-level retrieval service used by the backend and other modules.

``match_new_bug`` answers the project's core question: given a *new* bug report
(title / description / steps / stack trace), find historical RCA, Jira,
Confluence, issue and PR records — including their comments and previous fixes —
that may describe the same underlying problem.

The result is ranked evidence, never a verdict: similarity is not proof of a
shared root cause.
"""

from __future__ import annotations

from shared.api_contracts.models import HistoryMatch


def build_query(
    title: str | None = None,
    description: str | None = None,
    repro_steps: str | None = None,
    stack_trace: str | None = None,
) -> str:
    """Combine the free-text fields of a bug report into one retrieval query."""

    parts = [title, description, repro_steps, stack_trace]
    return "\n".join(part.strip() for part in parts if part and part.strip())


def match_new_bug(
    title: str | None = None,
    description: str | None = None,
    *,
    repro_steps: str | None = None,
    stack_trace: str | None = None,
    top_k: int | None = None,
    conn: object | None = None,
) -> list[HistoryMatch]:
    """Return ranked historical matches for a newly reported bug.

    Empty input returns ``[]`` without touching the database. ``top_k`` defaults
    to ``RETRIEVAL_TOP_K`` (resolved inside :func:`search_history`).
    """

    query = build_query(title, description, repro_steps, stack_trace)
    if not query:
        return []

    from retrieval.hybrid_search.search import search_history

    return search_history(query, top_k=top_k, conn=conn)
