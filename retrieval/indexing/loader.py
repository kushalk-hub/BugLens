"""Load and normalise historical documents into PostgreSQL.

Preserves provenance (``source_url``, ``external_id``), marks generated demo
data ``synthetic = true``, deduplicates by ``(source_type, external_id)`` and
computes a content hash for idempotent re-indexing.
"""

from __future__ import annotations

import csv
import hashlib
import json
import logging
import re
import time
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import psycopg

from retrieval.config import get_settings
from retrieval.db import upsert_document_with_status
from retrieval.embeddings.pipeline import EmbeddingStatus, embed_texts_batched
from retrieval.indexing.chunker import chunk_sections_with_headings, replace_chunks
from retrieval.indexing.enrichment import enrich_record_body, extract_rca_metadata
from retrieval.ingest.stats import IngestStats
from retrieval.models import RCA_METADATA_FIELDS, Document

logger = logging.getLogger(__name__)


def content_hash(text: str) -> str:
    """Stable SHA-256 hash of normalised text (dedupe key)."""

    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def normalize(
    *,
    source_type: str,
    external_id: str,
    title: str,
    body: str,
    source_url: str | None = None,
    affected_files: Iterable[str] | None = None,
    synthetic: bool = True,
    source_system: str = "",
    space_key: str | None = None,
    project_key: str | None = None,
    component: str | None = None,
    metadata: dict[str, Any] | None = None,
    source_modified_at: Any = None,
    document_type: str | None = None,
    data_origin: str | None = None,
    verification_status: str | None = None,
    related_bug_id: str | None = None,
    source_uri: str | None = None,
    ingest_batch: str | None = None,
) -> Document:
    """Build a :class:`Document`, computing its content hash."""

    title = title.strip()
    body = body.strip()
    metadata = dict(metadata or {})
    if source_type == "RCA":
        # RCA records often keep root cause / fix as labelled prose; recover them
        # so the structured-RCA filter can see documents that only encode it in
        # the body. Explicit fields already present always win.
        for field, value in extract_rca_metadata(body).items():
            metadata.setdefault(field, value)
    return Document(
        source_type=source_type,
        external_id=str(external_id),
        title=title,
        body=body,
        source_url=source_url,
        affected_files=list(affected_files or []),
        synthetic=synthetic,
        content_hash=content_hash(f"{title}\n{body}"),
        source_system=source_system or _source_system_for(source_type),
        space_key=space_key,
        project_key=project_key,
        component=component,
        metadata=metadata,
        source_modified_at=_parse_timestamp(source_modified_at),
        document_type=document_type,
        data_origin=data_origin or ("synthetic" if synthetic else "real"),
        verification_status=verification_status,
        related_bug_id=related_bug_id,
        source_uri=source_uri,
        ingest_batch=ingest_batch,
    )


_SOURCE_SYSTEM_BY_TYPE = {
    "CONFLUENCE": "confluence",
    "JIRA": "jira",
    "GITHUB_ISSUE": "github",
    "GITHUB_PR": "github",
    "RCA": "rca",
    "MANUAL": "manual",
    "SYNTHETIC": "synthetic",
    "BUGZILLA": "bugzilla",
}


def _source_system_for(source_type: str) -> str:
    return _SOURCE_SYSTEM_BY_TYPE.get(source_type.upper(), source_type.lower())


def _parse_timestamp(value: Any) -> datetime | None:
    """Accept an ISO-8601 string or an already-parsed datetime."""

    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(float(value), tz=UTC)
        except (OverflowError, OSError, ValueError):  # pragma: no cover - bad input
            return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def _embedding_text(doc: Document) -> str:
    return f"{doc.title}\n{doc.body}"


def _index_state(
    conn: psycopg.Connection, docs: list[Document]
) -> dict[tuple[str, str], dict[str, Any]]:
    """Prefetch what is already indexed for this batch (one query)."""

    if not docs:
        return {}
    rows = conn.execute(
        """
        SELECT source_type, external_id, embedding IS NOT NULL, embedding_model,
               embedding_status, content_hash, chunk_count, embedding_dim
        FROM indexed_documents
        WHERE (source_type, external_id)
              IN (SELECT * FROM unnest(%s::text[], %s::text[]))
        """,
        ([d.source_type for d in docs], [d.external_id for d in docs]),
    ).fetchall()
    return {
        (row[0], row[1]): {
            "vector": bool(row[2]),
            "model": row[3],
            "status": row[4],
            "hash": row[5],
            "chunks": int(row[6] or 0),
            "dim": row[7],
        }
        for row in rows
    }


def load_documents(
    conn: psycopg.Connection,
    docs: list[Document],
    *,
    embed: bool = True,
    store_chunks: bool | None = None,
    source: str = "",
    force_reembed: bool = False,
) -> IngestStats:
    """Validate, embed, chunk and persist documents; return the run statistics.

    Design notes:

    * **Idempotent.** A document whose ``content_hash`` is unchanged, is already
      embedded with the current model, and already chunked is skipped — rerunning
      ingestion does not rewrite rows or recompute vectors.
    * **Never destructive.** A failed or disabled embedding run keeps the stored
      vector and reports ``FAILED``/``STALE``/``SKIPPED`` instead of erasing it.
    * **Never falsely successful.** ``stats.ok`` is false when anything failed.
    """

    settings = get_settings()
    started = time.perf_counter()
    stats = IngestStats(source=source or "documents", discovered=len(docs))
    stats.embedding_model = settings.embedding_model
    want_chunks = settings.retrieval_store_chunks if store_chunks is None else store_chunks
    chunk_size = settings.retrieval_chunk_size

    def finish() -> IngestStats:
        stats.duration_ms = int((time.perf_counter() - started) * 1000)
        if stats.embedding_failures:
            stats.embedding_status = EmbeddingStatus.FAILED.value
        logger.info(
            "Ingestion %s: %s",
            stats.status,
            "; ".join(f"{k}={v}" for k, v in stats.as_dict().items() if k != "errors"),
        )
        return stats

    if not docs:
        stats.embedding_status = EmbeddingStatus.NOT_REQUESTED.value
        return finish()

    valid: list[Document] = []
    for doc in docs:
        if not doc.content_hash:
            doc.content_hash = content_hash(f"{doc.title}\n{doc.body}")
        if not doc.external_id.strip() or not doc.title.strip() or not doc.body.strip():
            stats.documents_failed += 1
            stats.add_error(
                f"validation failed for {doc.source_type}:{doc.external_id or '<missing>'} "
                "(external_id, title and body are required)"
            )
            continue
        valid.append(doc)

    existing = _index_state(conn, valid)

    to_write: list[Document] = []
    to_embed: list[Document] = []
    chunks_by_key: dict[tuple[str, str], list[tuple[str, str | None]]] = {}

    for doc in valid:
        key = (doc.source_type, doc.external_id)
        state = existing.get(key)
        unchanged = state is not None and state["hash"] == doc.content_hash
        embedded_ok = bool(
            state
            and state["vector"]
            and state["status"] == "EMBEDDED"
            and state["model"] == settings.embedding_model
        )
        chunks_ok = bool(state and (not want_chunks or state["chunks"] > 0))

        if unchanged and embedded_ok and chunks_ok and not force_reembed:
            stats.skipped += 1
            continue

        if want_chunks:
            chunks_by_key[key] = chunk_sections_with_headings(
                doc.body,
                max_chars=chunk_size,
                overlap=settings.retrieval_chunk_overlap,
            )

        to_write.append(doc)
        if embed and (force_reembed or not (unchanged and embedded_ok)):
            to_embed.append(doc)

    # --- one embedding call covering documents and their chunks ------------
    doc_vectors: dict[tuple[str, str], list[float]] = {}
    chunk_vectors: dict[tuple[str, str], list[list[float] | None]] = {}
    attempted: set[tuple[str, str]] = set()

    if embed and (to_embed or (want_chunks and to_write)):
        texts: list[str] = []
        meta: list[tuple[str, tuple[str, str], int | None]] = []
        for doc in to_embed:
            key = (doc.source_type, doc.external_id)
            texts.append(_embedding_text(doc))
            meta.append(("doc", key, None))
            attempted.add(key)
        for doc in to_write:
            key = (doc.source_type, doc.external_id)
            if not want_chunks:
                continue
            for index, (chunk, _heading) in enumerate(chunks_by_key.get(key, [])):
                texts.append(chunk)
                meta.append(("chunk", key, index))

        if texts:
            outcome = embed_texts_batched(texts)
            stats.embedding_status = outcome.status.value
            if outcome.error and not outcome.ok:
                stats.add_error(f"embedding: {outcome.error}")
            for position, (kind, key, index) in enumerate(meta):
                vector = outcome.vectors[position]
                if vector is None:
                    if kind == "doc":
                        stats.embedding_failures += 1
                    continue
                stats.embeddings_generated += 1
                if kind == "doc":
                    doc_vectors[key] = vector
                else:
                    bucket = chunk_vectors.setdefault(key, {})
                    bucket[int(index)] = vector
    else:
        stats.embedding_status = (
            EmbeddingStatus.SKIPPED.value
            if not embed
            else EmbeddingStatus.NOT_REQUESTED.value
        )

    # --- persist -----------------------------------------------------------
    for doc in to_write:
        key = (doc.source_type, doc.external_id)
        state = existing.get(key)
        state = dict(state) if state else None
        vector = doc_vectors.get(key)
        had_vector = bool(state and state["vector"])

        if vector is not None:
            embedding_status = EmbeddingStatus.EMBEDDED.value
            overwrite = True
        elif key in attempted:
            # An embedding run happened but produced nothing usable: keep any
            # existing vector (never destroy data) and say what actually happened.
            embedding_status = (
                EmbeddingStatus.STALE.value if had_vector else EmbeddingStatus.FAILED.value
            )
            overwrite = False
        else:
            embedding_status = (state or {}).get("status") or (
                EmbeddingStatus.SKIPPED.value
                if not embed
                else EmbeddingStatus.NOT_REQUESTED.value
            )
            overwrite = False

        chunk_entries = chunks_by_key.get(key, [])
        chunks = [content for content, _ in chunk_entries]
        headings = [heading for _, heading in chunk_entries]
        embeddings_for_chunks: list[list[float] | None] | None = None
        if chunks:
            embeddings_for_chunks = [
                chunk_vectors.get(key, {}).get(index) for index in range(len(chunks))
            ]
        # A chunk without a vector is FAILED when an embedding run happened and
        # this chunk did not come out of it; otherwise it inherits the run's own
        # status (SKIPPED / NOT_REQUESTED). It is never reported as EMBEDDED.
        chunk_fallback_status = (
            EmbeddingStatus.FAILED.value
            if stats.embedding_status == EmbeddingStatus.EMBEDDED.value
            else stats.embedding_status
        )

        if vector is not None:
            embedding_model = settings.embedding_model
            embedding_dim = settings.embedding_dim
        else:
            # No usable vector: record which model (if any) produced what is
            # still stored, so a stale vector is detectable from the row itself.
            embedding_model = (state or {}).get("model")
            embedding_dim = (state or {}).get("dim")

        try:
            document_id, created = upsert_document_with_status(
                conn,
                doc,
                embedding=vector,
                embedding_status=embedding_status,
                embedding_model=embedding_model,
                embedding_dim=embedding_dim,
                indexing_status="INDEXED",
                chunk_count=len(chunks),
                overwrite_embedding=overwrite,
            )
            if chunks:
                replace_chunks(
                    conn,
                    document_id=document_id,
                    chunks=chunks,
                    embeddings=embeddings_for_chunks,
                    model=settings.embedding_model,
                    headings=headings,
                    document_type=doc.document_type,
                    parent_external_id=doc.external_id,
                    data_origin=doc.data_origin,
                    fallback_status=chunk_fallback_status,
                )
        except Exception as exc:  # noqa: BLE001 - reported, not raised
            stats.documents_failed += 1
            stats.add_error(
                f"database write failed for {doc.source_type}:{doc.external_id}: "
                f"{type(exc).__name__}: {exc}"
            )
            logger.exception("Failed to index %s:%s", doc.source_type, doc.external_id)
            continue

        stats.inserted += int(created)
        stats.updated += int(not created)
        stats.chunks_created += len(chunks)

    conn.commit()
    return finish()


def _document_from_mapping(item: dict[str, Any]) -> Document:
    """Build a document from a JSON seed mapping.

    A seed without an explicit ``synthetic`` key is treated as synthetic: the
    seeds are locally authored training data, and presenting generated data as
    real history is the dangerous direction of that default.
    """

    metadata = {
        field: item[field] for field in RCA_METADATA_FIELDS if item.get(field) not in (None, "")
    }
    if item.get("heading"):
        metadata["heading"] = item["heading"]
    if item.get("comments") is not None:
        metadata.setdefault("comments", item["comments"])
    return normalize(
        source_type=str(item["source_type"]),
        external_id=str(item["external_id"]),
        title=str(item.get("title") or ""),
        body=enrich_record_body(item),
        source_url=item.get("source_url"),
        affected_files=item.get("affected_files"),
        synthetic=item.get("synthetic", True),
        source_system=str(item.get("source_system") or ""),
        space_key=item.get("space_key"),
        project_key=item.get("project_key"),
        component=item.get("component"),
        metadata=metadata,
        source_modified_at=item.get("source_modified_at") or item.get("updated_at"),
        document_type=item.get("document_type"),
        data_origin=item.get("data_origin"),
        verification_status=item.get("verification_status"),
        related_bug_id=item.get("related_bug_id"),
        source_uri=item.get("source_uri"),
        ingest_batch=item.get("ingest_batch"),
    )


def load_seed_documents(
    conn: psycopg.Connection,
    path: str | Path,
    *,
    embed: bool = True,
    limit: int | None = None,
    store_chunks: bool | None = None,
    force_reembed: bool = False,
) -> IngestStats:
    """Load documents from a JSON seed file (list of mappings)."""

    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("seed file must be a JSON list of documents")
    if limit is not None:
        raw = raw[:limit]
    docs = [_document_from_mapping(item) for item in raw]
    return load_documents(
        conn,
        docs,
        embed=embed,
        store_chunks=store_chunks,
        source=Path(path).name,
        force_reembed=force_reembed,
    )


def _as_bool(value: Any, default: bool = True) -> bool:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def _split_files(value: Any) -> list[str]:
    """Split a CSV ``affected_files`` cell on ``|`` or ``;`` (commas are unsafe)."""

    if not value:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [part.strip() for part in re.split(r"[|;]", str(value)) if part.strip()]


def _document_from_csv_row(
    row: dict[str, Any], *, default_synthetic: bool = False
) -> Document:
    """Build a document from a CSV row.

    ``default_synthetic`` decides what an *absent or empty* ``synthetic`` cell
    means. It defaults to ``False`` (real history): a CSV imported from a
    system of record that forgets the flag must not be laundered into
    "generated training data", which is what silently hid 44 real Bugzilla
    reports before. Callers ingesting a synthetic CSV pass ``True``.
    """

    metadata = {
        field: row[field] for field in RCA_METADATA_FIELDS if row.get(field) not in (None, "")
    }
    return normalize(
        source_type=str(row["source_type"]).strip(),
        external_id=str(row["external_id"]).strip(),
        title=str(row.get("title") or "").strip(),
        body=enrich_record_body(row),
        source_url=(str(row["source_url"]).strip() or None) if row.get("source_url") else None,
        affected_files=_split_files(row.get("affected_files")),
        synthetic=_as_bool(row.get("synthetic"), default=default_synthetic),
        source_system=str(row.get("source_system") or ""),
        space_key=row.get("space_key") or None,
        project_key=row.get("project_key") or None,
        component=row.get("component") or None,
        metadata=metadata,
        source_modified_at=row.get("source_modified_at") or row.get("updated_at"),
        document_type=row.get("document_type") or None,
        data_origin=row.get("data_origin") or None,
        verification_status=row.get("verification_status") or None,
        related_bug_id=row.get("related_bug_id") or None,
        source_uri=row.get("source_uri") or None,
        ingest_batch=row.get("ingest_batch") or None,
    )


def load_seed_documents_csv(
    conn: psycopg.Connection,
    path: str | Path,
    *,
    embed: bool = True,
    limit: int | None = None,
    store_chunks: bool | None = None,
    force_reembed: bool = False,
    default_synthetic: bool = False,
) -> IngestStats:
    """Load documents from a CSV with the ``Document`` column shape."""

    docs: list[Document] = []
    invalid = 0
    csv.field_size_limit(16 * 1024 * 1024)
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if not row.get("external_id"):
                invalid += 1
                continue
            docs.append(_document_from_csv_row(row, default_synthetic=default_synthetic))
            if limit is not None and len(docs) >= limit:
                break
    stats = load_documents(
        conn,
        docs,
        embed=embed,
        store_chunks=store_chunks,
        source=Path(path).name,
        force_reembed=force_reembed,
    )
    if invalid:
        stats.skipped += invalid
        stats.add_error(f"skipped {invalid} row(s) with no external_id in {Path(path).name}")
    return stats


def load_seed_documents_csv_bulk(
    conn: psycopg.Connection,
    path: str | Path,
    *,
    embed: bool = True,
    limit: int | None = None,
    store_chunks: bool | None = None,
    force_reembed: bool = False,
    default_synthetic: bool = False,
    batch_size: int = 2000,
    progress: Callable[[int, int], None] | None = None,
) -> IngestStats:
    """Load a CSV corpus in bulk.

    The per-document path in :func:`load_documents` is correct but chatty: it
    issues a ``DELETE`` and an ``INSERT`` per document. For a corpus of tens of
    thousands of documents that is tens of thousands of round trips. This
    variant writes a whole batch with a handful of statements and embeds in
    batches, so the run is bounded by the data, not by the round trips.

    Semantics are identical to :func:`load_seed_documents_csv`: same
    validation, same provenance defaults, same idempotent re-runs.
    """

    from retrieval.indexing.bulk_ingest import bulk_ingest

    settings = get_settings()
    started = time.perf_counter()
    stats = IngestStats(source=Path(path).name)
    stats.embedding_model = settings.embedding_model
    want_chunks = settings.retrieval_store_chunks if store_chunks is None else store_chunks

    documents: list[Document] = []
    invalid = 0
    csv.field_size_limit(16 * 1024 * 1024)
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if not row.get("external_id"):
                invalid += 1
                continue
            document = _document_from_csv_row(row, default_synthetic=default_synthetic)
            if not document.title.strip() or not document.body.strip():
                invalid += 1
                continue
            documents.append(document)
            if limit is not None and len(documents) >= limit:
                break

    stats.discovered = len(documents)
    stats.skipped = invalid
    if invalid:
        stats.add_error(f"skipped {invalid} row(s) with no external_id or no body in {Path(path).name}")
    if not documents:
        stats.embedding_status = EmbeddingStatus.NOT_REQUESTED.value
        stats.duration_ms = int((time.perf_counter() - started) * 1000)
        return stats

    chunk_entries: dict[tuple[str, str], list[tuple[str, str | None]]] = {}
    if want_chunks:
        for document in documents:
            chunk_entries[(document.source_type, document.external_id)] = (
                chunk_sections_with_headings(
                    document.body,
                    max_chars=settings.retrieval_chunk_size,
                    overlap=settings.retrieval_chunk_overlap,
                )
            )

    total_batches = max(1, (len(documents) + batch_size - 1) // batch_size)
    for number, start in enumerate(range(0, len(documents), batch_size), start=1):
        batch = documents[start : start + batch_size]
        result = bulk_ingest(
            conn,
            batch,
            chunk_entries=chunk_entries,
            embed=embed,
            model_name=settings.embedding_model,
            dim=settings.embedding_dim,
            commit=True,
            force_reembed=force_reembed,
        )
        stats.inserted += result.documents_created
        stats.updated += result.documents_updated
        stats.skipped += result.documents_skipped
        stats.documents_failed += result.documents_failed
        stats.chunks_created += result.chunks_written
        stats.embeddings_generated += result.documents_embedded + result.chunks_embedded
        stats.embedding_failures += max(
            0, (result.documents_written + result.chunks_written)
            - (result.documents_embedded + result.chunks_embedded)
        )
        if result.embedding_error:
            stats.add_error(f"embedding: {result.embedding_error}")
        stats.errors.extend(result.errors)
        if result.embedding_status != "NOT_REQUESTED":
            stats.embedding_status = result.embedding_status
        if progress is not None:
            progress(number, total_batches)

    stats.duration_ms = int((time.perf_counter() - started) * 1000)
    return stats


def load_seed_file(
    conn: psycopg.Connection,
    path: str | Path,
    *,
    embed: bool = True,
    limit: int | None = None,
    store_chunks: bool | None = None,
    force_reembed: bool = False,
) -> IngestStats:
    """Load a seed file, dispatching on extension (``.csv`` or ``.json``)."""

    if Path(path).suffix.lower() == ".csv":
        return load_seed_documents_csv(
            conn,
            path,
            embed=embed,
            limit=limit,
            store_chunks=store_chunks,
            force_reembed=force_reembed,
        )
    return load_seed_documents(
        conn,
        path,
        embed=embed,
        limit=limit,
        store_chunks=store_chunks,
        force_reembed=force_reembed,
    )

