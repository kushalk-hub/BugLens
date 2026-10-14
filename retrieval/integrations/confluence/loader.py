"""Confluence page loader.

Safety-first ordering: load exported pages from disk when available (offline,
no credentials), and only fall back to the Confluence REST API when explicit
credentials are configured.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx

from retrieval.config import get_settings
from retrieval.indexing.loader import normalize
from retrieval.models import Document


def confluence_configured() -> bool:
    settings = get_settings()
    return bool(
        settings.confluence_base_url
        and settings.confluence_email
        and settings.confluence_api_token
    )


def _page_to_document(page: dict[str, Any], base_url: str | None = None) -> Document:
    page_id = str(page.get("id", ""))
    title = page.get("title", "")
    body = page.get("body")
    if isinstance(body, dict):
        body = body.get("storage", {}).get("value") or body.get("view", {}).get("value") or ""
    url = page.get("url")
    if not url and base_url:
        url = f"{base_url.rstrip('/')}/pages/{page_id}"
    return normalize(
        source_type="CONFLUENCE",
        external_id=page_id,
        title=title,
        body=str(body or ""),
        source_url=url,
        affected_files=page.get("affected_files") or [],
        synthetic=bool(page.get("synthetic", True)),
    )


def load_exported_pages(path: str | Path) -> list[Document]:
    """Load pages from a JSON export (list of page mappings)."""

    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("Confluence export must be a JSON list of pages")
    return [_page_to_document(page) for page in raw]


def fetch_pages(*, limit: int = 25) -> list[Document]:
    """Fetch pages via the Confluence REST API (requires credentials)."""

    settings = get_settings()
    if not confluence_configured():
        raise RuntimeError("Confluence integration is not configured")
    response = httpx.get(
        f"{settings.confluence_base_url.rstrip('/')}/wiki/rest/api/content",
        params={"limit": limit, "expand": "body.storage"},
        auth=(settings.confluence_email or "", settings.confluence_api_token or ""),
        timeout=30.0,
    )
    response.raise_for_status()
    results = response.json().get("results", [])
    return [_page_to_document(page, settings.confluence_base_url) for page in results]
