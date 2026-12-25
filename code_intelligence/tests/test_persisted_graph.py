"""Test persisted code graph access layer."""

import os
import psycopg
import pytest

from code_intelligence.graph.persisted_graph import (
    CodeNode,
    CodeEdge,
    upsert_nodes,
    upsert_edges,
    load_edges,
    load_nodes_by_keys,
)


@pytest.fixture
def db_conn():
    """Provide a database connection for tests. Skips if not PostgreSQL."""
    database_url = os.getenv("DATABASE_URL", "")
    # Only run against PostgreSQL; skip for SQLite demo DB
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


def test_upsert_nodes_is_idempotent(db_conn):
    """Inserting the same nodes twice should not create duplicates."""
    nodes = [CodeNode(repo="tinyroute", kind="file", key="src/tinyroute/blueprints.py")]
    upsert_nodes(db_conn, "tinyroute", nodes)
    upsert_nodes(db_conn, "tinyroute", nodes)  # second insert should be no-op

    with db_conn.cursor() as cur:
        cur.execute("SELECT key FROM code_nodes WHERE repo='tinyroute'")
        rows = cur.fetchall()
        assert len(rows) == 1
        assert rows[0][0] == "src/tinyroute/blueprints.py"


def test_upsert_edges_filters_by_graph_version(db_conn):
    """Edges are scoped by graph_version (git SHA)."""
    # First, insert nodes
    nodes = [
        CodeNode(repo="tinyroute", kind="function", key="register_blueprint"),
        CodeNode(repo="tinyroute", kind="function", key="create_app"),
    ]
    upsert_nodes(db_conn, "tinyroute", nodes)

    # Insert edges for version A
    edges_a = [CodeEdge("register_blueprint", "calls", "create_app", "derived_ts", "sha-A")]
    upsert_edges(db_conn, "tinyroute", edges_a, "sha-A")

    # Insert edges for version B
    edges_b = [CodeEdge("register_blueprint", "calls", "create_app", "derived_ts", "sha-B")]
    upsert_edges(db_conn, "tinyroute", edges_b, "sha-B")

    # Load edges for version A - should only get the first edge
    loaded_a = load_edges(db_conn, "tinyroute", "sha-A")
    assert len(loaded_a) == 1
    assert loaded_a[0].graph_version == "sha-A"

    # Load edges for version B - should only get the second edge
    loaded_b = load_edges(db_conn, "tinyroute", "sha-B")
    assert len(loaded_b) == 1
    assert loaded_b[0].graph_version == "sha-B"


def test_load_nodes_by_keys(db_conn):
    """Loading nodes by keys returns the correct nodes."""
    nodes = [
        CodeNode(repo="tinyroute", kind="file", key="src/foo.py"),
        CodeNode(repo="tinyroute", kind="function", key="bar"),
    ]
    upsert_nodes(db_conn, "tinyroute", nodes)

    loaded = load_nodes_by_keys(db_conn, "tinyroute", ["src/foo.py", "bar"])
    assert len(loaded) == 2
    keys = {n.key for n in loaded}
    assert "src/foo.py" in keys
    assert "bar" in keys

    # Requesting non-existent keys returns empty list (not error)
    loaded = load_nodes_by_keys(db_conn, "tinyroute", ["nonexistent"])
    assert loaded == []


def test_upsert_edges_requires_existing_nodes(db_conn):
    """Upserting edges for non-existent nodes is silently skipped."""
    edges = [CodeEdge("nonexistent_src", "calls", "nonexistent_dst", "derived_ts", "sha-A")]
    upsert_edges(db_conn, "tinyroute", edges, "sha-A")

    loaded = load_edges(db_conn, "tinyroute", "sha-A")
    assert loaded == []