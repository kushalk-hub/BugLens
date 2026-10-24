"""Tests for source-aware evidence wiring: create request -> retrieval -> report."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.app.main import app
from shared.api_contracts.models import ReportResponse, RetrievalDiagnostics

SEARCH_EVIDENCE = "backend.app.services.evidence_service.search_evidence"

BUG = {"title": "Payment total is wrong", "description": "Total ignores the coupon."}


def test_create_investigation_forwards_the_source_filter(monkeypatch):
    captured: dict = {}

    def fake(query, sources=None, project_id=None):
        captured["query"] = query
        captured["sources"] = sources
        captured["project_id"] = project_id
        return [], RetrievalDiagnostics()

    monkeypatch.setattr(SEARCH_EVIDENCE, fake)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/investigations",
            json={**BUG, "sources": ["jira", "rca"]},
        )

    assert response.status_code == 201
    assert captured["sources"] == ["JIRA", "RCA"]
    assert "Payment total is wrong" in captured["query"]


def test_create_investigation_searches_everything_by_default(monkeypatch):
    captured: dict = {}

    def fake(query, sources=None, project_id=None):
        captured["sources"] = sources
        captured["project_id"] = project_id
        return [], RetrievalDiagnostics()

    monkeypatch.setattr(SEARCH_EVIDENCE, fake)

    with TestClient(app) as client:
        response = client.post("/api/v1/investigations", json=BUG)

    assert response.status_code == 201
    assert captured["sources"] is None


def test_create_investigation_rejects_unknown_source(monkeypatch):
    monkeypatch.setattr(SEARCH_EVIDENCE, lambda *_a, **_k: ([], RetrievalDiagnostics()))

    with TestClient(app) as client:
        response = client.post("/api/v1/investigations", json={**BUG, "sources": ["pagerduty"]})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_report_carries_diagnostics_and_explains_missing_evidence(monkeypatch):
    diagnostics = RetrievalDiagnostics(
        retrieval_methods=["keyword", "fuzzy"],
        reranker="lexical_fallback",
        sources_requested=["CONFLUENCE"],
        sources_searched=[],
        sources_unavailable={
            "CONFLUENCE": "no indexed documents and the integration is not configured",
        },
        failures=["vector: ModelNotFound", "CONFLUENCE: not configured"],
        fused_candidates=0,
        returned=0,
        ok=False,
    )
    monkeypatch.setattr(SEARCH_EVIDENCE, lambda *_a, **_k: ([], diagnostics))

    with TestClient(app) as client:
        created = client.post("/api/v1/investigations", json=BUG)
        report_response = client.get(f"/api/v1/investigations/{created.json()['id']}/report")

    assert report_response.status_code == 200
    report = ReportResponse.model_validate(report_response.json())
    joined = " ".join(report.limitations)

    assert report.retrieval is not None
    assert report.retrieval.sources_unavailable == diagnostics.sources_unavailable
    assert "CONFLUENCE" in joined
    assert "vector retriever did not run" in joined
    assert "lexical fallback" in joined
    assert "did not complete successfully" in joined


def test_report_says_when_a_clean_search_found_nothing(monkeypatch):
    diagnostics = RetrievalDiagnostics(
        retrieval_methods=["vector", "keyword", "fuzzy"],
        sources_searched=["RCA"],
        returned=0,
        ok=True,
    )
    monkeypatch.setattr(SEARCH_EVIDENCE, lambda *_a, **_k: ([], diagnostics))

    with TestClient(app) as client:
        created = client.post("/api/v1/investigations", json=BUG)
        report = ReportResponse.model_validate(
            client.get(f"/api/v1/investigations/{created.json()['id']}/report").json()
        )

    assert any("found no matching historical evidence" in line for line in report.limitations)
    assert not any("did not complete successfully" in line for line in report.limitations)


def test_report_records_the_diagnostics_saved_at_creation():
    with TestClient(app) as client:
        created = client.post("/api/v1/investigations", json=BUG)
        report = ReportResponse.model_validate(
            client.get(f"/api/v1/investigations/{created.json()['id']}/report").json()
        )

    # The autouse fixture stubs retrieval with an empty (but successful) outcome.
    assert report.retrieval is not None
    assert report.retrieval.retrieval_methods == []
    assert report.retrieval.ok is True
    assert not any("lexical fallback" in line for line in report.limitations)
