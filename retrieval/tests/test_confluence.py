"""Confluence client + sync tests.

The client is exercised through ``httpx.MockTransport`` so there is no network
access and no retry ever actually sleeps for long (the backoff is capped and the
retry-after header keeps the wait tiny).
"""

from __future__ import annotations

from datetime import UTC, datetime

import httpx
import pytest

from retrieval.integrations.confluence.client import (
    ConfluenceClient,
    ConfluenceError,
    build_cql,
    page_to_document,
)

BASE = "https://example.atlassian.net"


def _page(page_id: str, title: str, body: str = "<p>hello</p>", **extra):
    page = {
        "id": page_id,
        "title": title,
        "status": "current",
        "body": {"storage": {"value": body}},
        "space": {"key": "ENG"},
        "version": {"number": 3, "when": "2026-02-01T10:00:00.000Z"},
        "_links": {"webui": f"/spaces/ENG/pages/{page_id}/{title}"},
        "metadata": {"labels": {"results": [{"name": "rca"}]}},
        "ancestors": [{"id": "1", "title": "Root"}],
    }
    page.update(extra)
    return page


def _client(handler, **kwargs) -> ConfluenceClient:
    return ConfluenceClient(
        base_url=BASE,
        email="bot@example.com",
        api_token="token",
        max_retries=kwargs.pop("max_retries", 1),
        transport=httpx.MockTransport(handler),
        **kwargs,
    )


def test_build_cql_combines_spaces_and_since():
    cql = build_cql(spaces=["ENG", "RCA"], since=datetime(2026, 1, 2, 3, 4, tzinfo=UTC))
    assert cql == 'type = page and space in ("ENG", "RCA") and lastModified >= "2026-01-02 03:04"'


def test_build_cql_prefers_explicit_query():
    assert build_cql(cql="label = 'rca'", spaces=["ENG"]) == "label = 'rca'"


def test_client_reports_when_not_configured():
    client = ConfluenceClient(base_url="", email="", api_token="")
    assert client.configured() is False
    with pytest.raises(ConfluenceError):
        client.fetch_pages()


def test_client_follows_pagination_until_exhausted():
    requests: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(str(request.url))
        if "start=" in str(request.url):
            return httpx.Response(200, json={"results": [_page("2", "Second")]})
        return httpx.Response(
            200,
            json={
                "results": [_page("1", "First")],
                "_links": {
                    "next": "/wiki/rest/api/content?limit=100&start=100&expand=body.storage"
                },
            },
        )

    documents = _client(handler).fetch_pages()
    assert [doc.external_id for doc in documents] == ["1", "2"]
    assert len(requests) == 2


def test_client_retries_on_429_honouring_retry_after():
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        if calls["count"] == 1:
            return httpx.Response(429, headers={"Retry-After": "0"}, json={})
        return httpx.Response(200, json={"results": [_page("1", "First")]})

    documents = _client(handler, max_retries=2).fetch_pages()
    assert calls["count"] == 2
    assert [doc.external_id for doc in documents] == ["1"]


def test_client_raises_after_exhausting_retries():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, headers={"Retry-After": "0"}, json={})

    with pytest.raises(ConfluenceError, match="after 2 attempts"):
        _client(handler, max_retries=1).fetch_pages()


def test_client_fails_fast_on_client_error_other_than_429():
    calls = {"count": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        return httpx.Response(401, text="unauthorized")

    with pytest.raises(ConfluenceError, match="401"):
        _client(handler).fetch_pages()
    assert calls["count"] == 1


def test_client_honours_limit_without_extra_pages():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "results": [_page("1", "First"), _page("2", "Second")],
                "_links": {"next": "/wiki/rest/api/content?start=100"},
            },
        )

    documents = _client(handler).fetch_pages(limit=1)
    assert [doc.external_id for doc in documents] == ["1"]


def test_page_to_document_captures_source_metadata():
    document = page_to_document(_page("77", "Pool exhaustion"), base_url=BASE)

    assert document.source_type == "CONFLUENCE"
    assert document.source_system == "confluence"
    assert document.space_key == "ENG"
    assert document.source_url == f"{BASE}/wiki/spaces/ENG/pages/77/Pool exhaustion"
    assert document.source_modified_at == datetime(2026, 2, 1, 10, 0, tzinfo=UTC)
    assert document.metadata["version"] == 3
    assert document.metadata["labels"] == ["rca"]
    assert document.synthetic is False


def test_page_to_document_falls_back_to_constructed_url():
    page = _page("88", "No link")
    page.pop("_links")
    document = page_to_document(page, base_url=BASE)
    assert document.source_url == f"{BASE}/wiki/pages/88"


def test_exported_pages_remain_synthetic():
    from retrieval.integrations.confluence.loader import _page_to_document

    document = _page_to_document({"id": "1", "title": "Demo", "body": "text"})
    assert document.synthetic is True


def test_storage_html_flattens_to_named_sections():
    from retrieval.indexing.chunker import chunk_sections_with_headings
    from retrieval.integrations.confluence.client import _storage_to_text

    storage = (
        "<h1>Runbook</h1><p>Overview of totals.</p>"
        "<h2>Root cause</h2><p>The coupon used the pre-discount subtotal.</p>"
        "<h2>Resolution</h2><p>Apply the coupon after the discount.</p>"
    )
    text = _storage_to_text(storage)
    assert "<" not in text and ">" not in text
    entries = chunk_sections_with_headings(text, max_chars=800)
    headings = [heading for _, heading in entries if heading]
    assert "Runbook" in headings
    assert "Root cause" in headings
    assert "Resolution" in headings


def test_sync_reports_configuration_problem_without_touching_the_database():
    from retrieval.integrations.confluence.sync import sync_confluence

    stats = sync_confluence(None, client=ConfluenceClient(base_url="", email="", api_token=""))

    assert stats.ok is False
    assert stats.status == "FAILED"
    assert any("not configured" in error for error in stats.errors)


def test_sync_reports_fetch_failure_instead_of_raising():
    from retrieval.integrations.confluence.sync import sync_confluence

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, text="nope")

    stats = sync_confluence(None, client=_client(handler))

    assert stats.ok is False
    assert any("fetch failed" in error for error in stats.errors)

