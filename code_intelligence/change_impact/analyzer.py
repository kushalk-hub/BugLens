"""Change impact analyzer — reverse traversal over code_edges."""

from __future__ import annotations

from collections import defaultdict, deque
from typing import Optional

import psycopg
from psycopg.rows import dict_row

from code_intelligence.change_impact.models import ImpactEdge, ImpactReport
from code_intelligence.graph.persisted_graph import load_edges


# Mandatory disclaimer per PHASE2_PM_DECISIONS §5.4
DISCLAIMER = "Absence of an edge is not evidence of absence."


def analyze_impact(
    conn: psycopg.Connection,
    repo: str,
    changed_symbols: list[str],
    graph_version: str,
    max_depth: int = 2,
) -> ImpactReport:
    """
    Analyze change impact for a set of changed symbols.

    Performs reverse BFS traversal over code_edges to find all nodes
    that depend on (are affected by) the changed symbols.

    Args:
        conn: Database connection
        repo: Repository name
        changed_symbols: List of node keys that changed (e.g., ["src/foo.py::my_func"])
        graph_version: Git SHA of the indexed tree
        max_depth: Maximum transitive depth (default 2, capped at 3)

    Returns:
        ImpactReport with direct (depth 1) and transitive (depth 2+) impacts
    """
    return _analyze_impact_sql(conn, repo, changed_symbols, graph_version, max_depth)


def _resolve_changed_symbols(
    conn: psycopg.Connection,
    repo: str,
    changed_symbols: list[str],
) -> list[str]:
    """Expand file paths / repo-prefixed references to indexed code node keys."""
    with conn.cursor() as cur:
        cur.execute("SELECT DISTINCT key FROM code_nodes WHERE repo = %s", (repo,))
        known_keys = {row[0] for row in cur.fetchall()}

    resolved: set[str] = set()
    prefix = f"{repo}/"
    for symbol in changed_symbols:
        candidate = symbol.strip()
        if not candidate:
            continue
        bases = [candidate]
        if candidate.startswith(prefix):
            bases.append(candidate[len(prefix):])
        matched = False
        for base in bases:
            if base in known_keys:
                resolved.add(base)
                matched = True
            for key in known_keys:
                if key.startswith(base + "::") or key.startswith(base + "/"):
                    resolved.add(key)
                    matched = True
        if not matched:
            resolved.add(candidate)
    return sorted(resolved)


def _analyze_impact_sql(
    conn: psycopg.Connection,
    repo: str,
    changed_symbols: list[str],
    graph_version: str,
    max_depth: int,
) -> ImpactReport:
    """Analyze impact using SQL with recursive CTE for transitive closure."""

    if not changed_symbols:
        return ImpactReport(
            direct=[],
            transitive=[],
            affected_tests=[],
            disclaimer=DISCLAIMER,
        )

    cap_depth = min(max_depth, 3)  # Cap at 3 as per PHASE2 §8
    changed_symbols = _resolve_changed_symbols(conn, repo, changed_symbols)

    with conn.cursor(row_factory=dict_row) as cur:
        # Build placeholders for changed symbols
        placeholders = ",".join(["%s"] * len(changed_symbols))

        # Bidirectional BFS over the indexed graph for one graph_version:
        # callers (reverse edges) and callees/imports (forward edges) are both
        # potential regression surfaces. `visited` prevents cycles.
        query = f"""
        WITH RECURSIVE impact_traversal AS (
            SELECT
                n.id AS node_id,
                n.key AS node_key,
                0 AS depth,
                n.key AS root_key,
                ARRAY[n.id] AS visited,
                NULL::text AS edge_type,
                NULL::text AS source,
                NULL::double precision AS confidence,
                NULL::text AS graph_version,
                NULL::text AS evidence_id
            FROM code_nodes n
            WHERE n.repo = %s AND n.key IN ({placeholders})

            UNION ALL

            SELECT
                n.id AS node_id,
                n.key AS node_key,
                it.depth + 1 AS depth,
                it.root_key,
                it.visited || n.id,
                e.edge_type,
                e.source,
                e.confidence,
                e.graph_version,
                e.evidence_id::text
            FROM impact_traversal it
            JOIN code_edges e
              ON e.graph_version = %s
             AND (e.dst_id = it.node_id OR e.src_id = it.node_id)
            JOIN code_nodes n
              ON n.id = CASE WHEN e.dst_id = it.node_id THEN e.src_id ELSE e.dst_id END
            WHERE n.repo = %s
              AND it.depth < %s
              AND NOT (n.id = ANY(it.visited))
        )
        SELECT DISTINCT
            node_key,
            root_key,
            edge_type,
            source,
            confidence,
            graph_version,
            evidence_id,
            depth
        FROM impact_traversal
        WHERE depth > 0
        ORDER BY depth, node_key
        """

        params = [repo] + changed_symbols + [graph_version, repo, cap_depth]
        cur.execute(query, params)
        rows = cur.fetchall()

    # Build ImpactEdges from results
    direct: list[ImpactEdge] = []
    transitive: list[ImpactEdge] = []

    for row in rows:
        edge = ImpactEdge(
            src=row["root_key"],
            dst=row["node_key"],
            edge_type=row["edge_type"],
            source=row["source"],
            confidence=row["confidence"] or 1.0,
            graph_version=row["graph_version"],
            evidence_id=row["evidence_id"],
            depth=row["depth"],
        )
        if row["depth"] == 1:
            direct.append(edge)
        else:
            transitive.append(edge)

    # Find affected tests: test nodes that are in the impact set
    # Tests are nodes with kind='test'
    affected_tests: list[str] = []
    if changed_symbols:
        placeholders = ",".join(["%s"] * len(changed_symbols))
        test_query = f"""
        SELECT DISTINCT n.key
        FROM code_nodes n
        WHERE n.repo = %s
          AND n.kind = 'test'
          AND EXISTS (
              SELECT 1 FROM code_edges e
              WHERE e.graph_version = %s
                AND (e.src_id = n.id OR e.dst_id = n.id)
                AND (
                    e.dst_id IN (
                        SELECT id FROM code_nodes
                        WHERE repo = %s AND key IN ({placeholders})
                    )
                    OR e.src_id IN (
                        SELECT id FROM code_nodes
                        WHERE repo = %s AND key IN ({placeholders})
                    )
                )
          )
        """
        with conn.cursor() as cur:
            cur.execute(
                test_query,
                [repo, graph_version, repo] + changed_symbols + [repo] + changed_symbols,
            )
            affected_tests = [row[0] for row in cur.fetchall()]

    return ImpactReport(
        direct=direct,
        transitive=transitive,
        affected_tests=affected_tests,
        disclaimer=DISCLAIMER,
    )