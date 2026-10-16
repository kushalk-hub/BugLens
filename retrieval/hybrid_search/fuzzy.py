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
from retrieval.hybrid_search.filters import source_filter_clause


def search_fuzzy(
    conn: psycopg.Connection,
    query: str,
    top_k: int = 10,
    sources: Iterable[str] | None = None,
    min_similarity: float | None = None,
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
    filter_sql, filter_params = source_filter_clause(list(sources) if sources else None)
    rows = conn.execute(
        f"""
        SELECT id::text,
               GREATEST(
                   similarity(title, %s),
                   similarity(left(body, 2000), %s)
               ) AS sim
        FROM indexed_documents
        WHERE GREATEST(
                  similarity(title, %s),
                  similarity(left(body, 2000), %s)
              ) >= %s
          AND indexing_status <> 'DELETED'{filter_sql}
        ORDER BY sim DESC
        LIMIT %s
        """,
        [query, query, query, query, floor, *filter_params, top_k],
    ).fetchall()
    return [(row[0], float(row[1])) for row in rows]
