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
    # Load all edges for this repo and version
    edges = load_edges(conn, repo, graph_version)

    # Build reverse adjacency list: dst -> list of (src, edge)
    reverse_adj: dict[str, list[tuple[str, ImpactEdge]]] = defaultdict(list)
    for edge in edges:
        # We need to map node IDs to keys - load_nodes_by_keys would help
        # For now, we'll use the keys directly
        # Note: load_edges returns edges with node IDs, we need to resolve them
        pass

    # Since we need to resolve IDs to keys, let's use a different approach
    # We'll query the database directly with joins
    return _analyze_impact_sql(conn, repo, changed_symbols, graph_version, max_depth)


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

    with conn.cursor(row_factory=dict_row) as cur:
        # Build placeholders for changed symbols
        placeholders = ",".join(["%s"] * len(changed_symbols))

        # Recursive CTE for reverse traversal (dependents of changed nodes)
        query = f"""
        WITH RECURSIVE impact_traversal AS (
            -- Base case: changed nodes themselves
            SELECT
                n.id as node_id,
                n.key as node_key,
                n.kind as node_kind,
                0 as depth,
                n.key as root_key
            FROM code_nodes n
            WHERE n.repo = %s AND n.key IN ({placeholders})

            UNION ALL

            -- Recursive case: find nodes that depend on current level
            SELECT
                n.id as node_id,
                n.key as node_key,
                n.kind as node_kind,
                it.depth + 1 as depth,
                it.root_key
            FROM impact_traversal it
            JOIN code_edges e ON e.dst_id = it.node_id
            JOIN code_nodes n ON n.id = e.src_id
            WHERE n.repo = %s
              AND e.graph_version = %s
              AND it.depth < %s
        )
        SELECT
            it.node_key,
            it.root_key,
            e.edge_type,
            e.source,
            e.confidence,
            e.graph_version,
            e.evidence_id,
            it.depth
        FROM impact_traversal it
        JOIN code_edges e ON e.dst_id = it.node_id
        JOIN code_nodes src ON src.id = e.src_id
        WHERE it.depth > 0
        ORDER BY it.depth, it.node_key
        """

        params = [repo] + changed_symbols + [repo, graph_version, cap_depth]
        cur.execute(query, params)
        rows = cur.fetchall()

    # Build ImpactEdges from results
    direct: list[ImpactEdge] = []
    transitive: list[ImpactEdge] = []

    for row in rows:
        edge = ImpactEdge(
            src=row["node_key"],
            dst=row["root_key"],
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
              WHERE e.dst_id = n.id
                AND e.graph_version = %s
                AND e.src_id IN (
                    SELECT id FROM code_nodes
                    WHERE repo = %s AND key IN ({placeholders})
                )
          )
        """
        with conn.cursor() as cur:
            cur.execute(test_query, [repo, graph_version, repo] + changed_symbols)
            affected_tests = [row[0] for row in cur.fetchall()]

    return ImpactReport(
        direct=direct,
        transitive=transitive,
        affected_tests=affected_tests,
        disclaimer=DISCLAIMER,
    )