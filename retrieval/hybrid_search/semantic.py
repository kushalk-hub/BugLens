"""Semantic search.

Primary path: pgvector cosine distance over ``indexed_documents.embedding``
using the shared sentence-transformers model. Fallback: deterministic TF-IDF
over the same documents when embeddings are disabled or unavailable.
"""

from __future__ import annotations

import psycopg
from pgvector import Vector

from retrieval.config import get_settings
from retrieval.embeddings.embed import (
    embed_query,
    embeddings_enabled,
    sentence_transformers_available,
)
from retrieval.indexing.tfidf import build_tfidf_index


def search_semantic(
    conn: psycopg.Connection, query: str, top_k: int = 10
) -> list[tuple[str, float]]:
    """Return ``[(document_id, similarity)]`` for the most similar documents."""

    if not query or not query.strip():
        return []

    if embeddings_enabled() and sentence_transformers_available():
        return _semantic_vectors(conn, query, top_k)
    return _semantic_tfidf(conn, query, top_k)


def _semantic_vectors(
    conn: psycopg.Connection, query: str, top_k: int
) -> list[tuple[str, float]]:
    query_vector = Vector(embed_query(query))
    rows = conn.execute(
        """
        SELECT id::text, 1 - (embedding <=> %s) AS similarity
        FROM indexed_documents
        WHERE embedding IS NOT NULL
        ORDER BY embedding <=> %s
        LIMIT %s
        """,
        (query_vector, query_vector, top_k),
    ).fetchall()
    return [(row[0], max(0.0, min(1.0, float(row[1])))) for row in rows]


def _semantic_tfidf(
    conn: psycopg.Connection, query: str, top_k: int
) -> list[tuple[str, float]]:
    rows = conn.execute(
        "SELECT id::text, title, body FROM indexed_documents"
    ).fetchall()
    if not rows:
        return []
    index = build_tfidf_index([(row[0], f"{row[1]}\n{row[2]}") for row in rows])
    return index.score(query)[:top_k]


def embeddings_backend() -> str:
    """Human-readable description of the active semantic backend."""

    settings = get_settings()
    if settings.retrieval_embeddings_enabled and sentence_transformers_available():
        return f"pgvector+{settings.embedding_model}"
    return "tfidf-fallback"
