"""Internal symbol model (structure only, never a root-cause claim)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Symbol:
    file_path: str
    name: str
    kind: str
    start_line: int | None = None
    end_line: int | None = None
