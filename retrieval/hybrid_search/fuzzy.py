"""Fuzzy search via PostgreSQL ``pg_trgm`` trigram similarity.

Catches slightly different error text or naming that exact keyword search
misses. Scores are the raw trigram similarity in ``[0, 1]`` (an absolute
measure), filtered by a floor so unrelated queries return nothing.

Unlike the vector cosine score, trigram similarity is calibrated well enough to
be gated absolutely on this corpus: labelled duplicates score >= ~0.32 while
unrelated documents stay <= ~0.27, so the default floor (0.28) removes the long
tail of noise instead of letting it fill the candidate list.
"""

from __future__ import annotations

from collections.abc import Iterable

import psycopg

from retrieval.config import get_settings
from retrieval.hybrid_search.filters import DocumentFilters


def search_fuzzy(
    conn: psycopg.Connection,
    query: str,
    top_k: int = 10,
    sources: Iterable[str] | None = None,
    min_similarity: float | None = None,
    filters: DocumentFilters | None = None,
) -> list[tuple[str, float]]:
    """Return ``[(document_id, similarity)]`` by trigram similarity (descending).

    ``min_similarity`` overrides ``RETRIEVAL_MIN_FUZZY_SIMILARITY`` (used by
    tests to pin the floor explicitly).
    """

    if not query or not query.strip():
        return []
    floor = (
        get_settings().retrieval_min_fuzzy_similarity
        if min_similarity is None
        else min_similarity
    )
    active = filters if filters is not None else DocumentFilters.build(sources=sources)
    if sources is not None:
        active = active.with_sources(sources)
    filter_sql, filter_params = active.clause()
    # The floor is applied as an OR of two indexable tests instead of one
    # GREATEST(...) test. Both forms select the same rows, but GREATEST(a, b)
    # >= floor can never use a trigram index, so PostgreSQL had to score the
    # trigrams of every indexed document on every query. The OR form is
    # answered by the title and body prefix trigram indexes.
    #
    # The floor is written as a literal on purpose: a trigram index can only
    # be used when the threshold is known at plan time, so a bind parameter
    # would silently fall back to a sequential scan.
    threshold = f"{float(floor):.6f}"
    rows = conn.execute(
        f"""
        SELECT id::text,
               GREATEST(
                   similarity(title, %s),
                   similarity(left(body, 2000), %s)
               ) AS sim
        FROM indexed_documents
        WHERE (
                  similarity(title, %s) >= {threshold}
                  OR similarity(left(body, 2000), %s) >= {threshold}
              )
          AND indexing_status <> 'DELETED'{filter_sql}
        ORDER BY sim DESC
        LIMIT %s
        """,
        [
            query,
            query,
            query,
            query,
            *filter_params,
            top_k,
        ],
    ).fetchall()
    return [(row[0], float(row[1])) for row in rows]
