"""Test Graphify → persisted graph ingestion."""

import pytest
import psycopg

from code_intelligence.graph.graphify_to_db import (
    ingest_graphify_from_file,
    IngestStats,
)
from code_intelligence.graph.graphify_adapter import load_graphify_json


@pytest.fixture
def db_conn():
    """Provide a database connection for tests. Skips if not PostgreSQL."""
    import os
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


def test_ingest_graphify_maps_links_to_edges(db_conn):
    """Test ingesting Graphify JSON maps nodes and links to DB."""
    import tempfile
    import json

    # Create a sample Graphify JSON artifact
    sample_artifact = {
        "nodes": [
            {"id": "node1", "file": "src/foo.py", "name": "foo_func", "kind": "function", "start_line": 1, "end_line": 10},
            {"id": "node2", "file": "src/bar.py", "name": "bar_func", "kind": "function", "start_line": 5, "end_line": 15},
        ],
        "links": [
            {"source": "node1", "target": "node2", "relation": "calls"},
        ],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(sample_artifact, f)
        temp_path = f.name

    try:
        stats = ingest_graphify_from_file(
            repo="test_repo",
            json_path=temp_path,
            graph_version="test-sha",
            conn=db_conn,
        )
        assert stats.nodes_written == 2
        assert stats.edges_written == 1
    finally:
        import os
        os.unlink(temp_path)


def test_ingest_graphify_idempotent(db_conn):
    """Re-ingesting the same Graphify artifact should not create duplicates."""
    import tempfile
    import json

    sample_artifact = {
        "nodes": [
            {"id": "node1", "file": "src/foo.py", "name": "foo_func", "kind": "function", "start_line": 1, "end_line": 10},
        ],
        "links": [],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(sample_artifact, f)
        temp_path = f.name

    try:
        # First ingest
        stats1 = ingest_graphify_from_file("test_repo", temp_path, "sha-A", db_conn)
        assert stats1.nodes_written == 1

        # Second ingest - should not create duplicates
        stats2 = ingest_graphify_from_file("test_repo", temp_path, "sha-A", db_conn)
        assert stats2.nodes_written == 1  # Still 1 node written (upsert no-op)
    finally:
        import os
        os.unlink(temp_path)


def test_load_graphify_json():
    """Test loading Graphify JSON from file."""
    import tempfile
    import json

    sample = {"nodes": [], "links": []}
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(sample, f)
        temp_path = f.name

    try:
        loaded = load_graphify_json(temp_path)
        assert loaded == sample
    finally:
        import os
        os.unlink(temp_path)