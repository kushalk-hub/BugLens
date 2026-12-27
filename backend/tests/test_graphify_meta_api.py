"""Graphify meta endpoint wiring + contract."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services import investigation_service
from backend.app.services.graphify_render import graph_stats, truncate_graph
from code_intelligence.graph.builder import build_repo_graph
from code_intelligence.graph.graphify_adapter import GraphifyResult
from shared.api_contracts.models import GraphifyMetaResponse

FIXTURE = "tests/fixtures/graph_fixture_repo"
BUG = {"title": "Coupon total is wrong", "description": "Total ignores the coupon."}

requires_cli = pytest.mark.skipif(
    shutil.which("graphify") is None, reason="graphify CLI not installed"
)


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
    """The built-in renderer path: counts come from the artifact's own stats."""
    monkeypatch.setenv("SAMPLE_REPO_PATH", FIXTURE)
    monkeypatch.setattr(
        investigation_service,
        "_export_real_graphify",
        lambda *_a, **_k: GraphifyResult(success=False, error="graphify is not installed"),
    )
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
    assert m1.origin == "buglens"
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


def test_fallback_renderer_is_declared_in_the_report(monkeypatch):
    """A page that is not Graphify's must say so, in the report the user reads."""
    monkeypatch.setenv("SAMPLE_REPO_PATH", FIXTURE)
    monkeypatch.setattr(
        investigation_service,
        "_export_real_graphify",
        lambda *_a, **_k: GraphifyResult(success=False, error="graphify exploded"),
    )
    with TestClient(app) as client:
        created = client.post("/api/v1/investigations", json=BUG)
        assert created.status_code == 201
        inv_id = created.json()["id"]
        meta = client.get(f"/api/v1/investigations/{inv_id}/graphify/meta").json()
        report = client.get(f"/api/v1/investigations/{inv_id}/report").json()

    assert meta["origin"] == "buglens"
    graph_limits = [item for item in report["limitations"] if item.startswith("graphify:")]
    assert graph_limits, report["limitations"]
    assert "graphify exploded" in graph_limits[0]
    assert "built-in renderer" in graph_limits[0]


@requires_cli
def test_real_graphify_page_is_served_and_counted(monkeypatch):
    """The artifact served to the browser is Graphify's own page, not our renderer."""
    monkeypatch.setenv("SAMPLE_REPO_PATH", FIXTURE)
    with TestClient(app) as client:
        created = client.post("/api/v1/investigations", json=BUG)
        assert created.status_code == 201
        inv_id = created.json()["id"]
        meta = GraphifyMetaResponse.model_validate(
            client.get(f"/api/v1/investigations/{inv_id}/graphify/meta").json()
        )
        served = client.get(f"/api/v1/investigations/{inv_id}/graphify")

    assert meta.available is True
    assert meta.origin == "graphify-labs", meta
    assert served.status_code == 200

    artifact_dir = Path(".buglens/graphify") / inv_id
    data = json.loads((artifact_dir / "graph.json").read_text(encoding="utf-8"))
    page = (artifact_dir / "graphify.html").read_text(encoding="utf-8")

    assert data["links"], "a real Graphify graph has links"
    assert meta.symbols == len(data["nodes"])
    assert meta.edges == len(data["links"])
    assert meta.files == len(
        {n["source_file"] for n in data["nodes"] if n.get("source_file")}
    )
    # Graphify's page is the only one that loads vis-network.
    assert "vis-network" in page, "served page is not the Graphify-Labs visualization"
    assert (artifact_dir / "GRAPH_REPORT.md").is_file()
    # and Graphify writes nothing into the analysed repository
    assert not (Path(FIXTURE) / "graphify-out").exists()


@requires_cli
def test_graphify_report_route_serves_the_graphify_highlights(monkeypatch):
    """The highlights panel shows Graphify's own report, not a BugLens restatement."""
    monkeypatch.setenv("SAMPLE_REPO_PATH", FIXTURE)
    with TestClient(app) as client:
        created = client.post("/api/v1/investigations", json=BUG)
        assert created.status_code == 201
        inv_id = created.json()["id"]
        meta = client.get(f"/api/v1/investigations/{inv_id}/graphify/meta").json()
        r = client.get(f"/api/v1/investigations/{inv_id}/graphify/report")

    assert meta["origin"] == "graphify-labs"
    assert r.status_code == 200
    assert "text/markdown" in r.headers["content-type"]
    assert "Graph Report" in r.text


def test_graphify_report_route_says_so_when_there_is_no_graphify_report(monkeypatch):
    """The built-in renderer writes no GRAPH_REPORT.md: 404, never an empty panel."""
    monkeypatch.setenv("SAMPLE_REPO_PATH", FIXTURE)
    monkeypatch.setattr(
        investigation_service,
        "_export_real_graphify",
        lambda *_a, **_k: GraphifyResult(success=False, error="graphify exploded"),
    )
    with TestClient(app) as client:
        created = client.post("/api/v1/investigations", json=BUG)
        assert created.status_code == 201
        inv_id = created.json()["id"]
        r = client.get(f"/api/v1/investigations/{inv_id}/graphify/report")

    assert r.status_code == 404
    assert r.json()["error"]["code"] == "NOT_FOUND"

