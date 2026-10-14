"""Internal retrieval data types.

These are intentionally *not* part of ``shared/`` — they never cross a module
boundary. The only cross-module shape is :class:`shared.api_contracts.models.HistoryMatch`.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Document:
    """A normalised historical document ready to index."""

    source_type: str
    external_id: str
    title: str
    body: str
    source_url: str | None = None
    affected_files: list[str] = field(default_factory=list)
    synthetic: bool = True
    content_hash: str | None = None
