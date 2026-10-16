"""Embedding generation with batching, retries and explicit failure reporting.

The contract that matters here: **failed embedding generation is never reported
as successful semantic indexing**. Every call returns an :class:`EmbeddingOutcome`
that records the model, dimension, how many texts were generated, how many
failed, and why. Callers persist that status alongside the vectors (or the
absence of them).

``embed_texts`` in :mod:`retrieval.embeddings.embed` remains the "give me
vectors or raise" helper for query-time use; this module is the ingestion path,
where partial failure is normal and must be surfaced rather than raised.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from enum import StrEnum

from retrieval.config import get_settings
from retrieval.embeddings.embed import embeddings_enabled, sentence_transformers_available

logger = logging.getLogger(__name__)


class EmbeddingStatus(StrEnum):
    """Value set stored in ``embedding_status`` (schema.sql / migration 0003)."""

    EMBEDDED = "EMBEDDED"
    FAILED = "FAILED"
    STALE = "STALE"
    SKIPPED = "SKIPPED"
    NOT_REQUESTED = "NOT_REQUESTED"
    UNKNOWN = "UNKNOWN"


@dataclass(slots=True)
class EmbeddingOutcome:
    """Result of a batched embedding run."""

    model: str
    dim: int
    requested: int = 0
    generated: int = 0
    failed: int = 0
    status: EmbeddingStatus = EmbeddingStatus.NOT_REQUESTED
    error: str | None = None
    vectors: list[list[float] | None] = field(default_factory=list)
    attempts: int = 0

    @property
    def ok(self) -> bool:
        return self.status is EmbeddingStatus.EMBEDDED and self.failed == 0

    @property
    def status_for_document(self) -> str:
        """Per-document status: a text is only embedded if it has a vector."""

        return EmbeddingStatus.EMBEDDED if self.ok else self.failed_status()

    def failed_status(self) -> str:
        if self.status in (EmbeddingStatus.SKIPPED, EmbeddingStatus.NOT_REQUESTED):
            return self.status.value
        return EmbeddingStatus.FAILED.value

    def as_stats(self) -> dict[str, object]:
        return {
            "model": self.model,
            "dim": self.dim,
            "requested": self.requested,
            "generated": self.generated,
            "failed": self.failed,
            "status": self.status.value,
            "error": self.error,
        }


def embedding_available() -> bool:
    """Whether real vectors can be produced right now."""

    return embeddings_enabled() and sentence_transformers_available()


def embed_texts_batched(
    texts: list[str],
    *,
    model_name: str | None = None,
    batch_size: int | None = None,
    max_retries: int | None = None,
) -> EmbeddingOutcome:
    """Embed ``texts`` in batches with retries.

    Returns an outcome where ``vectors[i]`` is the vector for ``texts[i]`` or
    ``None`` when that text could not be embedded. Never raises for model or
    dependency problems — check ``outcome.status`` / ``outcome.error``.
    """

    settings = get_settings()
    model = model_name or settings.embedding_model
    dim = settings.embedding_dim
    batch_size = max(1, batch_size or settings.embedding_batch_size)
    max_retries = max(1, max_retries if max_retries is not None else settings.embedding_max_retries)

    outcome = EmbeddingOutcome(
        model=model,
        dim=dim,
        requested=len(texts),
        vectors=[None] * len(texts),
    )
    if not texts:
        outcome.status = EmbeddingStatus.NOT_REQUESTED
        return outcome

    if not embeddings_enabled():
        outcome.status = EmbeddingStatus.SKIPPED
        outcome.error = "embeddings disabled (RETRIEVAL_EMBEDDINGS_ENABLED=false)"
        logger.info("Embeddings skipped: %s", outcome.error)
        return outcome

    if not sentence_transformers_available():
        outcome.status = EmbeddingStatus.FAILED
        outcome.error = "sentence-transformers is not installed; install the 'ml' extra"
        logger.error("Embedding failed: %s", outcome.error)
        return outcome

    from retrieval.embeddings.model import get_embedder

    embedder = get_embedder()
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        vectors, error = _embed_batch_with_retry(
            embedder,
            batch,
            max_retries=max_retries,
            backoff=settings.embedding_retry_backoff_seconds,
        )
        if vectors is None:
            outcome.failed += len(batch)
            outcome.error = error
            logger.error(
                "Embedding batch [%d:%d) failed after %d attempt(s): %s",
                start,
                start + len(batch),
                max_retries,
                error,
            )
            continue
        for offset, vector in enumerate(vectors):
            if isinstance(vector, list) and len(vector) == dim:
                outcome.vectors[start + offset] = vector
                outcome.generated += 1
            else:
                outcome.failed += 1
                outcome.error = f"unexpected vector dimension for item {start + offset}"
        outcome.attempts += 1

    if outcome.failed == 0:
        outcome.status = EmbeddingStatus.EMBEDDED
        logger.info(
            "Embedded %d/%d texts with %s (dim=%d)",
            outcome.generated,
            outcome.requested,
            model,
            dim,
        )
    else:
        outcome.status = EmbeddingStatus.FAILED
        outcome.error = outcome.error or "embedding generation failed"
        logger.error(
            "Embedding finished with failures: %d/%d failed (model=%s)",
            outcome.failed,
            outcome.requested,
            model,
        )
    return outcome


def _embed_batch_with_retry(
    embedder: object,
    batch: list[str],
    *,
    max_retries: int,
    backoff: float,
) -> tuple[list[list[float]] | None, str | None]:
    """Return ``(vectors, None)`` or ``(None, error)`` after ``max_retries``."""

    last_error = "unknown error"
    for attempt in range(1, max_retries + 1):
        try:
            vectors = embedder.embed_texts(batch)  # type: ignore[attr-defined]
            return list(vectors), None
        except Exception as exc:  # noqa: BLE001 - reported to the caller, not raised
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt < max_retries:
                delay = backoff * (2 ** (attempt - 1))
                logger.warning(
                    "Embedding attempt %d/%d failed (%s); retrying in %.1fs",
                    attempt,
                    max_retries,
                    last_error,
                    delay,
                )
                time.sleep(delay)
    return None, last_error


def validate_vector_dimension(conn) -> None:
    """Fail loudly when the configured model cannot be stored in the schema.

    ``indexed_documents.embedding`` is declared ``vector(384)``; a model with a
    different dimension would make every insert fail obscurely.
    """

    settings = get_settings()
    row = conn.execute(
        """
        SELECT atttypmod
        FROM pg_attribute
        WHERE attrelid = 'indexed_documents'::regclass
          AND attname = 'embedding'
          AND NOT attisdropped
        """
    ).fetchone()
    if row is None:
        return
    # pgvector reports the dimension in atttypmod for vector(n).
    if settings.embedding_dim != int(row[0]):
        raise ValueError(
            f"EMBEDDING_DIM={settings.embedding_dim} does not match the schema vector "
            f"dimension {int(row[0])}; rebuild the column or align the model."
        )
