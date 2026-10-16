"""Small deterministic Python source localizer for the configured demo repository."""
from __future__ import annotations

import ast
import re
from pathlib import Path

from shared.api_contracts.models import CodeLocation, HistoryMatch, InvestigationCreateRequest


def localize(request: InvestigationCreateRequest, history: list[HistoryMatch], *, root: Path | None = None) -> list[CodeLocation]:
    if root is None:
        return []
    words = set(re.findall(r"[a-z_]{3,}", " ".join((request.title, request.description, request.repro_steps or "", request.stack_trace or "")).lower()))
    hints = {Path(f).as_posix().lower() for match in history for f in match.affected_files}
    ranked: list[tuple[int, CodeLocation]] = []
    for path in root.rglob("*.py"):
        if any(part in {".git", "__pycache__", ".venv", "venv"} for part in path.parts):
            continue
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source)
        except (OSError, UnicodeError, SyntaxError):
            continue
        relative = path.relative_to(root.parent.parent if root.name == "tinyroute" else root).as_posix()
        file_terms = set(re.findall(r"[a-z_]{3,}", (path.stem + " " + source).lower()))
        hint_score = 4 if any(path.as_posix().lower().endswith(h) or relative.lower().endswith(h) for h in hints) else 0
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            symbol_terms = set(re.findall(r"[a-z_]{3,}", node.name.lower()))
            score = hint_score + len(words & symbol_terms) * 3 + min(2, len(words & file_terms))
            if score >= 2:
                ranked.append((score, CodeLocation(file_path=relative, symbol=node.name, start_line=node.lineno,
                    end_line=getattr(node, "end_lineno", node.lineno), reason="Name and source text overlap the reported behavior.")))
    ranked.sort(key=lambda item: (-item[0], item[1].file_path, item[1].start_line or 0))
    return [location for _, location in ranked[:8]]
