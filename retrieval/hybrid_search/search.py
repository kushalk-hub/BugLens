"""Hybrid history search.

The public entry point is :func:`search_history`, which runs semantic, keyword
and fuzzy searches, fuses their rankings with RRF, applies a minimum-score
threshold and returns ranked :class:`HistoryMatch` records with provenance.

An empty result is a valid, honest outcome — similarity is never presented as
proof of a shared root cause.
"""

from __future__ import annotations

import re

import psycopg

from retrieval.config import get_settings
from retrieval.db import connect, fetch_documents_by_ids, insert_source_reference
from retrieval.hybrid_search.fuzzy import search_fuzzy
from retrieval.hybrid_search.keyword import search_keyword
from retrieval.hybrid_search.rrf import normalize_scores, rrf
from retrieval.hybrid_search.semantic import search_semantic
from shared.api_contracts.models import HistoryMatch

_SNIPPET_CHARS = 240
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _snippet(body: str, query: str, width: int = _SNIPPET_CHARS) -> str:
    """Return a query-focused excerpt of ``body`` (or its start)."""

    collapsed = " ".join(body.split())
    if len(collapsed) <= width:
        return collapsed
    terms = set(_TOKEN_RE.findall(query.lower()))
    lowered = collapsed.lower()
    position = -1
    for term in terms:
        found = lowered.find(term)
        if found != -1 and (position == -1 or found < position):
            position = found
    if position == -1:
        return collapsed[:width].rstrip() + "…"
    start = max(0, position - width // 3)
    end = min(len(collapsed), start + width)
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(collapsed) else ""
    return f"{prefix}{collapsed[start:end].strip()}{suffix}"


def _rank_ids(results: list[list[tuple[str, float]]]) -> list[list[str]]:
    return [[doc_id for doc_id, _ in ranking] for ranking in results if ranking]


def search_history(
    query: str,
    top_k: int | None = None,
    conn: psycopg.Connection | None = None,
    *,
    investigation_id: str | None = None,
) -> list[HistoryMatch]:
    """Return ranked historical matches for a bug query.

    Args:
        query: bug title + description (free text).
        top_k: maximum results; defaults to ``RETRIEVAL_TOP_K``.
        conn: an existing connection; one is opened and closed if omitted.
        investigation_id: when given, persist ``source_references`` rows.
    """

    settings = get_settings()
    top_k = top_k or settings.retrieval_top_k
    if not query or not query.strip():
        return []

    owns_connection = conn is None
    active = conn if conn is not None else connect()
    try:
        rankings = _rank_ids(
            [
                search_semantic(active, query, top_k),
                search_keyword(active, query, top_k),
                search_fuzzy(active, query, top_k),
            ]
        )
        if not rankings:
            return []

        fused = rrf(rankings, k=settings.rrf_k)
        scored = normalize_scores(fused, num_lists=len(rankings), k=settings.rrf_k)
        ranked = sorted(scored.items(), key=lambda item: item[1], reverse=True)

        candidates = [
            (doc_id, score)
            for doc_id, score in ranked
            if score >= settings.retrieval_min_score
        ][:top_k]
        if not candidates:
            return []

        documents = fetch_documents_by_ids(active, [doc_id for doc_id, _ in candidates])

        matches: list[HistoryMatch] = []
        for doc_id, score in candidates:
            document = documents.get(doc_id)
            if document is None:
                continue
            snippet = _snippet(document.body, query)
            matches.append(
                HistoryMatch(
                    record_id=doc_id,
                    title=document.title,
                    source_url=document.source_url,
                    source_type=document.source_type,
                    score=round(score, 4),
                    snippet=snippet,
                    synthetic=document.synthetic,
                    affected_files=document.affected_files,
                )
            )
            if investigation_id is not None:
                insert_source_reference(
                    active,
                    investigation_id=investigation_id,
                    document_id=doc_id,
                    source_type=document.source_type,
                    external_id=document.external_id,
                    source_url=document.source_url,
                    snippet=snippet,
                    score=round(score, 4),
                )

        if investigation_id is not None and owns_connection:
            active.commit()
        return matches
    finally:
        if owns_connection:
            active.close()
