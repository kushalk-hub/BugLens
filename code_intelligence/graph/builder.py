"""AST-derived repo-graph builder (stdlib only, no network, no LLM)."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Literal

from code_intelligence.graph.models import GraphEdge, GraphNode, RepoGraph

MAX_FILE_BYTES = 500 * 1024
MAX_SYMBOLS_PER_FILE = 1000


def _display_path(path: Path, root: Path) -> str:
    """Stable repository-relative path, independent of checkout location."""
    return path.resolve().relative_to(root).as_posix()


def _file_symbols(tree: ast.Module) -> list[
    tuple[Literal["class", "function"], str, int | None, int | None]
]:
    """Top-level classes/functions plus methods as (kind, name, start, end)."""
    symbols: list[tuple[Literal["class", "function"], str, int | None, int | None]] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            symbols.append(("class", node.name, node.lineno, node.end_lineno))
            for child in node.body:
                if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
                    symbols.append(("function", child.name, child.lineno, child.end_lineno))
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            symbols.append(("function", node.name, node.lineno, node.end_lineno))
    return symbols[:MAX_SYMBOLS_PER_FILE]


def _imported_modules(tree: ast.Module, package: str) -> list[str]:
    """Dotted module names imported by a file; `package` is its own dotted package."""
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                parts = package.split(".") if package else []
                up = node.level - 1
                base = ".".join(parts[: len(parts) - up]) if up <= len(parts) else ""
                if node.module:
                    names.append(f"{base}.{node.module}" if base else node.module)
                else:
                    names.extend(f"{base}.{a.name}" if base else a.name for a in node.names)
            elif node.module:
                names.append(node.module)
    return names


def _resolve_local_module(root: Path, dotted: str) -> Path | None:
    """Map a dotted name to a .py file under root, if one exists."""
    candidates = [root.joinpath(*dotted.split(".")).with_suffix(".py")]
    candidates.append(root.joinpath(*dotted.split("."), "__init__.py"))
    if "." in dotted:
        first = dotted.split(".", 1)[0]
        candidates.append(root.joinpath(first).with_suffix(".py"))
        candidates.append(root / first / "__init__.py")
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    return None


def build_repo_graph(
    repo_path: str | Path,
    *,
    allow_external_root: bool = False,
) -> RepoGraph:
    """Index `*.py` files under `repo_path` into a :class:`RepoGraph`.

    Raises :class:`ValueError` if `repo_path` escapes the current working
    directory or is not a directory. Malformed/oversize files are skipped
    and counted in ``RepoGraph.skipped_files``.
    """
    raw = Path(repo_path)
    cwd = Path.cwd().resolve()
    root = raw.resolve() if raw.is_absolute() else (cwd / raw).resolve()
    if not allow_external_root:
        try:
            root.relative_to(cwd)
        except ValueError:
            raise ValueError(f"repo_path escapes repository root: {repo_path!r}") from None
    if not root.is_dir():
        raise ValueError(f"repo_path is not a directory: {repo_path!r}")

    graph = RepoGraph()
    file_index: dict[str, int] = {}  # resolved file path -> file node index
    pending_imports: list[tuple[int, str]] = []  # (file node index, dotted module)

    py_files = sorted(
        (p for p in root.rglob("*.py") if p.is_file()),
        key=lambda p: p.as_posix(),
    )
    for path in py_files:
        try:
            resolved = path.resolve()
        except OSError:
            graph.skipped_files += 1
            continue
        try:
            resolved.relative_to(root)
        except ValueError:
            raise ValueError(f"file escapes repository root: {path!r}") from None
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                graph.skipped_files += 1
                continue
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            graph.skipped_files += 1
            continue
        rel_path = _display_path(path, root)
        try:
            tree = ast.parse(source, filename=rel_path)
        except (SyntaxError, ValueError):
            graph.skipped_files += 1
            continue

        file_idx = len(graph.nodes)
        graph.nodes.append(GraphNode(kind="file", file_path=rel_path))
        file_index[str(resolved)] = file_idx
        for kind, name, start, end in _file_symbols(tree):
            graph.nodes.append(
                GraphNode(
                    kind=kind,
                    file_path=rel_path,
                    symbol=name,
                    start_line=start,
                    end_line=end,
                )
            )
            graph.edges.append(GraphEdge(kind="defines", src=file_idx, dst=len(graph.nodes) - 1))

        rel = resolved.relative_to(root)
        package = ".".join(rel.parent.parts)
        for dotted in _imported_modules(tree, package):
            pending_imports.append((file_idx, dotted))

    for file_idx, dotted in pending_imports:
        target = _resolve_local_module(root, dotted)
        if target is None:
            continue  # external/std-lib import: no local node, never fabricate one
        dst = file_index.get(str(target))
        if dst is not None and dst != file_idx:
            graph.edges.append(GraphEdge(kind="imports", src=file_idx, dst=dst))
    return graph
