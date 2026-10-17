"""Graphify meta endpoint wiring + contract."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.graphify_render import graph_stats, truncate_graph
from code_intelligence.graph.builder import build_repo_graph
from shared.api_contracts.models import GraphifyMetaResponse

FIXTURE = "tests/fixtures/graph_fixture_repo"
BUG = {"title": "Coupon total is wrong", "description": "Total ignores the coupon."}


def test_meta_unknown_investigation_returns_404(monkeypatch):
    monkeypatch.delenv("SAMPLE_REPO_PATH", raising=False)
    with TestClient(app) as client:
        r = client.get("/api/v1/investigations/00000000-0000-0000-0000-000000000000/graphify/meta")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "NOT_FOUND"


def test_meta_unavailable_when_no_artifact(monkeypatch):
    monkeypatch.delenv("SAMPLE_REPO_PATH", raising=False)
    with TestClient(app) as client:
        created = client.post("/api/v1/investigations", json=BUG)
        assert created.status_code == 201
        inv_id = created.json()["id"]
        r = client.get(f"/api/v1/investigations/{inv_id}/graphify/meta")
    assert r.status_code == 200
    meta = GraphifyMetaResponse.model_validate(r.json())
    assert meta.available is False


def test_meta_matches_artifact_stats(monkeypatch):
    monkeypatch.setenv("SAMPLE_REPO_PATH", FIXTURE)
    with TestClient(app) as client:
        created = client.post("/api/v1/investigations", json=BUG)
        assert created.status_code == 201
        inv_id = created.json()["id"]
        r1 = client.get(f"/api/v1/investigations/{inv_id}/graphify/meta")
        r2 = client.get(f"/api/v1/investigations/{inv_id}/graphify/meta")
    assert r1.status_code == 200 and r2.status_code == 200
    m1 = GraphifyMetaResponse.model_validate(r1.json())
    m2 = GraphifyMetaResponse.model_validate(r2.json())
    assert m1.available is True
    assert m1 == m2  # never disagrees between calls

    expected = graph_stats(truncate_graph(build_repo_graph(FIXTURE), 2000))
    assert m1.files == expected["files"]
    assert m1.symbols == expected["symbols"]
    assert m1.edges == expected["edges"]
    assert m1.invalid_files == expected["invalid_files"]
    assert m1.schema_version == "buglens.repo-graph.v1"

    # artifact graph.json stats must equal meta
    artifact_dir = Path(".buglens/graphify") / inv_id
    gj = artifact_dir / "graph.json"
    assert gj.is_file()
    data = json.loads(gj.read_text(encoding="utf-8"))
    assert data["stats"] == {
        "files": m1.files,
        "symbols": m1.symbols,
        "edges": m1.edges,
        "invalid_files": m1.invalid_files,
    }
