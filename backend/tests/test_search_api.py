"""Tests for ``POST /api/v1/search``.

Everything is stubbed at the ``search_history_detailed`` seam so these run
without a database, matching the hermetic convention of the other backend tests.
"""

from __future__ import annotations

import psycopg
from fastapi.testclient import TestClient

from backend.app.main import app
from retrieval.hybrid_search.search import (
    RetrievalOutcome,
    StageReport,
    StageStatus,
)
from shared.api_contracts.models import HistoryMatch, SearchResponse, SourceType

STUB = "backend.app.services.search_service.search_history_detailed"


def _match(record_id: str, score: float, source: SourceType = SourceType.RCA) -> HistoryMatch:
    return HistoryMatch(
        record_id=record_id,
        title=f"Doc {record_id}",
        source_type=source,
        score=score,
        snippet="connection pool exhausted",
    )


def _outcome() -> RetrievalOutcome:
    return RetrievalOutcome(
        query="connection pool exhausted",
        matches=[
            _match("doc-1", 0.91),
            _match("doc-2", 0.42, SourceType.CONFLUENCE),
        ],
        stages=[
            StageReport(method="vector", candidates=2),
            StageReport(method="keyword", candidates=5),
            StageReport(method="fuzzy", candidates=1),
        ],
        reranker="disabled",
        embedding_backend="pgvector+sentence-transformers/all-MiniLM-L6-v2",
        sources_requested=None,
        sources_searched=["RCA", "CONFLUENCE"],
        fused_candidates=6,
        top_k=10,
        min_score=0.01,
    )


def test_search_returns_ranked_results(monkeypatch):
    monkeypatch.setattr(STUB, lambda *_args, **_kwargs: _outcome())

    with TestClient(app) as client:
        response = client.post("/api/v1/search", json={"query": "connection pool exhausted"})

    assert response.status_code == 200
    payload = response.json()
    parsed = SearchResponse.model_validate(payload)

    assert [result.record_id for result in parsed.results] == ["doc-1", "doc-2"]
    assert parsed.results[0].score == 0.91
    assert parsed.retrieval_methods == ["vector", "keyword", "fuzzy"]
    assert parsed.failures == []
    assert parsed.reranker == "disabled"
    assert parsed.sources_searched == ["RCA", "CONFLUENCE"]
    assert parsed.generated_at is not None
    assert set(payload) >= {"query", "results", "retrieval_methods", "elapsed_ms"}


def test_search_accepts_lowercase_sources(monkeypatch):
    captured: dict = {}

    def fake(query, top_k=None, conn=None, *, investigation_id=None, sources=None,
            document_types=None, data_origins=None, verification_status=None,
            related_bug_id=None, component=None, project_id=None):
        captured["sources"] = sources
        captured["top_k"] = top_k
        captured["project_id"] = project_id
        return _outcome()

    monkeypatch.setattr(STUB, fake)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/search",
            json={"query": "pool exhausted", "sources": ["jira", "rca"], "top_k": 3},
        )

    assert response.status_code == 200
    assert captured["sources"] == ["JIRA", "RCA"]
    assert captured["top_k"] == 3


def test_search_rejects_unknown_source(monkeypatch):
    monkeypatch.setattr(STUB, lambda *_args, **_kwargs: _outcome())

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/search", json={"query": "boom", "sources": ["jira", "pagerduty"]}
        )

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert "pagerduty" in str(error["details"])


def test_search_rejects_empty_query(monkeypatch):
    monkeypatch.setattr(STUB, lambda *_args, **_kwargs: _outcome())

    with TestClient(app) as client:
        response = client.post("/api/v1/search", json={"query": "   "})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_search_rejects_unknown_fields(monkeypatch):
    monkeypatch.setattr(STUB, lambda *_args, **_kwargs: _outcome())

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/search", json={"query": "boom", "limit": 5}
        )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_search_distinguishes_failed_retriever_from_no_matches(monkeypatch):
    outcome = _outcome()
    outcome.stages = [
        StageReport(method="vector", status=StageStatus.FAILED, error="ModelNotFound"),
        StageReport(method="keyword", candidates=5),
        StageReport(method="fuzzy", candidates=1),
    ]
    monkeypatch.setattr(STUB, lambda *_args, **_kwargs: outcome)

    with TestClient(app) as client:
        response = client.post("/api/v1/search", json={"query": "boom"})

    assert response.status_code == 200
    parsed = SearchResponse.model_validate(response.json())

    assert "vector" not in parsed.retrieval_methods
    assert parsed.results  # evidence still returned
    assert any(failure.startswith("vector: ") for failure in parsed.failures)


def test_search_reports_unavailable_sources(monkeypatch):
    outcome = _outcome()
    outcome.sources_requested = ["CONFLUENCE"]
    outcome.sources_searched = []
    outcome.sources_unavailable = {
        "CONFLUENCE": "the Confluence integration is not configured",
    }
    outcome.matches = []
    monkeypatch.setattr(STUB, lambda *_args, **_kwargs: outcome)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/search", json={"query": "boom", "sources": ["confluence"]}
        )

    assert response.status_code == 200
    parsed = SearchResponse.model_validate(response.json())
    assert parsed.results == []
    assert parsed.sources_unavailable["CONFLUENCE"]
    assert any("confluence" in failure.lower() for failure in parsed.failures)


def test_search_returns_503_when_index_is_unreachable(monkeypatch):
    def boom(*_args, **_kwargs):
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setattr(STUB, boom)

    with TestClient(app) as client:
        response = client.post("/api/v1/search", json={"query": "boom"})

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "UPSTREAM_ERROR"
