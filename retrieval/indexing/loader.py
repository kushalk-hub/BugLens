"""Load and normalise historical documents into PostgreSQL.

Preserves provenance (``source_url``, ``external_id``), marks generated demo
data ``synthetic = true``, deduplicates by ``(source_type, external_id)`` and
computes a content hash for idempotent re-indexing.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import psycopg

from retrieval.db import upsert_document
from retrieval.embeddings.embed import (
    embed_texts,
    embeddings_enabled,
    sentence_transformers_available,
)
from retrieval.indexing.enrichment import enrich_record_body
from retrieval.models import Document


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
) -> Document:
    """Build a :class:`Document`, computing its content hash."""

    title = title.strip()
    body = body.strip()
    return Document(
        source_type=source_type,
        external_id=str(external_id),
        title=title,
        body=body,
        source_url=source_url,
        affected_files=list(affected_files or []),
        synthetic=synthetic,
        content_hash=content_hash(f"{title}\n{body}"),
    )


def _embedding_text(doc: Document) -> str:
    return f"{doc.title}\n{doc.body}"


def load_documents(
    conn: psycopg.Connection,
    docs: list[Document],
    *,
    embed: bool = True,
) -> int:
    """Upsert documents, optionally computing embeddings. Returns the count."""

    embeddings: list[list[float]] | None = None
    if embed and embeddings_enabled() and sentence_transformers_available() and docs:
        embeddings = embed_texts([_embedding_text(doc) for doc in docs])

    for index, doc in enumerate(docs):
        if not doc.content_hash:
            doc.content_hash = content_hash(f"{doc.title}\n{doc.body}")
        vector = embeddings[index] if embeddings is not None else None
        upsert_document(conn, doc, embedding=vector)

    conn.commit()
    return len(docs)


def _document_from_mapping(item: dict[str, Any]) -> Document:
    return normalize(
        source_type=str(item["source_type"]),
        external_id=str(item["external_id"]),
        title=str(item.get("title") or ""),
        body=enrich_record_body(item),
        source_url=item.get("source_url"),
        affected_files=item.get("affected_files"),
        synthetic=item.get("synthetic", True),
    )


def load_seed_documents(
    conn: psycopg.Connection, path: str | Path, *, embed: bool = True, limit: int | None = None
) -> int:
    """Load documents from a JSON seed file (list of mappings)."""

    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("seed file must contain a JSON list of documents")
    if limit is not None:
        raw = raw[:limit]
    docs = [_document_from_mapping(item) for item in raw]
    return load_documents(conn, docs, embed=embed)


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


def _document_from_csv_row(row: dict[str, Any]) -> Document:
    return normalize(
        source_type=str(row["source_type"]).strip(),
        external_id=str(row["external_id"]).strip(),
        title=str(row.get("title") or "").strip(),
        body=enrich_record_body(row),
        source_url=(str(row["source_url"]).strip() or None) if row.get("source_url") else None,
        affected_files=_split_files(row.get("affected_files")),
        synthetic=_as_bool(row.get("synthetic"), default=True),
    )


def load_seed_documents_csv(
    conn: psycopg.Connection, path: str | Path, *, embed: bool = True, limit: int | None = None
) -> int:
    """Load documents from a CSV with the ``Document`` column shape."""

    docs: list[Document] = []
    csv.field_size_limit(16 * 1024 * 1024)
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if not row.get("external_id"):
                continue
            docs.append(_document_from_csv_row(row))
            if limit is not None and len(docs) >= limit:
                break
    return load_documents(conn, docs, embed=embed)


def load_seed_file(
    conn: psycopg.Connection,
    path: str | Path,
    *,
    embed: bool = True,
    limit: int | None = None,
) -> int:
    """Load a seed file, dispatching on extension (``.csv`` or ``.json``)."""

    if Path(path).suffix.lower() == ".csv":
        return load_seed_documents_csv(conn, path, embed=embed, limit=limit)
    return load_seed_documents(conn, path, embed=embed, limit=limit)
