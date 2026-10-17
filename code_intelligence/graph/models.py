"""Repo-graph data models (Graphify-style, stdlib only)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


@dataclass
class GraphNode:
    kind: Literal["file", "class", "function"]
    file_path: str
    symbol: str | None = None
    start_line: int | None = None
    end_line: int | None = None


@dataclass
class GraphEdge:
    kind: Literal["defines", "imports", "calls"]
    src: int
    dst: int


@dataclass
class RepoGraph:
    nodes: list[GraphNode] = field(default_factory=list)
    edges: list[GraphEdge] = field(default_factory=list)
    skipped_files: int = 0
    # Truncation metadata (populated by graphify_render.truncate_graph).
    truncated: bool = False
    dropped_symbols: int = 0
    dropped_files: int = 0
