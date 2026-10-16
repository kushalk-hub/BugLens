"""Source-aware SQL filter fragment shared by every retriever.

Source identity must survive *every* stage of the pipeline, so filtering
happens in the database (cheapest place) rather than after fusion — and an
empty result for a filtered source is therefore meaningful, not an accident of
post-filtering.
"""

from __future__ import annotations

from collections.abc import Iterable

SUPPORTED_SOURCES = (
    "MANUAL",
    "JIRA",
    "GITHUB_ISSUE",
    "GITHUB_PR",
    "CONFLUENCE",
    "RCA",
)


def normalize_sources(sources: Iterable[str] | None) -> list[str] | None:
    """Upper-case, de-duplicate and drop unknown source names.

    Returns ``None`` when no filter applies (i.e. "search everything").
    """

    if sources is None:
        return None
    cleaned: list[str] = []
    for source in sources:
        name = str(source).strip().upper()
        if not name or name in cleaned:
            continue
        if name in SUPPORTED_SOURCES:
            cleaned.append(name)
    return cleaned or None


def source_filter_clause(sources: list[str] | None) -> tuple[str, list[list[str]]]:
    """Return ``(sql_fragment, params)`` for an optional ``source_type`` filter.

    The fragment is ``''`` when no filter applies, so callers can interpolate it
    unconditionally into a ``WHERE``-less or already-filtered statement.
    """

    if not sources:
        return "", []
    return " AND source_type = ANY(%s::text[])", [list(sources)]
