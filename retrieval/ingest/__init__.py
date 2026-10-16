"""Unified document ingestion and indexing workflow.

``ingest`` is the one place that turns source documents into searchable rows:
validate → normalise → chunk → embed → persist → report. Concrete sources
(seeds, Confluence, RCA files) supply documents; this package does the work.

Statistics are returned (never guessed): if embeddings or writes failed, the
report says so.
"""

from retrieval.ingest.stats import IngestStats, empty_stats

__all__ = ["IngestStats", "empty_stats"]
