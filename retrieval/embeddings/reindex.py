"""Database-wide (re-)embedding and chunking.

Seed ingestion (:mod:`retrieval.indexing.loader`) embeds whatever a *file*
contains. This module is the complementary path: it walks the **existing index**
and brings every eligible document up to date with the configured embedding
model — the operation that repairs a database loaded without embeddings, or one
embedded with an older model.

Properties that matter operationally:

* **Resumable.** Work is committed one batch at a time; the selection predicate
  (``documents_needing_embedding``) only ever returns documents that are still
  missing a vector (or carry a stale model/dimension), so an interrupted run
  simply continues where it stopped on the next invocation.
* **Idempotent.** A document already embedded with the current model is never
  reselected, so re-running is cheap. ``force`` overrides this deliberately.
* **Non-destructive.** A failed batch records ``embedding_status = 'FAILED'`` and
  an ``embedding_runs`` row; it never erases a vector that already existed.
* **Honest.** If real vectors cannot be produced (embeddings disabled or the
  model missing) this raises :class:`EmbeddingUnavailableError` instead of
  quietly degrading to keyword search while claiming semantic indexing ran.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

import psycopg

from retrieval.config import get_settings
from retrieval.db import (
    apply_embedding,
    documents_needing_embedding,
    fetch_document_texts_by_ids,
    finish_embedding_run,
    start_embedding_run,
)
from retrieval.embeddings.embed import embeddings_enabled, sentence_transformers_available
from retrieval.embeddings.pipeline import (
    EmbeddingStatus,
    embed_texts_batched,
    embedding_available,
    validate_vector_dimension,
)
from retrieval.indexing.chunker import chunk_sections_with_headings, replace_chunks
from retrieval.ingest.stats import IngestStats

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[int, int], None]


class EmbeddingUnavailableError(RuntimeError):
    """Raised when a reindex is requested but real vectors cannot be produced."""


def _embedding_text(title: str, body: str) -> str:
    return f"{title}\n{body}"


def _unavailable_reason() -> str:
    if not embeddings_enabled():
        return "embeddings are disabled (RETRIEVAL_EMBEDDINGS_ENABLED=false)"
    if not sentence_transformers_available():
        return "sentence-transformers is not installed (install the 'ml' extra)"
    return "the embedding model could not be loaded"


def reembed_documents(
    conn: psycopg.Connection,
    *,
    model: str | None = None,
    dim: int | None = None,
    batch_size: int | None = None,
    limit: int | None = None,
    force: bool = False,
    store_chunks: bool | None = None,
    progress: ProgressCallback | None = None,
) -> IngestStats:
    """(Re-)embed and chunk documents that need it; return the run statistics.

    Args:
        conn: an open connection; the function commits per batch.
        model: embedding model; defaults to ``EMBEDDING_MODEL``.
        dim: expected vector dimension; defaults to ``EMBEDDING_DIM`` and is
            validated against the schema before any work happens.
        batch_size: documents per transaction/embedding call.
        limit: stop after this many documents (useful for incremental top-ups).
        force: reselect every document, even ones already embedded with ``model``.
        store_chunks: override ``RETRIEVAL_STORE_CHUNKS``.
        progress: optional ``(done, total)`` callback for CLI progress.

    Raises:
        EmbeddingUnavailableError: when real vectors cannot be produced.
        ValueError: when the configured dimension does not match the schema.
    """

    settings = get_settings()
    model = model or settings.embedding_model
    dim = dim or settings.embedding_dim
    batch_size = max(1, batch_size or settings.embedding_batch_size)
    want_chunks = settings.retrieval_store_chunks if store_chunks is None else store_chunks
    chunk_size = settings.retrieval_chunk_size

    stats = IngestStats(source="reindex")
    stats.embedding_model = model
    stats.embedding_status = EmbeddingStatus.NOT_REQUESTED.value

    if not embedding_available():
        raise EmbeddingUnavailableError(
            f"Cannot generate embeddings: {_unavailable_reason()}"
        )

    validate_vector_dimension(conn)

    ids = documents_needing_embedding(
        conn,
        model=model,
        dim=dim,
        limit=limit,
        force=force,
        include_missing_chunks=want_chunks,
    )
    stats.discovered = len(ids)
    if not ids:
        return stats

    started = time.perf_counter()
    run_id = start_embedding_run(conn, model=model, dim=dim)
    conn.commit()

    run_status = "COMPLETED"
    run_error: str | None = None
    try:
        for start in range(0, len(ids), batch_size):
            batch = ids[start : start + batch_size]
            texts_map = fetch_document_texts_by_ids(conn, batch)
            present = [doc_id for doc_id in batch if doc_id in texts_map]

            texts: list[str] = []
            meta: list[tuple[str, str, int | None]] = []
            chunks_by_doc: dict[str, list[tuple[str, str | None]]] = {}
            for doc_id in present:
                title, body = texts_map[doc_id]
                texts.append(_embedding_text(title, body))
                meta.append(("doc", doc_id, None))
                if want_chunks:
                    entries = chunk_sections_with_headings(body, max_chars=chunk_size)
                    chunks_by_doc[doc_id] = entries
                    for index, (chunk, _heading) in enumerate(entries):
                        texts.append(chunk)
                        meta.append(("chunk", doc_id, index))

            outcome = embed_texts_batched(texts, model_name=model, batch_size=batch_size)
            if outcome.error and not outcome.ok:
                stats.add_error(f"batch {start // batch_size}: {outcome.error}")

            doc_vectors: dict[str, list[float]] = {}
            chunk_vectors: dict[str, dict[int, list[float]]] = {}
            for position, (kind, doc_id, index) in enumerate(meta):
                vector = outcome.vectors[position]
                if vector is None:
                    if kind == "doc":
                        stats.embedding_failures += 1
                    continue
                stats.embeddings_generated += 1
                if kind == "doc":
                    doc_vectors[doc_id] = vector
                else:
                    chunk_vectors.setdefault(doc_id, {})[int(index)] = vector

            for doc_id in present:
                vector = doc_vectors.get(doc_id)
                entries = chunks_by_doc.get(doc_id, [])
                chunks = [content for content, _ in entries]
                headings = [heading for _, heading in entries]
                if vector is not None:
                    status = EmbeddingStatus.EMBEDDED.value
                else:
                    status = EmbeddingStatus.FAILED.value
                    stats.documents_failed += 1
                apply_embedding(
                    conn,
                    document_id=doc_id,
                    vector=vector,
                    status=status,
                    model=model,
                    dim=dim,
                    chunk_count=len(chunks) if want_chunks else None,
                )
                if want_chunks and chunks:
                    embeddings = [
                        chunk_vectors.get(doc_id, {}).get(index)
                        for index in range(len(chunks))
                    ]
                    replace_chunks(
                        conn,
                        document_id=doc_id,
                        chunks=chunks,
                        embeddings=embeddings,
                        model=model,
                        headings=headings,
                    )
                    stats.chunks_created += len(chunks)
                stats.updated += 1

            conn.commit()
            if progress is not None:
                progress(min(start + len(batch), len(ids)), len(ids))
    except Exception as exc:  # noqa: BLE001 - finalise the ledger, then re-raise
        run_status = "FAILED"
        run_error = f"{type(exc).__name__}: {exc}"
        conn.rollback()
        raise
    finally:
        try:
            finish_embedding_run(
                conn,
                run_id,
                status=run_status,
                seen=stats.discovered,
                embedded=stats.embeddings_generated,
                failed=stats.embedding_failures,
                error=run_error,
            )
            conn.commit()
        except Exception:  # pragma: no cover - ledger write should not mask the run
            logger.exception("Could not finalise embedding run %s", run_id)

    stats.duration_ms = int((time.perf_counter() - started) * 1000)
    stats.embedding_status = (
        EmbeddingStatus.FAILED.value
        if stats.embedding_failures
        else EmbeddingStatus.EMBEDDED.value
    )
    return stats
