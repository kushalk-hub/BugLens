"""Change impact analyzer — traversal over code_edges.

Edge convention: ``src --edge_type--> dst`` means *src depends on / calls dst*.

Two traversals are produced, because they answer different questions:

* **direct / transitive** — *forward* traversal from the changed symbols.
  "If A changes, what else must be reviewed?" A -> B (depth 1, direct),
  then B -> C (depth 2, transitive).

* **affected_tests** — *reverse* traversal from the changed symbols.
  "Which tests exercise the changed code?" test_T -> A means test_T
  depends on A, so test_T is affected when A changes.
"""

from __future__ import annotations


import psycopg
from psycopg.rows import dict_row

from code_intelligence.change_impact.models import ImpactEdge, ImpactReport


# Mandatory disclaimer per PHASE2_PM_DECISIONS §5.4
DISCLAIMER = "Absence of an edge is not evidence of absence."


def analyze_impact(
    conn: psycopg.Connection,
    repo: str,
    changed_symbols: list[str],
    graph_version: str,
    max_depth: int = 2,
) -> ImpactReport:
    """Analyze change impact for a set of changed symbols.

    Args:
        conn: Database connection
        repo: Repository name
        changed_symbols: List of node keys that changed (e.g. ["src/foo.py::my_func"])
        graph_version: Git SHA of the indexed tree
        max_depth: Maximum transitive depth (default 2, capped at 3)

    Returns:
        ImpactReport with direct (depth 1) and transitive (depth 2+) impacts,
        plus the set of test nodes that depend on a changed symbol.
    """
    if not changed_symbols:
        return ImpactReport(
            direct=[],
            transitive=[],
            affected_tests=[],
            disclaimer=DISCLAIMER,
        )

    cap_depth = min(max_depth, 3)  # Cap at 3 as per PHASE2 §8

    with conn.cursor(row_factory=dict_row) as cur:
        placeholders = ",".join(["%s"] * len(changed_symbols))

        # Forward traversal: what do the changed symbols depend on?
        # The CTE walks e.src_id = current -> e.dst_id = next, and carries the
        # traversing edge so the final SELECT is a simple projection.
        forward_query = f"""
        WITH RECURSIVE impact_traversal AS (
            -- Base case: the changed nodes themselves (depth 0).
            SELECT
                n.id as node_id,
                n.key as node_key,
                0 as depth,
                n.key as root_key,
                CAST(NULL AS bigint) as via_edge_id,
                CAST(NULL AS text) as via_edge_type
            FROM code_nodes n
            WHERE n.repo = %s AND n.key IN ({placeholders})

            UNION ALL

            -- Recursive case: follow edges OUT of the current node (src -> dst).
            SELECT
                n.id as node_id,
                n.key as node_key,
                it.depth + 1 as depth,
                it.root_key,
                e.id as via_edge_id,
                e.edge_type as via_edge_type
            FROM impact_traversal it
            JOIN code_edges e ON e.src_id = it.node_id
            JOIN code_nodes n ON n.id = e.dst_id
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
        JOIN code_edges e ON e.id = it.via_edge_id
        WHERE it.depth > 0
        ORDER BY it.depth, it.node_key
        """
        params = [repo] + changed_symbols + [repo, graph_version, cap_depth]
        cur.execute(forward_query, params)
        rows = cur.fetchall()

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

    # Reverse traversal: which test nodes depend on a changed symbol?
    affected_tests: list[str] = []
    if changed_symbols:
        placeholders = ",".join(["%s"] * len(changed_symbols))
        test_query = f"""
        WITH RECURSIVE impact_traversal AS (
            SELECT n.id as node_id, n.key as node_key, 0 as depth
            FROM code_nodes n
            WHERE n.repo = %s AND n.key IN ({placeholders})
            UNION ALL
            SELECT n.id as node_id, n.key as node_key, it.depth + 1 as depth
            FROM impact_traversal it
            JOIN code_edges e ON e.dst_id = it.node_id
            JOIN code_nodes n ON n.id = e.src_id
            WHERE n.repo = %s
              AND e.graph_version = %s
              AND it.depth < %s
        )
        SELECT DISTINCT n.key
        FROM impact_traversal it
        JOIN code_nodes n ON n.id = it.node_id
        WHERE n.kind = 'test' AND it.depth > 0
        """
        with conn.cursor() as cur:
            cur.execute(
                test_query,
                [repo] + changed_symbols + [repo, graph_version, cap_depth],
            )
            affected_tests = [row[0] for row in cur.fetchall()]

    return ImpactReport(
        direct=direct,
        transitive=transitive,
        affected_tests=affected_tests,
        disclaimer=DISCLAIMER,
    )
