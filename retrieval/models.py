"""Internal retrieval data types.

These are intentionally *not* part of ``shared/`` — they never cross a module
boundary. The only cross-module shape is :class:`shared.api_contracts.models.HistoryMatch`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

# Structured RCA fields that are preserved (when present) in ``Document.metadata``
# rather than being flattened away by body enrichment.
RCA_METADATA_FIELDS = (
    "root_cause",
    "resolution",
    "triggering_conditions",
    "contributing_factors",
    "corrective_actions",
    "preventive_actions",
    "affected_services",
    "related_issues",
    "related_prs",
    "related_commits",
    "incident_id",
)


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

    # Source identity / provenance (source-aware retrieval).
    source_system: str = ""
    space_key: str | None = None
    project_key: str | None = None
    component: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    source_modified_at: datetime | None = None

    # Document taxonomy + provenance (migration 0005).
    # document_type says WHAT the record is (BUG, COMMENT, LOG, ...);
    # source_type says WHERE it came from; data_origin says whether it is
    # real recorded history or generated training data.
    document_type: str | None = None
    data_origin: str | None = None
    verification_status: str | None = None
    related_bug_id: str | None = None
    source_uri: str | None = None
    ingest_batch: str | None = None

    @property
    def root_cause(self) -> str | None:
        value = self.metadata.get("root_cause")
        return str(value).strip() if value else None

    @property
    def resolution(self) -> str | None:
        for key in ("resolution", "previous_fix", "fix"):
            value = self.metadata.get(key)
            if value:
                return str(value).strip()
        return None

    @property
    def section_heading(self) -> str | None:
        value = self.metadata.get("heading")
        return str(value).strip() if value else None
