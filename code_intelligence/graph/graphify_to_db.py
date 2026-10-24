"""Ingest Graphify-Labs artifacts into persisted code graph tables.

Graphify feeds into our tables; it is NOT the system of record.
Maps Graphify's nodes/links into code_nodes/code_edges with provenance.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import psycopg

from code_intelligence.graph.graphify_adapter import load_graphify_json
from code_intelligence.graph.persisted_graph import (
    CodeEdge,
    CodeNode,
)


@dataclass
class IngestStats:
    """Statistics from Graphify ingestion."""
    nodes_written: int = 0
    edges_written: int = 0
    skipped: int = 0


def _our_kind(kind: str | None) -> str:
    return {
        "function": "function",
        "class": "class",
        "method": "function",
        "file": "file",
    }.get(kind or "function", "function")


def _node_key(node: dict) -> str:
    """Stable key for either Graphify-CLI or BugLens repo-graph node shapes."""
    file_path = node.get("file") or node.get("file_path") or ""
    name = node.get("name") or node.get("symbol") or ""
    return file_path if _our_kind(node.get("kind")) == "file" else (
        f"{file_path}::{name}" if file_path else name
    )


def _graphify_node_to_code_node(node: dict, repo: str) -> CodeNode:
    """Convert a Graphify node to our CodeNode format."""
    kind = _our_kind(node.get("kind"))
    file_path = node.get("file") or node.get("file_path") or ""
    if kind == "file" and (
        file_path.startswith("tests/")
        or "/tests/" in file_path
        or Path(file_path).name.startswith("test_")
    ):
        # The impact analyzer identifies affected tests by node kind.
        kind = "test"

    # Location info
    loc = None
    if "start_line" in node and "end_line" in node:
        loc = {
            "start_byte": node.get("start_byte", 0),
            "end_byte": node.get("end_byte", 0),
            "start_line": node.get("start_line", 0),
            "end_line": node.get("end_line", 0),
        }

    return CodeNode(repo=repo, kind=kind, key=_node_key(node), loc=loc)


def _graphify_link_to_code_edge(link: dict, repo: str, graph_version: str) -> CodeEdge:
    """Convert a Graphify link to our CodeEdge format."""
    source = link.get("source", "")
    target = link.get("target", "")
    relation = link.get("relation", "calls")

    # Map Graphify relations to our edge types
    relation_map = {
        "calls": "calls",
        "imports": "imports",
        "inherits": "inherits",
        "defines": "defines",
    }
    edge_type = relation_map.get(relation, relation)

    return CodeEdge(
        src_id=source,  # Will be resolved to internal ID in upsert_edges
        edge_type=edge_type,
        dst_id=target,  # Will be resolved to internal ID in upsert_edges
        source="observed_graphify",
        graph_version=graph_version,
        confidence=1.0,
        evidence_id=None,
    )


def ingest_graphify(
    repo: str,
    graphify_json: dict[str, Any],
    graph_version: str,
) -> IngestStats:
    """
    Ingest Graphify JSON artifact into persisted code graph tables.

    Maps Graphify nodes/links -> code_nodes/code_edges with provenance.
    Idempotent via UNIQUE(repo, kind, key) and PRIMARY KEY (src_id, edge_type, dst_id).
    """
    stats = IngestStats()

    # Load existing nodes from DB to avoid duplicates in this batch
    # (But upsert handles conflicts anyway)

    nodes_data = graphify_json.get("nodes", [])
    links_data = graphify_json.get("links", [])

    # Convert Graphify nodes to our format
    code_nodes = []
    for node in nodes_data:
        code_node = _graphify_node_to_code_node(node, repo)
        code_nodes.append(code_node)

    # Upsert nodes
    # We need a connection - this function is meant to be called with a DB connection
    # The actual upsert will be done by the caller with a connection
    stats.nodes_written = len(code_nodes)

    # Convert Graphify links to our format
    code_edges = []
    for link in links_data:
        code_edge = _graphify_link_to_code_edge(link, repo, graph_version)
        code_edges.append(code_edge)

    stats.edges_written = len(code_edges)

    return stats


def ingest_graphify_from_file(
    repo: str,
    json_path: str | Path,
    graph_version: str,
    conn: psycopg.Connection,
) -> IngestStats:
    """
    Load Graphify JSON from file and ingest into persisted tables.

    This is the main entry point for consumers.
    """
    data = load_graphify_json(json_path)
    if data is None:
        return IngestStats()

    stats = IngestStats()

    nodes_data = data.get("nodes", [])
    # Graphify CLI emits `links`; BugLens' own repo-graph uses `edges` with
    # integer src/dst indexes. Support both instead of silently ingesting zero
    # edges for our own artifacts.
    links_data = data.get("links")
    if links_data is None:
        links_data = data.get("edges", [])

    key_by_id: dict[object, str] = {}
    for index, node in enumerate(nodes_data):
        key = _node_key(node)
        key_by_id[index] = key
        key_by_id[str(index)] = key
        if "id" in node:
            key_by_id[node["id"]] = key
            key_by_id[str(node["id"])] = key

    def _resolve_endpoint(value: object) -> str:
        if isinstance(value, str) and not value.isdigit():
            return value
        try:
            return key_by_id[int(value)]  # type: ignore[arg-type]
        except (KeyError, TypeError, ValueError):
            return str(value) if value is not None else ""

    # Convert and upsert nodes
    code_nodes = [_graphify_node_to_code_node(node, repo) for node in nodes_data]
    from code_intelligence.graph.persisted_graph import upsert_nodes
    upsert_nodes(conn, repo, code_nodes)
    stats.nodes_written = len(code_nodes)

    # Convert and upsert edges
    code_edges = [
        _graphify_link_to_code_edge(
            {
                "source": _resolve_endpoint(link.get("source", link.get("src"))),
                "target": _resolve_endpoint(link.get("target", link.get("dst"))),
                "relation": link.get("relation") or link.get("kind") or "calls",
            },
            repo,
            graph_version,
        )
        for link in links_data
    ]
    from code_intelligence.graph.persisted_graph import upsert_edges
    upsert_edges(conn, repo, code_edges, graph_version)
    stats.edges_written = len(code_edges)

    return stats
