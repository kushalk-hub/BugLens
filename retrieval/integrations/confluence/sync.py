"""Confluence synchronisation: fetch live pages into the index.

A sync is just "fetch → normalise → :func:`retrieval.indexing.loader.load_documents`",
which reuses the same chunking, embedding, idempotency and statistics path as
seed ingestion. What is Confluence-specific:

* the source filter is a CQL query built from ``CONFLUENCE_SPACES`` / ``CONFLUENCE_CQL``;
* ``since`` gives incremental sync (only pages modified after a timestamp);
* a **full** sync can prune pages that disappeared upstream (marked ``DELETED``
  rather than hard-deleted, so old evidence keeps its provenance).

An incremental sync never prunes: it only ever saw a subset of the space.
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

import psycopg

from retrieval.config import get_settings
from retrieval.db import mark_documents_deleted
from retrieval.indexing.loader import load_documents
from retrieval.ingest.stats import IngestStats
from retrieval.integrations.confluence.client import ConfluenceClient, ConfluenceError
from retrieval.integrations.confluence.loader import load_exported_pages

logger = logging.getLogger(__name__)

SOURCE_SYSTEM = "confluence"


def configured_spaces() -> list[str]:
    """Spaces from ``CONFLUENCE_SPACES`` (comma-separated)."""

    raw = get_settings().confluence_spaces or ""
    return [part.strip() for part in raw.split(",") if part.strip()]


def sync_confluence(
    conn: psycopg.Connection,
    *,
    spaces: list[str] | None = None,
    cql: str | None = None,
    since: datetime | None = None,
    limit: int | None = None,
    full: bool = False,
    prune: bool | None = None,
    store_chunks: bool | None = None,
    force_reembed: bool = False,
    embed: bool = True,
    client: ConfluenceClient | None = None,
) -> IngestStats:
    """Fetch Confluence pages and index them, returning ingestion statistics.

    Args:
        conn: an open connection; this function commits on success.
        spaces: space keys to sync; defaults to ``CONFLUENCE_SPACES``.
        cql: explicit CQL override; defaults to ``CONFLUENCE_CQL`` when set.
        since: only pages modified after this moment (incremental sync).
        limit: stop after this many pages.
        full: ignore ``since`` and treat the fetch as the complete upstream set.
        prune: mark unseen pages ``DELETED``; defaults to ``full``.
        store_chunks: override ``RETRIEVAL_STORE_CHUNKS``.
        force_reembed: regenerate embeddings even when content is unchanged.
        embed: set ``False`` to index text without embeddings.
        client: inject a client (tests use ``httpx.MockTransport``).
    """

    settings = get_settings()
    resolved_spaces = spaces if spaces is not None else configured_spaces()
    resolved_cql = cql or (settings.confluence_cql or None)
    resolved_since = None if full else since
    do_prune = full if prune is None else prune

    active_client = client or ConfluenceClient()
    if not active_client.configured():
        return IngestStats(
            source=SOURCE_SYSTEM,
            errors=[
                "Confluence is not configured (set CONFLUENCE_BASE_URL, "
                "CONFLUENCE_EMAIL and CONFLUENCE_API_TOKEN)"
            ],
        )

    stats = IngestStats(source=SOURCE_SYSTEM)
    try:
        documents = active_client.fetch_pages(
            spaces=resolved_spaces or None,
            cql=resolved_cql,
            since=resolved_since,
            limit=limit,
        )
    except ConfluenceError as exc:
        logger.warning("Confluence sync failed: %s", exc)
        stats.add_error(f"fetch failed: {exc}")
        return stats

    fetched = load_documents(
        conn,
        documents,
        embed=embed,
        store_chunks=store_chunks,
        source=SOURCE_SYSTEM,
        force_reembed=force_reembed,
    )
    stats.merge(fetched)

    if do_prune:
        try:
            stats.deleted = mark_documents_deleted(
                conn,
                source_type="CONFLUENCE",
                keep_external_ids=[doc.external_id for doc in documents],
                source_system=SOURCE_SYSTEM,
            )
        except psycopg.Error as exc:  # pragma: no cover - requires a live DB
            logger.warning("Could not prune deleted Confluence pages: %s", exc)
            stats.add_error(f"prune failed: {exc}")

    conn.commit()
    return stats


def sync_confluence_exported(
    conn: psycopg.Connection,
    page_export: str | Path,
    *,
    store_chunks: bool | None = None,
    force_reembed: bool = False,
    embed: bool = True,
) -> IngestStats:
    """Index Confluence pages from an offline JSON export (no credentials).

    The exported pages use the same :func:`load_documents` path as live syncs, so
    chunking, embedding, idempotency and statistics behave identically — only the
    source of the pages differs. Exported/demo pages stay ``synthetic``.
    """

    stats = IngestStats(source=SOURCE_SYSTEM)
    try:
        documents = load_exported_pages(page_export)
    except (OSError, ValueError) as exc:
        stats.add_error(f"export load failed: {exc}")
        return stats
    if not documents:
        stats.add_error("export contained no pages")
        return stats

    fetched = load_documents(
        conn,
        documents,
        embed=embed,
        store_chunks=store_chunks,
        source=SOURCE_SYSTEM,
        force_reembed=force_reembed,
    )
    stats.merge(fetched)
    conn.commit()
    return stats
