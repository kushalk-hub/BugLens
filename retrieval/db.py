"""PostgreSQL + pgvector access layer for retrieval.

The database schema is owned by ``database/schema.sql`` (PostgreSQL 16). This
module is the only place retrieval opens connections; everything else uses the
helpers here so the storage engine can evolve behind a stable surface.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import psycopg
from pgvector.psycopg import register_vector
from psycopg.types.json import Jsonb

from retrieval.config import get_settings
from retrieval.models import Document
from shared.errors import BugLensError, ErrorCode

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "database" / "schema.sql"

# Every column needed to rebuild a Document. Shared by the SELECT helpers so a
# new column is added once, not in three places.
_DOCUMENT_COLUMNS = """
    id::text, source_type, external_id, title, body, source_url,
    affected_files, synthetic, content_hash,
    source_system, space_key, project_key, component, metadata,
    source_modified_at, last_indexed_at,
    indexing_status, embedding_status, embedding_model, embedding_dim, chunk_count,
    document_type, data_origin, verification_status, related_bug_id, source_uri,
    ingest_batch
"""



def get_dsn() -> str:
    """Return a libpq-style DSN.

    Accepts the SQLAlchemy-style ``postgresql+psycopg://`` form used in
    ``.env.example`` and normalises it for ``psycopg``.
    """

    dsn = get_settings().database_url
    for prefix in ("postgresql+psycopg://", "postgresql+psycopg2://"):
        if dsn.startswith(prefix):
            dsn = "postgresql://" + dsn[len(prefix) :]
            break
    return dsn


def connect(timeout: int = 5) -> psycopg.Connection:
    """Open a connection with the pgvector adaptor registered.

    ``timeout`` (seconds) bounds the initial connection attempt so callers fail
    fast — and tests skip — instead of hanging when PostgreSQL is unreachable.

    Raises ``BugLensError`` if the DSN is a SQLite URL, since psycopg only
    supports PostgreSQL. Callers should catch this and report retrieval
    unavailable honestly.
    """

    dsn = get_dsn()
    if not (dsn.startswith("postgresql://") or dsn.startswith("postgres://")):
        raise BugLensError(
            ErrorCode.INTERNAL_ERROR,
            "Retrieval requires PostgreSQL; the configured DATABASE_URL is not a "
            "PostgreSQL DSN. Set DATABASE_URL to a postgresql+psycopg:// URL, or "
            "run without retrieval (history matches will be empty).",
        )
    conn = psycopg.connect(dsn, connect_timeout=timeout)
    register_vector(conn)
    return conn


@contextmanager
def connection() -> Iterator[psycopg.Connection]:
    """Context manager that always closes the connection."""

    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


def ensure_schema(conn: psycopg.Connection | None = None) -> None:
    """Apply ``database/schema.sql`` (idempotent; safe on a fresh DB)."""

    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    if conn is None:
        with connection() as own:
            own.execute(sql)
            own.commit()
        return
    conn.execute(sql)
    conn.commit()


def _row_to_document(row: tuple[Any, ...]) -> Document:
    synthetic = bool(row[7])
    return Document(
        source_type=row[1],
        external_id=row[2],
        title=row[3],
        body=row[4],
        source_url=row[5],
        affected_files=list(row[6]) if row[6] else [],
        synthetic=synthetic,
        content_hash=row[8],
        source_system=row[9] or "",
        space_key=row[10],
        project_key=row[11],
        component=row[12],
        metadata=dict(row[13] or {}),
        source_modified_at=row[14],
        document_type=row[21],
        data_origin=row[22] or ("synthetic" if synthetic else "real"),
        verification_status=row[23],
        related_bug_id=row[24],
        source_uri=row[25],
        ingest_batch=row[26],
    )


def upsert_document_with_status(
    conn: psycopg.Connection,
    doc: Document,
    embedding: list[float] | None = None,
    *,
    embedding_status: str = "UNKNOWN",
    embedding_model: str | None = None,
    embedding_dim: int | None = None,
    indexing_status: str = "INDEXED",
    chunk_count: int = 0,
    overwrite_embedding: bool | None = None,
) -> tuple[str, bool]:
    """Insert or update by ``(source_type, external_id)``.

    Returns ``(document_id, created)`` so ingestion can report insert vs update
    instead of lumping them together.

    ``overwrite_embedding`` controls whether the stored vector is replaced.
    Defaults to "replace when a vector was supplied". Callers pass ``False``
    when embedding failed or was skipped, so a previously generated vector is
    never destroyed by a failed re-embedding run.
    """

    if overwrite_embedding is None:
        overwrite_embedding = embedding is not None

    # data_origin is the authoritative provenance marker. When it is not set
    # explicitly it is derived from `synthetic`, so a record can never claim
    # to be real history while being flagged synthetic (or vice versa).
    data_origin = doc.data_origin or ("synthetic" if doc.synthetic else "real")

    row = conn.execute(
        """
        INSERT INTO indexed_documents
            (source_type, external_id, title, body, source_url, affected_files,
             synthetic, content_hash, source_system, space_key, project_key,
             component, metadata, source_modified_at, last_indexed_at,
             indexing_status, embedding_status, embedding_model, embedding_dim,
             chunk_count, embedding,
             document_type, data_origin, verification_status, related_bug_id,
             source_uri, ingest_batch)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, now(),
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (source_type, external_id) DO UPDATE SET
            title            = EXCLUDED.title,
            body             = EXCLUDED.body,
            source_url       = EXCLUDED.source_url,
            affected_files   = EXCLUDED.affected_files,
            synthetic        = EXCLUDED.synthetic,
            content_hash     = EXCLUDED.content_hash,
            source_system    = EXCLUDED.source_system,
            space_key        = EXCLUDED.space_key,
            project_key      = EXCLUDED.project_key,
            component        = EXCLUDED.component,
            metadata         = EXCLUDED.metadata,
            source_modified_at = EXCLUDED.source_modified_at,
            last_indexed_at  = now(),
            indexing_status  = EXCLUDED.indexing_status,
            embedding_status = EXCLUDED.embedding_status,
            embedding_model  = EXCLUDED.embedding_model,
            embedding_dim    = EXCLUDED.embedding_dim,
            chunk_count      = EXCLUDED.chunk_count,
            embedding        = CASE WHEN %s THEN EXCLUDED.embedding
                                    ELSE indexed_documents.embedding END,
            document_type    = EXCLUDED.document_type,
            data_origin      = EXCLUDED.data_origin,
            verification_status = EXCLUDED.verification_status,
            related_bug_id   = EXCLUDED.related_bug_id,
            source_uri       = EXCLUDED.source_uri,
            ingest_batch     = EXCLUDED.ingest_batch
        RETURNING id::text, (xmax = 0) AS created
        """,
        (
            doc.source_type,
            doc.external_id,
            doc.title,
            doc.body,
            doc.source_url,
            doc.affected_files,
            doc.synthetic,
            doc.content_hash,
            doc.source_system,
            doc.space_key,
            doc.project_key,
            doc.component,
            Jsonb(doc.metadata),
            doc.source_modified_at,
            indexing_status,
            embedding_status,
            embedding_model,
            embedding_dim,
            chunk_count,
            embedding,
            doc.document_type,
            data_origin,
            doc.verification_status,
            doc.related_bug_id,
            doc.source_uri,
            doc.ingest_batch,
            overwrite_embedding,
        ),
    ).fetchone()
    assert row is not None
    return row[0], bool(row[1])


def upsert_document(
    conn: psycopg.Connection,
    doc: Document,
    embedding: list[float] | None = None,
) -> str:
    """Insert or update a document by ``(source_type, external_id)``.

    Returns the document id as a string.
    """

    return upsert_document_with_status(conn, doc, embedding)[0]


def list_documents(conn: psycopg.Connection) -> list[Document]:
    """Return every indexed document ordered by insertion time."""

    rows = conn.execute(
        f"""
        SELECT {_DOCUMENT_COLUMNS}
        FROM indexed_documents
        ORDER BY created_at
        """
    ).fetchall()
    return [_row_to_document(r) for r in rows]


def fetch_documents_by_ids(
    conn: psycopg.Connection, ids: Iterable[str]
) -> dict[str, Document]:
    """Return ``{id: Document}`` for the given ids (missing ids omitted)."""

    id_list = [str(i) for i in ids]
    if not id_list:
        return {}
    rows = conn.execute(
        f"""
        SELECT {_DOCUMENT_COLUMNS}
        FROM indexed_documents
        WHERE id = ANY(%s::uuid[])
        """,
        (id_list,),
    ).fetchall()
    return {row[0]: _row_to_document(row) for row in rows}


def mark_documents_deleted(
    conn: psycopg.Connection,
    *,
    source_type: str,
    keep_external_ids: Iterable[str],
    source_system: str | None = None,
) -> int:
    """Flag documents that no longer exist upstream as ``DELETED``.

    Intended for a *full* sync only: an incremental sync that fetched a subset
    would otherwise delete everything it did not look at. ``keep_external_ids``
    is the set that was seen upstream on this run; anything else for the source
    is marked ``DELETED`` (never hard-deleted, so provenance survives).

    Returns the number of documents marked. The caller owns the transaction.
    """

    keep = [str(value) for value in keep_external_ids]
    extra = " AND source_system = %s" if source_system else ""
    params: list[Any] = [source_type, keep]
    if source_system:
        params.append(source_system)
    rows = conn.execute(
        f"""
        UPDATE indexed_documents
        SET indexing_status = 'DELETED', last_indexed_at = now()
        WHERE source_type = %s
          AND indexing_status <> 'DELETED'
          AND NOT (external_id = ANY(%s::text[])){extra}
        RETURNING id
        """,
        params,
    ).fetchall()
    return len(rows)


def start_embedding_run(conn: psycopg.Connection, *, model: str, dim: int) -> str:
    """Record the start of an embedding/re-embedding batch; returns the run id."""

    row = conn.execute(
        """
        INSERT INTO embedding_runs (model, dim) VALUES (%s, %s) RETURNING id::text
        """,
        (model, dim),
    ).fetchone()
    assert row is not None
    return row[0]


def finish_embedding_run(
    conn: psycopg.Connection,
    run_id: str,
    *,
    status: str,
    seen: int,
    embedded: int,
    failed: int,
    error: str | None = None,
) -> None:
    """Close an embedding run with its final counters."""

    conn.execute(
        """
        UPDATE embedding_runs
           SET status = %s, documents_seen = %s, documents_embedded = %s,
               documents_failed = %s, error = %s, finished_at = now()
         WHERE id = %s::uuid
        """,
        (status, seen, embedded, failed, error, run_id),
    )


def documents_needing_embedding(
    conn: psycopg.Connection,
    *,
    model: str,
    dim: int | None = None,
    limit: int | None = None,
    force: bool = False,
    include_missing_chunks: bool = False,
) -> list[str]:
    """Ids of documents whose stored embedding is missing, stale or failed.

    "Stale" means the vector was produced by a different model (or dimension),
    which is exactly when re-embedding is required. When
    ``include_missing_chunks`` is set, a document is also selected when it has
    section chunks that are still without a vector, so a reindex repairs chunk
    embeddings too (not just the document-level vector).
    """

    if force:
        condition = "true"
    else:
        condition = """
            embedding IS NULL
            OR embedding_status <> 'EMBEDDED'
            OR embedding_model IS DISTINCT FROM %s
            OR (embedding_dim IS DISTINCT FROM %s AND %s IS NOT NULL)
        """
        if include_missing_chunks:
            condition += """
            OR EXISTS (
                SELECT 1 FROM document_chunks dc
                WHERE dc.document_id = indexed_documents.id
                  AND dc.embedding IS NULL
            )
            """
    sql = f"""
        SELECT id::text
        FROM indexed_documents
        WHERE {condition}
        ORDER BY last_indexed_at
        {"LIMIT %s" if limit is not None else ""}
    """
    params: list[Any] = [] if force else [model, dim, dim]
    if limit is not None:
        params.append(limit)
    return [row[0] for row in conn.execute(sql, params).fetchall()]


def fetch_document_texts_by_ids(
    conn: psycopg.Connection, ids: Iterable[str]
) -> dict[str, tuple[str, str]]:
    """Return ``{id: (title, body)}`` for embedding (missing ids omitted)."""

    id_list = [str(i) for i in ids]
    if not id_list:
        return {}
    rows = conn.execute(
        """
        SELECT id::text, title, body FROM indexed_documents WHERE id = ANY(%s::uuid[])
        """,
        (id_list,),
    ).fetchall()
    return {row[0]: (row[1], row[2]) for row in rows}


def apply_embedding(
    conn: psycopg.Connection,
    *,
    document_id: str,
    vector: list[float] | None,
    status: str,
    model: str,
    dim: int,
    chunk_count: int | None = None,
) -> None:
    """Record one document's embedding outcome (vector may be ``None``).

    ``chunk_count`` (when given) keeps ``indexed_documents.chunk_count`` in sync
    with the chunk store; ``None`` leaves the existing value untouched.
    """

    if chunk_count is None:
        conn.execute(
            """
            UPDATE indexed_documents
               SET embedding = %s, embedding_status = %s,
                   embedding_model = %s, embedding_dim = %s, last_indexed_at = now()
             WHERE id = %s::uuid
            """,
            (vector, status, model, dim, document_id),
        )
        return

    conn.execute(
        """
        UPDATE indexed_documents
           SET embedding = %s, embedding_status = %s,
               embedding_model = %s, embedding_dim = %s, chunk_count = %s,
               last_indexed_at = now()
         WHERE id = %s::uuid
        """,
        (vector, status, model, dim, chunk_count, document_id),
    )


def insert_source_reference(
    conn: psycopg.Connection,
    *,
    investigation_id: str,
    document_id: str | None,
    source_type: str,
    external_id: str | None,
    source_url: str | None,
    snippet: str,
    score: float,
) -> None:
    """Persist one retrieved-reference row for an investigation."""

    conn.execute(
        """
        INSERT INTO source_references
            (investigation_id, document_id, source_type, external_id,
             source_url, snippet, score)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (
            investigation_id,
            document_id,
            source_type,
            external_id,
            source_url,
            snippet,
            score,
        ),
    )


def insert_webhook_event(
    conn: psycopg.Connection,
    *,
    provider: str,
    external_event_id: str,
    event_type: str | None,
    payload: dict[str, Any],
    signature_valid: bool,
) -> tuple[bool, bool]:
    """Store a webhook event idempotently.

    Returns ``(accepted, duplicate)``. A duplicate delivery inserts nothing and
    returns ``(False, True)``.
    """

    row = conn.execute(
        """
        INSERT INTO webhook_events
            (provider, external_event_id, event_type, payload, signature_valid)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (provider, external_event_id) DO NOTHING
        RETURNING id::text
        """,
        (
            provider,
            external_event_id,
            event_type,
            Jsonb(json.loads(json.dumps(payload))),
            signature_valid,
        ),
    ).fetchone()
    conn.commit()
    if row is None:
        return (False, True)
    return (True, False)
