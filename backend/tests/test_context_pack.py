from fastapi.testclient import TestClient

from backend.app.main import app
from shared.api_contracts.models import HistoryMatch, RetrievalDiagnostics
from shared.enums.status import SourceType


def test_report_returns_persisted_typed_context_pack(monkeypatch, repository):
    evidence = HistoryMatch(
        record_id="BUG-42",
        title="Connection pool exhaustion",
        source_type=SourceType.RCA,
        score=0.84,
        snippet="The pool was not returned after an exception.",
        source_url="https://example.test/rca/42",
        synthetic=False,
    )
    monkeypatch.setattr(
        "backend.app.services.evidence_service.search_evidence",
        lambda *_args, **_kwargs: ([evidence], RetrievalDiagnostics(ok=True)),
    )

    with TestClient(app) as client:
        created = client.post(
            "/api/v1/investigations",
            json={"title": "Pool leak", "description": "Pool is exhausted after errors."},
        )
        assert created.status_code == 201
        report = client.get(f"/api/v1/investigations/{created.json()['id']}/report")

    assert report.status_code == 200
    pack = report.json()["context_pack"]
    assert pack["schema_version"] == "buglens.context-pack.v1"
    assert pack["issue"]["title"] == "Pool leak"
    assert pack["historical_evidence"][0]["evidence_id"] == "history:BUG-42"
    assert pack["provenance"][0]["reference"] == "https://example.test/rca/42"
    assert pack["observability"]["status"] == "NOT_CONFIGURED"
    persisted = repository.get_context_pack(created.json()["id"])
    assert persisted is not None
    assert persisted.schema_version == "buglens.context-pack.v1"
