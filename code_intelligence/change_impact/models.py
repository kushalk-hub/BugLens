"""Change impact analysis data models."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ImpactEdge:
    """An edge in the change impact graph."""
    src: str                    # source node key
    dst: str                    # destination node key
    edge_type: str              # calls, imports, inherits, etc.
    source: str                 # provenance: observed_git, derived_ts, coverage_run, observed_graphify
    confidence: float           # 0.0-1.0
    graph_version: str          # git SHA of the indexed tree
    evidence_id: Optional[str]  # reference to supporting evidence
    depth: int                  # 1 = direct, 2+ = transitive


@dataclass(frozen=True)
class ImpactReport:
    """Change impact analysis report."""
    direct: list[ImpactEdge]              # depth 1 impacts
    transitive: list[ImpactEdge]          # depth 2+ impacts
    affected_tests: list[str]             # test node keys that cover changed code
    disclaimer: str                       # mandatory coverage disclaimer
