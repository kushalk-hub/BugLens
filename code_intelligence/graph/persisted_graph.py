"""Persisted code graph access layer — repository-agnostic, provenance-aware.

This module provides the data access layer for `code_nodes` and `code_edges`
tables. It does NOT create tables at runtime — migrations must be run by M3.

All operations require a psycopg connection (from backend.app.core.database.connection).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import psycopg
from psycopg.rows import dict_row


@dataclass(frozen=True)
class CodeNode:
    """Repository symbol node."""
    repo: str
    kind: str                 # file|function|class|test|commit|pr|release
    key: str                  # e.g., "src/tinyroute/blueprints.py" or "repo:path::symbol"
    loc: Optional[dict] = None  # {start_byte,end_byte,start_line,end_line}
    id: Optional[int] = None    # assigned on insert


@dataclass(frozen=True)
class CodeEdge:
    """Provenance-carrying edge between code nodes."""
    src_id: int
    edge_type: str            # modifies|def_use|covers|fixed_by|in_release|authored
    dst_id: int
    source: str               # observed_git|derived_ts|coverage_run|observed_graphify
    graph_version: str        # git SHA of the indexed tree
    confidence: float = 1.0
    evidence_id: Optional[str] = None


def upsert_nodes(conn: psycopg.Connection, repo: str, nodes: list[CodeNode]) -> None:
    """
    Idempotently upsert code nodes.

    Uses ON CONFLICT (repo, kind, key) DO NOTHING to enforce the
    duplicate-node guard (UNIQUE(repo, kind, key)).
    """
    if not nodes:
        return

    with conn.cursor() as cur:
        for node in nodes:
            loc_json = None if node.loc is None else psycopg.types.json.Json(node.loc)
            cur.execute(
                """
                INSERT INTO code_nodes (repo, kind, key, loc)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (repo, kind, key) DO NOTHING
                """,
                (node.repo, node.kind, node.key, loc_json),
            )


def upsert_edges(
    conn: psycopg.Connection,
    repo: str,
    edges: list[CodeEdge],
    graph_version: str,
) -> None:
    """
    Idempotently upsert code edges.

    Resolves src_key/dst_key to internal IDs via code_nodes table.
    Uses ON CONFLICT (src_id, edge_type, dst_id) DO NOTHING.
    """
    if not edges:
        return

    with conn.cursor() as cur:
        for edge in edges:
            # Resolve src_id and dst_id from repo + key
            cur.execute(
                "SELECT id FROM code_nodes WHERE repo = %s AND key = %s",
                (repo, edge.src_id),  # edge.src_id here is the key string
            )
            src_row = cur.fetchone()
            if not src_row:
                continue
            src_id = src_row[0]

            cur.execute(
                "SELECT id FROM code_nodes WHERE repo = %s AND key = %s",
                (repo, edge.dst_id),  # edge.dst_id here is the key string
            )
            dst_row = cur.fetchone()
            if not dst_row:
                continue
            dst_id = dst_row[0]

            # Idempotent per graph_version without assuming a unique constraint
            # exists on (src_id, edge_type, dst_id) — live deployments may lack one.
            cur.execute(
                """
                INSERT INTO code_edges (src_id, edge_type, dst_id, source, graph_version, confidence, evidence_id)
                SELECT %s, %s, %s, %s, %s, %s, %s
                WHERE NOT EXISTS (
                    SELECT 1 FROM code_edges
                    WHERE src_id = %s AND edge_type = %s AND dst_id = %s
                      AND graph_version = %s
                )
                """,
                (
                    src_id,
                    edge.edge_type,
                    dst_id,
                    edge.source,
                    graph_version,
                    edge.confidence,
                    edge.evidence_id,
                    src_id,
                    edge.edge_type,
                    dst_id,
                    graph_version,
                ),
            )


def load_edges(
    conn: psycopg.Connection,
    repo: str,
    graph_version: str,
) -> list[CodeEdge]:
    """Load edges for a specific repository and graph version."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT e.src_id, e.edge_type, e.dst_id, e.source, e.graph_version,
                   e.confidence, e.evidence_id
            FROM code_edges e
            JOIN code_nodes src ON e.src_id = src.id
            JOIN code_nodes dst ON e.dst_id = dst.id
            WHERE src.repo = %s AND dst.repo = %s AND e.graph_version = %s
            """,
            (repo, repo, graph_version),
        )
        rows = cur.fetchall()
        return [CodeEdge(
            src_id=r["src_id"],
            edge_type=r["edge_type"],
            dst_id=r["dst_id"],
            source=r["source"],
            graph_version=r["graph_version"],
            confidence=r["confidence"] or 1.0,
            evidence_id=r["evidence_id"],
        ) for r in rows]


def load_nodes_by_keys(
    conn: psycopg.Connection,
    repo: str,
    keys: list[str],
) -> list[CodeNode]:
    """Load nodes by their keys for a given repo."""
    if not keys:
        return []
    with conn.cursor(row_factory=dict_row) as cur:
        placeholders = ",".join(["%s"] * len(keys))
        cur.execute(
            f"SELECT id, repo, kind, key, loc FROM code_nodes WHERE repo = %s AND key IN ({placeholders})",
            (repo, *keys),
        )
        rows = cur.fetchall()
        return [CodeNode(
            id=r["id"],
            repo=r["repo"],
            kind=r["kind"],
            key=r["key"],
            loc=r["loc"],
        ) for r in rows]