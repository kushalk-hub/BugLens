"""Batched document and chunk ingestion for large corpora.

The per-document path in :mod:`retrieval.indexing.loader` is fine for a few
hundred seed documents, but it is the wrong shape for a corpus of ten thousand
documents and twenty thousand chunks: every chunk used to be inserted with its
own statement, so the round-trip count — not the data volume — was the
bottleneck.

This module writes exactly the same rows with a handful of statements:

* one upsert per document (it must return the document id, so it cannot be
  folded into an ``executemany``),
* **one** ``DELETE`` for the old chunks of the whole batch,
* **one** ``executemany`` for every new chunk of the whole batch.

The embedding work happens outside the database and is shared with the
existing pipeline, so the vectors are identical to what the per-document path
would have produced.

Two contracts are preserved from the per-document path:

* **Never falsely successful.** A document whose vector is missing is stored
  with ``FAILED`` (or ``STALE`` when an older vector is kept), never with
  ``EMBEDDED``.
* **Never destructive.** A failed embedding run never destroys the vector that
  is already stored.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

import psycopg

from retrieval.config import get_settings
from retrieval.db import upsert_document_with_status
from retrieval.embeddings.pipeline import EmbeddingStatus, embed_texts_batched
from retrieval.indexing.chunker import DocumentChunks, replace_chunks_for_documents
from retrieval.models import Document

logger = logging.getLogger(__name__)


@dataclass
class BulkIngestResult:
    """What a bulk ingestion run did."""

    documents_written: int = 0
    documents_created: int = 0
    documents_updated: int = 0
    documents_failed: int = 0
    documents_skipped: int = 0
    chunks_written: int = 0
    documents_embedded: int = 0
    chunks_embedded: int = 0
    embedding_status: str = EmbeddingStatus.NOT_REQUESTED.value
    embedding_error: str | None = None
    duration_ms: int = 0
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.documents_failed == 0

    def as_dict(self) -> dict[str, object]:
        return {
            "documents_written": self.documents_written,
            "documents_created": self.documents_created,
            "documents_updated": self.documents_updated,
            "documents_failed": self.documents_failed,
            "documents_skipped": self.documents_skipped,
            "chunks_written": self.chunks_written,
            "documents_embedded": self.documents_embedded,
            "chunks_embedded": self.chunks_embedded,
            "embedding_status": self.embedding_status,
            "embedding_error": self.embedding_error,
            "duration_ms": self.duration_ms,
            "errors": self.errors[:20],
        }


def _embedding_text(document: Document) -> str:
    """The text that represents a document in vector space.

    Kept identical to the per-document path so a document embedded by either
    route has the same vector.
    """

    return f"{document.title}\n{document.body}"


def _existing_state(
    conn: psycopg.Connection, documents: list[Document]
) -> dict[tuple[str, str], dict[str, object]]:
    """What is already indexed for these documents (one query for the batch)."""

    if not documents:
        return {}
    rows = conn.execute(
        """
        SELECT source_type, external_id, embedding IS NOT NULL, embedding_model,
               embedding_status, content_hash, chunk_count
        FROM indexed_documents
        WHERE (source_type, external_id)
              IN (SELECT * FROM unnest(%s::text[], %s::text[]))
        """,
        (
            [document.source_type for document in documents],
            [document.external_id for document in documents],
        ),
    ).fetchall()
    return {
        (row[0], row[1]): {
            "vector": bool(row[2]),
            "model": row[3],
            "status": row[4],
            "hash": row[5],
            "chunks": int(row[6] or 0),
        }
        for row in rows
    }


def bulk_ingest(
    conn: psycopg.Connection,
    documents: list[Document],
    *,
    chunk_entries: dict[tuple[str, str], list[tuple[str, str | None]]] | None = None,
    embed: bool = True,
    model_name: str | None = None,
    dim: int | None = None,
    commit: bool = True,
    force_reembed: bool = False,
) -> BulkIngestResult:
    """Write ``documents`` (and their chunks) in as few statements as possible.

    ``chunk_entries`` maps ``(source_type, external_id)`` to the
    ``(content, heading)`` pairs of that document. Documents without an entry
    get no chunks.

    The caller owns the transaction unless ``commit`` is set.
    """

    started = time.perf_counter()
    result = BulkIngestResult()
    if not documents:
        result.duration_ms = int((time.perf_counter() - started) * 1000)
        return result

    entries = chunk_entries or {}
    existing = _existing_state(conn, documents)
    had_vector = {key for key, state in existing.items() if state["vector"]}
    current_model = model_name or get_settings().embedding_model

    # --- documents that need no work ---------------------------------------
    # Idempotent re-runs are cheap: a document whose content is unchanged, that
    # already carries a vector from the current model and already has its
    # chunks, is left alone.
    to_write: list[Document] = []
    for document in documents:
        key = (document.source_type, document.external_id)
        state = existing.get(key)
        if state is None:
            to_write.append(document)
            continue
        unchanged = state["hash"] == document.content_hash
        embedded_ok = (
            bool(state["vector"])
            and state["status"] == EmbeddingStatus.EMBEDDED.value
            and state["model"] == current_model
        )
        chunks_ok = not entries.get(key) or state["chunks"] == len(entries[key])
        if unchanged and embedded_ok and chunks_ok and not force_reembed:
            result.documents_skipped += 1
            continue
        to_write.append(document)
    documents = to_write
    if not documents:
        result.duration_ms = int((time.perf_counter() - started) * 1000)
        return result

    # --- embeddings --------------------------------------------------------
    doc_vectors: dict[tuple[str, str], list[float]] = {}
    chunk_vectors: dict[tuple[str, str], dict[int, list[float]]] = {}
    embedding_attempted = False
    fallback_status = EmbeddingStatus.NOT_REQUESTED.value

    if embed:
        texts: list[str] = []
        meta: list[tuple[str, tuple[str, str], int | None]] = []
        for document in documents:
            key = (document.source_type, document.external_id)
            texts.append(_embedding_text(document))
            meta.append(("doc", key, None))
        for document in documents:
            key = (document.source_type, document.external_id)
            for index, (chunk, _heading) in enumerate(entries.get(key, [])):
                texts.append(chunk)
                meta.append(("chunk", key, index))

        if texts:
            embedding_attempted = True
            outcome = embed_texts_batched(texts, model_name=model_name)
            result.embedding_status = outcome.status.value
            result.embedding_error = outcome.error
            if outcome.error and not outcome.ok:
                result.errors.append(f"embedding: {outcome.error}")
                fallback_status = EmbeddingStatus.FAILED.value
            for position, (kind, key, index) in enumerate(meta):
                vector = outcome.vectors[position]
                if vector is None:
                    continue
                if kind == "doc":
                    doc_vectors[key] = vector
                    result.documents_embedded += 1
                else:
                    bucket = chunk_vectors.setdefault(key, {})
                    bucket[int(index)] = vector
                    result.chunks_embedded += 1
    else:
        result.embedding_status = EmbeddingStatus.SKIPPED.value
        fallback_status = EmbeddingStatus.SKIPPED.value

    # --- documents ---------------------------------------------------------
    document_ids: dict[tuple[str, str], str] = {}
    for document in documents:
        key = (document.source_type, document.external_id)
        vector = doc_vectors.get(key)

        if vector is not None:
            embedding_status = EmbeddingStatus.EMBEDDED.value
        elif embedding_attempted:
            # An embedding run happened but produced nothing usable. Keep any
            # stored vector (never destroy data) and say what actually happened.
            embedding_status = (
                EmbeddingStatus.STALE.value
                if key in had_vector
                else EmbeddingStatus.FAILED.value
            )
        else:
            embedding_status = fallback_status

        try:
            # A savepoint per document: one bad row must not abort the whole
            # batch (and with it every row after it).
            with conn.transaction():
                document_id, created = upsert_document_with_status(
                    conn,
                    document,
                    embedding=vector,
                    embedding_status=embedding_status,
                    embedding_model=model_name if vector is not None else None,
                    embedding_dim=dim if vector is not None else None,
                    indexing_status="INDEXED",
                    chunk_count=len(entries.get(key, [])),
                    overwrite_embedding=vector is not None,
                )
        except Exception as exc:  # noqa: BLE001 - reported, not raised
            result.documents_failed += 1
            result.errors.append(
                f"{document.source_type}:{document.external_id}: {type(exc).__name__}: {exc}"
            )
            logger.exception("Failed to index %s:%s", document.source_type, document.external_id)
            continue

        document_ids[key] = document_id
        result.documents_written += 1
        if created:
            result.documents_created += 1
        else:
            result.documents_updated += 1

    # --- chunks ------------------------------------------------------------
    chunk_rows: list[DocumentChunks] = []
    for document in documents:
        key = (document.source_type, document.external_id)
        document_id = document_ids.get(key)
        chunks = entries.get(key)
        if document_id is None or not chunks:
            continue
        vectors = chunk_vectors.get(key)
        chunk_rows.append(
            DocumentChunks(
                document_id=document_id,
                document_type=document.document_type,
                data_origin=document.data_origin,
                parent_external_id=document.external_id,
                chunks=chunks,
                vectors=(
                    [vectors.get(index) for index in range(len(chunks))]
                    if vectors is not None
                    else None
                ),
                fallback_status=fallback_status,
            )
        )

    if chunk_rows:
        try:
            with conn.transaction():
                result.chunks_written = replace_chunks_for_documents(
                    conn, entries=chunk_rows, model=model_name
                )
        except Exception as exc:  # noqa: BLE001
            result.documents_failed += len(chunk_rows)
            result.errors.append(f"chunk write failed: {type(exc).__name__}: {exc}")
            logger.exception("Chunk write failed for %d document(s)", len(chunk_rows))

    if commit:
        conn.commit()
    result.duration_ms = int((time.perf_counter() - started) * 1000)
    return result
