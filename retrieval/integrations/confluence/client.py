"""Confluence REST client.

Only ever constructed when credentials are configured; nothing here runs at
import time or during a search. The client is deliberately small but honest:

* **CQL** — pages are selected with a real query (``space in (...)``,
  ``type = page``, ``lastModified >= ...``), not "the first page of everything".
* **Pagination** — follows Confluence's ``_links.next`` cursor to exhaustion.
* **Retries** — 429 and 5xx are retried with exponential backoff, honouring
  ``Retry-After`` when the server sends it. 4xx other than 429 fails fast.
* **Metadata** — space key, version number/when, labels and ancestors are kept,
  so a hit can be attributed to a space and incremental sync is possible.

Pages fetched from a live Confluence are *not* synthetic, unlike the seed and
exported demo pages.
"""

from __future__ import annotations

import html
import logging
import re
import time
from collections.abc import Iterator, Sequence
from datetime import UTC, datetime
from typing import Any
from urllib.parse import parse_qsl

import httpx

from retrieval.config import get_settings
from retrieval.indexing.loader import normalize
from retrieval.models import Document

logger = logging.getLogger(__name__)

RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
MAX_BACKOFF_SECONDS = 30.0
PAGE_SIZE = 100
_EXPAND = "body.storage,version,space,metadata.labels,ancestors"

# Best-effort Confluence storage-format → plain text. Storage markup is
# well-formed XHTML, so a small tag-aware pass is enough (and avoids an extra
# dependency). Headings become Markdown lines so section chunking can name them.
_HEADING_TAG = re.compile(r"<h([1-6])[^>]*>(.*?)</h\1>", re.IGNORECASE | re.DOTALL)
_BLOCK_TAG = re.compile(
    r"</(?:p|div|li|ul|ol|tr|table|blockquote|ac:rich-text-body)>", re.IGNORECASE
)
_BR_TAG = re.compile(r"<br\s*/?>", re.IGNORECASE)
_ANY_TAG = re.compile(r"<[^>]+>")
_BLANK_LINES = re.compile(r"\n{3,}")


def _storage_to_text(storage: str) -> str:
    """Flatten Confluence storage HTML to text, preserving headings/blocks.

    Structural breaks (headings, paragraphs, list/table rows) become blank lines
    so :func:`retrieval.indexing.chunker.chunk_sections_with_headings` can split
    a page into named sections instead of one undifferentiated blob.
    """

    if not storage or "<" not in storage:
        return storage or ""

    def _heading(match: re.Match[str]) -> str:
        text = html.unescape(_ANY_TAG.sub("", match.group(2))).strip()
        return f"\n\n## {text}\n\n" if text else "\n\n"

    text = _HEADING_TAG.sub(_heading, storage)
    text = _BR_TAG.sub("\n", text)
    text = _BLOCK_TAG.sub("\n\n", text)
    text = _ANY_TAG.sub("", text)
    text = html.unescape(text)
    text = _BLANK_LINES.sub("\n\n", text)
    return text.strip()

# A path the client can request regardless of whether Confluence reports it
# relative to the host ("/wiki/rest/api/...") or to the web context ("/rest/api/...").
_API_PREFIX = "/wiki/rest/api"


class ConfluenceError(RuntimeError):
    """Confluence is unreachable, misconfigured, or returned an error."""


def build_cql(
    *,
    spaces: Sequence[str] | None = None,
    cql: str | None = None,
    since: datetime | None = None,
    extra: str | None = None,
) -> str | None:
    """Compose a CQL query.

    An explicit ``cql`` wins outright. Otherwise the clauses are ANDed together;
    ``None`` is returned only when nothing at all was requested (the caller then
    fetches without a CQL filter).
    """

    if cql and cql.strip():
        return cql.strip()

    clauses = ["type = page"]
    cleaned = [space.strip() for space in (spaces or ()) if space and space.strip()]
    if cleaned:
        quoted = ", ".join(f'"{space}"' for space in cleaned)
        clauses.append(f"space in ({quoted})")
    if since is not None:
        moment = since if since.tzinfo else since.replace(tzinfo=UTC)
        clauses.append(f'lastModified >= "{moment.astimezone(UTC):%Y-%m-%d %H:%M}"')
    if extra and extra.strip():
        clauses.append(extra.strip())
    return " and ".join(clauses)


def _storage_body(page: dict[str, Any]) -> str:
    body = page.get("body")
    if isinstance(body, dict):
        storage = body.get("storage") or {}
        if isinstance(storage, dict) and storage.get("value"):
            return str(storage["value"])
        for view in ("view", "editor"):
            section = body.get(view) or {}
            if isinstance(section, dict) and section.get("value"):
                return str(section["value"])
        return ""
    return str(body or "")


def _page_url(page: dict[str, Any], base_url: str | None) -> str | None:
    links = page.get("_links") or {}
    webui = links.get("webui")
    if webui:
        if webui.startswith("http"):
            return webui
        if base_url:
            return f"{base_url.rstrip('/')}/wiki{webui}"
        return webui
    page_id = str(page.get("id") or "").strip()
    if base_url and page_id:
        return f"{base_url.rstrip('/')}/wiki/pages/{page_id}"
    return None


def page_to_document(
    page: dict[str, Any], *, base_url: str | None = None, synthetic: bool = False
) -> Document:
    """Normalise a Confluence page payload into a :class:`Document`."""

    version = page.get("version") or {}
    space = page.get("space") or {}
    labels_block = (page.get("metadata") or {}).get("labels") or {}
    labels = [
        str(label["name"])
        for label in labels_block.get("results") or []
        if isinstance(label, dict) and label.get("name")
    ]
    ancestors = [
        {"id": str(item.get("id")), "title": item.get("title")}
        for item in page.get("ancestors") or []
        if isinstance(item, dict)
    ]
    space_key = space.get("key") if isinstance(space, dict) else None

    return normalize(
        source_type="CONFLUENCE",
        external_id=str(page.get("id") or ""),
        title=str(page.get("title") or ""),
        body=_storage_to_text(_storage_body(page)),
        source_url=_page_url(page, base_url),
        affected_files=page.get("affected_files") or [],
        synthetic=synthetic,
        space_key=space_key,
        component=space_key,
        metadata={
            "version": version.get("number"),
            "labels": labels,
            "ancestors": ancestors,
            "page_status": page.get("status"),
        },
        source_modified_at=version.get("when"),
    )


def _normalize_api_path(path: str) -> str:
    """Make a ``_links`` path requestable against the Confluence host."""

    if path.startswith(_API_PREFIX):
        return path
    if path.startswith("/rest/api"):
        return _API_PREFIX + path[len("/rest/api") :]
    return path


class ConfluenceClient:
    """Minimal Confluence REST client with retries and pagination."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        email: str | None = None,
        api_token: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        verify_ssl: bool | None = None,
        page_limit: int | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.confluence_base_url or "").rstrip("/")
        self.email = email or settings.confluence_email or ""
        self.api_token = api_token or settings.confluence_api_token or ""
        self.timeout = timeout if timeout is not None else settings.confluence_request_timeout
        self.max_retries = (
            max_retries if max_retries is not None else settings.confluence_max_retries
        )
        self.verify_ssl = (
            verify_ssl if verify_ssl is not None else settings.confluence_verify_ssl
        )
        self.page_limit = page_limit or settings.confluence_page_limit
        self._transport = transport

    def configured(self) -> bool:
        return bool(self.base_url and self.email and self.api_token)

    def _client(self) -> httpx.Client:
        return httpx.Client(
            base_url=self.base_url,
            auth=(self.email, self.api_token),
            timeout=self.timeout,
            verify=self.verify_ssl,
            headers={"Accept": "application/json"},
            transport=self._transport,
        )

    def _get(self, client: httpx.Client, path: str, params: dict[str, Any] | None) -> dict:
        """GET with retry/backoff. Raises :class:`ConfluenceError` on failure."""

        delay = 1.0
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            if attempt:
                time.sleep(delay)
                delay = min(delay * 2, MAX_BACKOFF_SECONDS)
            try:
                response = client.get(path, params=params)
            except httpx.HTTPError as exc:
                last_error = exc
                logger.warning("Confluence request error (%s); retrying", exc)
                continue

            if response.status_code in RETRY_STATUSES:
                last_error = ConfluenceError(f"Confluence returned {response.status_code}")
                delay = self._retry_after(response, delay)
                logger.warning(
                    "Confluence %s; retrying in %.1fs", response.status_code, delay
                )
                continue
            if response.status_code >= 400:
                raise ConfluenceError(
                    f"Confluence returned {response.status_code}: {response.text[:200]}"
                )
            try:
                payload = response.json()
            except ValueError as exc:  # pragma: no cover - malformed upstream body
                raise ConfluenceError("Confluence returned a non-JSON response") from exc
            if not isinstance(payload, dict):
                raise ConfluenceError("Confluence returned an unexpected response shape")
            return payload

        raise ConfluenceError(
            f"Confluence request failed after {self.max_retries + 1} attempts: {last_error}"
        )

    @staticmethod
    def _retry_after(response: httpx.Response, fallback: float) -> float:
        header = response.headers.get("Retry-After", "").strip()
        if header:
            try:
                return min(max(float(header), 0.0), MAX_BACKOFF_SECONDS)
            except ValueError:
                pass
        return fallback

    def iter_pages(
        self,
        *,
        spaces: Sequence[str] | None = None,
        cql: str | None = None,
        since: datetime | None = None,
        limit: int | None = None,
    ) -> Iterator[dict[str, Any]]:
        """Yield raw page payloads, following the ``_links.next`` cursor."""

        if not self.configured():
            raise ConfluenceError("Confluence integration is not configured")

        query = build_cql(spaces=spaces, cql=cql, since=since)
        params: dict[str, Any] | None = {
            "limit": min(self.page_limit, PAGE_SIZE),
            "expand": _EXPAND,
        }
        if query:
            params["cql"] = query

        fetched = 0
        path = f"{_API_PREFIX}/content"
        with self._client() as client:
            while True:
                payload = self._get(client, path, params)
                results = payload.get("results") or []
                for item in results:
                    if not isinstance(item, dict):
                        continue
                    yield item
                    fetched += 1
                    if limit is not None and fetched >= limit:
                        return

                next_link = ((payload.get("_links") or {}).get("next")) or ""
                if not results or not next_link:
                    return
                path, _, raw_query = next_link.partition("?")
                path = _normalize_api_path(path)
                params = dict(parse_qsl(raw_query)) or None

    def fetch_pages(
        self,
        *,
        spaces: Sequence[str] | None = None,
        cql: str | None = None,
        since: datetime | None = None,
        limit: int | None = None,
    ) -> list[Document]:
        """Fetch pages and normalise them into documents."""

        return [
            page_to_document(page, base_url=self.base_url, synthetic=False)
            for page in self.iter_pages(spaces=spaces, cql=cql, since=since, limit=limit)
        ]

    def fetch_page(self, page_id: str) -> Document:
        """Fetch one page by id (useful for spot checks and tests)."""

        if not self.configured():
            raise ConfluenceError("Confluence integration is not configured")
        with self._client() as client:
            payload = self._get(
                client,
                f"{_API_PREFIX}/content/{page_id}",
                {"expand": _EXPAND},
            )
        return page_to_document(payload, base_url=self.base_url, synthetic=False)


def iter_confluence_pages(
    *, spaces: Sequence[str] | None = None, cql: str | None = None, since: datetime | None = None
) -> Iterator[dict[str, Any]]:
    """Module-level convenience wrapper over :meth:`ConfluenceClient.iter_pages`."""

    yield from ConfluenceClient().iter_pages(spaces=spaces, cql=cql, since=since)
