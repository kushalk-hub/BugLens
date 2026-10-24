"""AST-based symbol indexer (stdlib only, no network, no LLM)."""

from __future__ import annotations

from pathlib import Path

from code_intelligence.graph.builder import build_repo_graph
from code_intelligence.symbols.model import Symbol


def index_symbols(
    repo_path: str | Path,
    *,
    allow_external_root: bool = False,
) -> list[Symbol]:
    """Map function/class graph nodes under `repo_path` to :class:`Symbol`.

    Thin wrapper over :func:`build_repo_graph`; malformed or oversize files
    are already skipped upstream, so this never raises for a single bad file.
    """
    graph = build_repo_graph(repo_path, allow_external_root=allow_external_root)
    return [
        Symbol(
            file_path=node.file_path,
            name=node.symbol,
            kind=node.kind,
            start_line=node.start_line,
            end_line=node.end_line,
        )
        for node in graph.nodes
        if node.kind in ("function", "class") and node.symbol
    ]
