"""Test change impact analysis."""

import os
import pytest
import psycopg

from code_intelligence.change_impact.analyzer import DISCLAIMER, analyze_impact
from code_intelligence.change_impact.models import ImpactEdge, ImpactReport


@pytest.fixture
def db_conn():
    """Provide a database connection for tests. Skips if not PostgreSQL."""
    database_url = os.getenv("DATABASE_URL", "")
    if not database_url.startswith("postgresql"):
        pytest.skip("Tests require PostgreSQL (DATABASE_URL must be postgresql://)")

    try:
        import psycopg
    except ImportError:
        pytest.skip("psycopg not installed")

    from backend.app.core.database import connection
    try:
        with connection() as conn:
            yield conn
    except psycopg.OperationalError:
        pytest.skip("Database not reachable")


def test_impact_distinguishes_direct_from_transitive(db_conn):
    """Impact analysis should separate direct (depth 1) from transitive (depth 2+) impacts."""
    from code_intelligence.graph.persisted_graph import CodeNode, CodeEdge, upsert_nodes, upsert_edges

    # Set up test graph: A -> B -> C
    # A calls B, B calls C
    # If A changes, direct impact = B, transitive = C
    nodes = [
        CodeNode(repo="test_repo", kind="function", key="A"),
        CodeNode(repo="test_repo", kind="function", key="B"),
        CodeNode(repo="test_repo", kind="function", key="C"),
    ]
    upsert_nodes(db_conn, "test_repo", nodes)

    edges = [
        CodeEdge(src_id="A", edge_type="calls", dst_id="B", source="derived_ts", graph_version="sha-test"),
        CodeEdge(src_id="B", edge_type="calls", dst_id="C", source="derived_ts", graph_version="sha-test"),
    ]
    upsert_edges(db_conn, "test_repo", edges, "sha-test")

    # Analyze impact of changing A
    report = analyze_impact(db_conn, "test_repo", ["A"], "sha-test", max_depth=2)

    direct_keys = {e.dst for e in report.direct}
    transitive_keys = {e.dst for e in report.transitive}

    assert "B" in direct_keys
    assert "C" in transitive_keys
    assert not (direct_keys & transitive_keys)  # disjoint

    # Every edge should have provenance
    for e in report.direct + report.transitive:
        assert e.source
        assert e.graph_version == "sha-test"

    assert DISCLAIMER in report.disclaimer


def test_impact_caps_depth(db_conn):
    """Impact analysis should cap transitive depth at max_depth."""
    from code_intelligence.graph.persisted_graph import CodeNode, CodeEdge, upsert_nodes, upsert_edges

    nodes = [
        CodeNode(repo="test_repo", kind="function", key="A"),
        CodeNode(repo="test_repo", kind="function", key="B"),
        CodeNode(repo="test_repo", kind="function", key="C"),
    ]
    upsert_nodes(db_conn, "test_repo", nodes)

    edges = [
        CodeEdge(src_id="A", edge_type="calls", dst_id="B", source="derived_ts", graph_version="sha-test"),
        CodeEdge(src_id="B", edge_type="calls", dst_id="C", source="derived_ts", graph_version="sha-test"),
    ]
    upsert_edges(db_conn, "test_repo", edges, "sha-test")

    # With max_depth=1, only direct impacts should be returned
    report = analyze_impact(db_conn, "test_repo", ["A"], "sha-test", max_depth=1)

    direct_keys = {e.dst for e in report.direct}
    transitive_keys = {e.dst for e in report.transitive}

    assert "B" in direct_keys
    assert "C" not in direct_keys
    assert transitive_keys == set()  # No transitive at depth 1


def test_impact_affected_tests(db_conn):
    """Impact analysis should identify affected tests."""
    from code_intelligence.graph.persisted_graph import CodeNode, CodeEdge, upsert_nodes, upsert_edges

    # Function A is called by test_T
    nodes = [
        CodeNode(repo="test_repo", kind="function", key="A"),
        CodeNode(repo="test_repo", kind="test", key="test_T"),
    ]
    upsert_nodes(db_conn, "test_repo", nodes)

    edges = [
        CodeEdge(src_id="test_T", edge_type="calls", dst_id="A", source="coverage_run", graph_version="sha-test"),
    ]
    upsert_edges(db_conn, "test_repo", edges, "sha-test")

    report = analyze_impact(db_conn, "test_repo", ["A"], "sha-test", max_depth=2)

    # test_T should be in affected_tests since it calls A
    assert "test_T" in report.affected_tests


def test_impact_empty_changed_symbols(db_conn):
    """Empty changed symbols should return empty report."""
    report = analyze_impact(db_conn, "test_repo", [], "sha-test", max_depth=2)
    assert report.direct == []
    assert report.transitive == []
    assert report.affected_tests == []
    assert report.disclaimer == "Absence of an edge is not evidence of absence."