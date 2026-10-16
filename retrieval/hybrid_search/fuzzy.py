"""Fuzzy search via PostgreSQL ``pg_trgm`` trigram similarity.

Catches slightly different error text or naming that exact keyword search
misses. Scores are the raw trigram similarity in ``[0, 1]`` (an absolute
measure), filtered by a small floor so unrelated queries return nothing.
"""

from __future__ import annotations

from collections.abc import Iterable

import psycopg

from retrieval.hybrid_search.filters import source_filter_clause

MIN_SIMILARITY = 0.05


def search_fuzzy(
    conn: psycopg.Connection,
    query: str,
    top_k: int = 10,
    sources: Iterable[str] | None = None,
) -> list[tuple[str, float]]:
    """Return ``[(document_id, similarity)]`` by trigram similarity (descending)."""

    if not query or not query.strip():
        return []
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
        [query, query, query, query, MIN_SIMILARITY, *filter_params, top_k],
    ).fetchall()
    return [(row[0], float(row[1])) for row in rows]
