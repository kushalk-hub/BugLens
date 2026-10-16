"""Confluence integration package (client, offline loader, sync)."""

from retrieval.integrations.confluence.client import (
    ConfluenceClient,
    ConfluenceError,
    build_cql,
    page_to_document,
)
from retrieval.integrations.confluence.loader import (
    confluence_configured,
    fetch_pages,
    load_exported_pages,
)
from retrieval.integrations.confluence.sync import configured_spaces, sync_confluence

__all__ = [
    "ConfluenceClient",
    "ConfluenceError",
    "build_cql",
    "page_to_document",
    "confluence_configured",
    "fetch_pages",
    "load_exported_pages",
    "configured_spaces",
    "sync_confluence",
]
