"""Semantic search.

Primary path: pgvector cosine distance over ``indexed_documents.embedding`` and
``document_chunks.embedding`` using the shared sentence-transformers model.
Fallback: deterministic TF-IDF over the same documents when embeddings are
disabled or unavailable.

Chunk-level hits are folded back to their parent document (with the matching
section heading), so a search for a bug can point at the *section* of a Confluence
page or RCA that matched rather than only at the page as a whole.
"""

from __future__ import annotations

from collections.abc import Iterable

import psycopg
from pgvector import Vector

from retrieval.config import get_settings
from retrieval.embeddings.embed import embed_query, sentence_transformers_available
from retrieval.hybrid_search.filters import DocumentFilters
from retrieval.indexing.tfidf import build_tfidf_index


def search_semantic(
    conn: psycopg.Connection,
    query: str,
    top_k: int = 10,
    sources: Iterable[str] | None = None,
    filters: DocumentFilters | None = None,
) -> list[tuple[str, float]]:
    """Return ``[(document_id, similarity)]`` for the most similar documents."""

    return search_semantic_with_sections(conn, query, top_k, sources, filters)[0]


def search_semantic_with_sections(
    conn: psycopg.Connection,
    query: str,
    top_k: int = 10,
    sources: Iterable[str] | None = None,
    filters: DocumentFilters | None = None,
) -> tuple[list[tuple[str, float]], dict[str, str]]:
    """As :func:`search_semantic`, plus ``{document_id: section heading}``.

    The section map only contains documents that had a chunk-level vector hit.
    """

    if not query or not query.strip():
        return [], {}

    active = _merge_filters(sources, filters)
    if semantic_backend(conn).startswith("pgvector"):
        return _semantic_vectors(conn, query, top_k, active)
    return _semantic_tfidf(conn, query, top_k, active), {}


def _merge_filters(
    sources: Iterable[str] | None, filters: DocumentFilters | None
) -> DocumentFilters:
    """Combine the legacy ``sources`` argument with a structured filter set."""

    if filters is None:
        return DocumentFilters.build(sources=sources)
    if sources is None:
        return filters
    return filters.with_sources(sources)


def _semantic_vectors(
    conn: psycopg.Connection,
    query: str,
    top_k: int,
    filters: DocumentFilters,
) -> tuple[list[tuple[str, float]], dict[str, str]]:
    query_vector = Vector(embed_query(query))
    filter_sql, filter_params = filters.clause()

    rows = conn.execute(
        f"""
        SELECT id::text, 1 - (embedding <=> %s) AS similarity
        FROM indexed_documents
        WHERE embedding IS NOT NULL
          AND indexing_status <> 'DELETED'{filter_sql}
        ORDER BY embedding <=> %s
        LIMIT %s
        """,
        [query_vector, *filter_params, query_vector, top_k],
    ).fetchall()
    document_scores = {
        row[0]: max(0.0, min(1.0, float(row[1]))) for row in rows
    }

    chunk_hits, sections = _chunk_hits(
        conn, query_vector, filters, top_k
    )
    for doc_id, similarity in chunk_hits:
        document_scores[doc_id] = max(document_scores.get(doc_id, 0.0), similarity)

    ranked = sorted(document_scores.items(), key=lambda item: item[1], reverse=True)
    return ranked[:top_k], sections


def _chunk_hits(
    conn: psycopg.Connection,
    query_vector: Vector,
    filters: DocumentFilters,
    top_k: int,
) -> tuple[list[tuple[str, float]], dict[str, str]]:
    """Best chunk similarity per document, plus that document's best section.

    The candidate chunks are taken from the ivfflat index first and only those
    are grouped per document. Grouping the whole table instead meant scoring
    the vector of every chunk in the index on every query, which grows with
    the corpus instead of with the answer.
    """

    join = " JOIN indexed_documents d ON d.id = c.document_id"
    # Document-level filters are aliased to "d" because document_type and
    # data_origin exist on both sides of the join.
    filter_sql, filter_params = filters.clause("d.")
    document_clause = "d.indexing_status <> 'DELETED'" + filter_sql

    # Over-fetch the chunks so that a single document cannot fill the whole
    # candidate pool with its own chunks.
    candidate_limit = max(top_k * 20, 200)
    hits = conn.execute(
        f"""
        WITH candidates AS (
            SELECT c.document_id, 1 - (c.embedding <=> %s) AS similarity
            FROM document_chunks c
            WHERE c.embedding IS NOT NULL
            ORDER BY c.embedding <=> %s
            LIMIT %s
        )
        SELECT c.document_id::text, max(c.similarity) AS similarity
        FROM candidates c{join}
        WHERE {document_clause}
        GROUP BY c.document_id
        ORDER BY similarity DESC
        LIMIT %s
        """,
        [query_vector, query_vector, candidate_limit, *filter_params, top_k],
    ).fetchall()
    if not hits:
        return [], {}

    doc_ids = [row[0] for row in hits]
    headings = conn.execute(
        """
        SELECT DISTINCT ON (document_id)
               document_id::text,
               COALESCE(NULLIF(heading, ''), left(content, 120))
        FROM document_chunks
        WHERE document_id = ANY(%s::uuid[])
        ORDER BY document_id, (1 - (embedding <=> %s)) DESC
        """,
        (doc_ids, query_vector),
    ).fetchall()

    section_by_doc = {row[0]: row[1] for row in headings}
    scores = [(row[0], max(0.0, min(1.0, float(row[1])))) for row in hits]
    return scores, section_by_doc


def _semantic_tfidf(
    conn: psycopg.Connection,
    query: str,
    top_k: int,
    filters: DocumentFilters,
) -> list[tuple[str, float]]:
    filter_sql, filter_params = filters.clause()
    rows = conn.execute(
        f"SELECT id::text, title, body FROM indexed_documents "
        f"WHERE indexing_status <> 'DELETED'{filter_sql}",
        filter_params,
    ).fetchall()
    if not rows:
        return []
    index = build_tfidf_index([(row[0], f"{row[1]}\n{row[2]}") for row in rows])
    return index.score(query)[:top_k]


def embeddings_backend() -> str:
    """The configured semantic backend, without inspecting the index."""

    return semantic_backend()


def index_embedding_coverage(
    conn: psycopg.Connection, project_id: str | None = None
) -> tuple[int, int]:
    """Return ``(embedded, total)`` indexed-document counts.

    Counts only non-deleted documents, matching what the retrievers consider.
    """

    row = conn.execute(
        """
        SELECT count(*) FILTER (WHERE embedding IS NOT NULL), count(*)
        FROM indexed_documents
        WHERE indexing_status <> 'DELETED'
          AND (%s::uuid IS NULL OR project_id=%s::uuid)
        """
        , (project_id, project_id)
    ).fetchone()
    return int(row[0]), int(row[1])


def semantic_backend(conn: psycopg.Connection | None = None) -> str:
    """The semantic backend that will actually be used for a search.

    When embeddings are enabled *and* the model is available but the index
    holds no vectors yet, this reports the TF-IDF path explicitly instead of
    claiming ``pgvector`` — so diagnostics never advertise semantic search that
    cannot run.
    """

    settings = get_settings()
    if not (settings.retrieval_embeddings_enabled and sentence_transformers_available()):
        return "tfidf-fallback"
    if conn is not None and index_embedding_coverage(conn)[0] == 0:
        return "tfidf-fallback (no stored vectors)"
    return f"pgvector+{settings.embedding_model}"
