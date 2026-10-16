"""Confluence page loader.

Safety-first ordering: load exported pages from disk when available (offline,
no credentials), and only fall back to the Confluence REST API when explicit
credentials are configured.

Both paths produce the same :class:`retrieval.models.Document` shape, so what a
hit looks like does not depend on how the page arrived. Exported/demo pages are
synthetic; pages fetched from a live Confluence are not.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from retrieval.config import get_settings
from retrieval.integrations.confluence.client import ConfluenceClient, page_to_document
from retrieval.models import Document


def confluence_configured() -> bool:
    settings = get_settings()
    return bool(
        settings.confluence_base_url
        and settings.confluence_email
        and settings.confluence_api_token
    )


def _page_to_document(page: dict[str, Any], base_url: str | None = None) -> Document:
    return page_to_document(
        page,
        base_url=base_url,
        synthetic=bool(page.get("synthetic", True)),
    )


def load_exported_pages(path: str | Path) -> list[Document]:
    """Load pages from a JSON export (list of page mappings)."""

    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("Confluence export must be a JSON list of pages")
    return [_page_to_document(page) for page in raw]


def fetch_pages(
    *,
    limit: int | None = None,
    spaces: Sequence[str] | None = None,
    cql: str | None = None,
    since: datetime | None = None,
) -> list[Document]:
    """Fetch live pages via the Confluence REST API (requires credentials)."""

    settings = get_settings()
    if not confluence_configured():
        raise RuntimeError("Confluence integration is not configured")
    client = ConfluenceClient()
    return client.fetch_pages(
        spaces=spaces,
        cql=cql,
        since=since,
        limit=limit if limit is not None else settings.confluence_page_limit,
    )
