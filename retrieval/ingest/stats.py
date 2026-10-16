"""Ingestion statistics (§9): one object that makes a run reportable.

``ok`` is deliberately strict — a run that produced embeddings for only part of
the corpus, or that lost documents to a database error, is *not* reported as a
success.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class IngestStats:
    """Counters for a single ingestion / indexing run."""

    source: str = ""
    discovered: int = 0
    inserted: int = 0
    updated: int = 0
    skipped: int = 0
    documents_failed: int = 0
    deleted: int = 0
    chunks_created: int = 0
    embeddings_generated: int = 0
    embedding_failures: int = 0
    duration_ms: int = 0
    embedding_model: str | None = None
    embedding_status: str | None = None
    errors: list[str] = field(default_factory=list)

    @property
    def processed(self) -> int:
        return self.inserted + self.updated

    @property
    def ok(self) -> bool:
        """True only when nothing failed and nothing was silently dropped."""

        return (
            self.documents_failed == 0
            and self.embedding_failures == 0
            and not self.errors
            and self.processed == self.discovered - self.skipped
        )

    @property
    def status(self) -> str:
        if self.ok:
            return "COMPLETED"
        if self.processed == 0 and self.errors:
            return "FAILED"
        return "COMPLETED_WITH_ERRORS" if self.errors or self.documents_failed else "FAILED"

    def add_error(self, message: str) -> None:
        self.errors.append(message)

    def merge(self, other: IngestStats) -> None:
        """Accumulate another run's counters (used per source / per batch)."""

        self.discovered += other.discovered
        self.inserted += other.inserted
        self.updated += other.updated
        self.skipped += other.skipped
        self.documents_failed += other.documents_failed
        self.deleted += other.deleted
        self.chunks_created += other.chunks_created
        self.embeddings_generated += other.embeddings_generated
        self.embedding_failures += other.embedding_failures
        self.duration_ms += other.duration_ms
        self.errors.extend(other.errors)
        if other.embedding_status and other.embedding_status != "EMBEDDED":
            self.embedding_status = other.embedding_status
        if other.embedding_model:
            self.embedding_model = other.embedding_model

    def as_dict(self) -> dict[str, object]:
        return {
            "source": self.source,
            "status": self.status,
            "documents_discovered": self.discovered,
            "documents_inserted": self.inserted,
            "documents_updated": self.updated,
            "documents_skipped": self.skipped,
            "documents_failed": self.documents_failed,
            "documents_deleted": self.deleted,
            "chunks_created": self.chunks_created,
            "embeddings_generated": self.embeddings_generated,
            "embedding_failures": self.embedding_failures,
            "embedding_model": self.embedding_model,
            "embedding_status": self.embedding_status,
            "duration_ms": self.duration_ms,
            "errors": list(self.errors),
        }

    def render(self) -> str:
        """Human-readable report for CLI output / logs."""

        lines = [
            f"Ingestion {self.status} ({self.source or 'unknown source'})",
            f"  documents discovered : {self.discovered}",
            f"  documents inserted   : {self.inserted}",
            f"  documents updated    : {self.updated}",
            f"  documents skipped    : {self.skipped}",
            f"  documents failed     : {self.documents_failed}",
            f"  documents deleted    : {self.deleted}",
            f"  chunks created       : {self.chunks_created}",
            f"  embeddings generated : {self.embeddings_generated}",
            f"  embedding failures   : {self.embedding_failures}",
            f"  embedding model      : {self.embedding_model or 'n/a'}"
            f" ({self.embedding_status or 'n/a'})",
            f"  total time           : {self.duration_ms} ms",
        ]
        if self.errors:
            lines.append("  errors:")
            lines.extend(f"    - {message}" for message in self.errors)
        return "\n".join(lines)


def empty_stats(source: str = "") -> IngestStats:
    return IngestStats(source=source)
