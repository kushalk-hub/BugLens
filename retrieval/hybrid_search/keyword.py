"""Keyword search via PostgreSQL full-text search (``tsvector``)."""

from __future__ import annotations

import psycopg


def search_keyword(
    conn: psycopg.Connection, query: str, top_k: int = 10
) -> list[tuple[str, float]]:
    """Return ``[(document_id, score)]`` ranked by ``ts_rank`` (descending).

    Scores are normalised to ``[0, 1]`` by the top score so they are comparable
    across queries. An empty query or no matches yields ``[]``.
    """

    if not query or not query.strip():
        return []
    rows = conn.execute(
        """
        SELECT id::text, ts_rank(tsv, plainto_tsquery('english', %s)) AS rank
        FROM indexed_documents
        WHERE tsv @@ plainto_tsquery('english', %s)
        ORDER BY rank DESC
        LIMIT %s
        """,
        (query, query, top_k),
    ).fetchall()
    if not rows:
        return []
    top = max(float(row[1]) for row in rows) or 1.0
    return [(row[0], float(row[1]) / top) for row in rows]
