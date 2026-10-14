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

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "database" / "schema.sql"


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
    """

    conn = psycopg.connect(get_dsn(), connect_timeout=timeout)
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
    return Document(
        source_type=row[1],
        external_id=row[2],
        title=row[3],
        body=row[4],
        source_url=row[5],
        affected_files=list(row[6]) if row[6] else [],
        synthetic=bool(row[7]),
        content_hash=row[8],
    )


def upsert_document(
    conn: psycopg.Connection,
    doc: Document,
    embedding: list[float] | None = None,
) -> str:
    """Insert or update a document by ``(source_type, external_id)``.

    Returns the document id as a string.
    """

    row = conn.execute(
        """
        INSERT INTO indexed_documents
            (source_type, external_id, title, body, source_url, affected_files,
             synthetic, content_hash, embedding)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (source_type, external_id) DO UPDATE SET
            title          = EXCLUDED.title,
            body           = EXCLUDED.body,
            source_url     = EXCLUDED.source_url,
            affected_files = EXCLUDED.affected_files,
            synthetic      = EXCLUDED.synthetic,
            content_hash   = EXCLUDED.content_hash,
            embedding      = EXCLUDED.embedding
        RETURNING id::text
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
            embedding,
        ),
    ).fetchone()
    assert row is not None
    return row[0]


def list_documents(conn: psycopg.Connection) -> list[Document]:
    """Return every indexed document ordered by insertion time."""

    rows = conn.execute(
        """
        SELECT id::text, source_type, external_id, title, body, source_url,
               affected_files, synthetic, content_hash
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
        """
        SELECT id::text, source_type, external_id, title, body, source_url,
               affected_files, synthetic, content_hash
        FROM indexed_documents
        WHERE id = ANY(%s::uuid[])
        """,
        (id_list,),
    ).fetchall()
    return {row[0]: _row_to_document(row) for row in rows}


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
