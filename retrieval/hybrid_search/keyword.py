"""Keyword search via PostgreSQL full-text search (``tsvector``)."""

from __future__ import annotations

from collections.abc import Iterable

import psycopg

from retrieval.hybrid_search.filters import source_filter_clause


def search_keyword(
    conn: psycopg.Connection,
    query: str,
    top_k: int = 10,
    sources: Iterable[str] | None = None,
) -> list[tuple[str, float]]:
    """Return ``[(document_id, score)]`` ranked by ``ts_rank`` (descending).

    Scores are normalised to ``[0, 1]`` by the top score so they are comparable
    across queries. An empty query or no matches yields ``[]``.
    """

    if not query or not query.strip():
        return []
    filter_sql, filter_params = source_filter_clause(list(sources) if sources else None)
    rows = conn.execute(
        f"""
        SELECT id::text, ts_rank(tsv, plainto_tsquery('english', %s)) AS rank
        FROM indexed_documents
        WHERE tsv @@ plainto_tsquery('english', %s)
          AND indexing_status <> 'DELETED'{filter_sql}
        ORDER BY rank DESC
        LIMIT %s
        """,
        [query, query, *filter_params, top_k],
    ).fetchall()
    if not rows:
        return []
    top = max(float(row[1]) for row in rows) or 1.0
    return [(row[0], float(row[1]) / top) for row in rows]
