"""Configurable reranking with an explicitly-labelled fallback.

Three outcomes are never conflated:

``disabled``           Reranking is switched off (``RERANKER_ENABLED=false``).
``cross_encoder``      A real cross-encoder rescoring actually ran.
``lexical_fallback``   The cross-encoder was requested but unavailable, so a
                       lightweight deterministic scorer was used instead.
``unavailable``        Reranking was requested but could not run at all.
``not_applicable``     Fewer than two candidates; reordering is meaningless.

The caller stores the mode with the result, so the API can say *how* the
ranking was produced rather than implying a cross-encoder ran when it did not.
"""

from __future__ import annotations

import logging
import threading
from functools import lru_cache

from retrieval.config import get_settings
from retrieval.indexing.tfidf import build_tfidf_index
from shared.api_contracts.models import HistoryMatch

logger = logging.getLogger(__name__)

DISABLED = "disabled"
CROSS_ENCODER = "cross_encoder"
LEXICAL_FALLBACK = "lexical_fallback"
UNAVAILABLE = "unavailable"
NOT_APPLICABLE = "not_applicable"


class CrossEncoderReranker:
    """Lazy, thread-safe wrapper around ``sentence_transformers.CrossEncoder``."""

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self._model = None
        self._lock = threading.Lock()

    def _load(self):  # type: ignore[no-untyped-def]
        if self._model is None:
            with self._lock:
                if self._model is None:
                    from sentence_transformers import CrossEncoder

                    self._model = CrossEncoder(self.model_name)
        return self._model

    def rerank(self, query: str, matches: list[HistoryMatch]) -> list[HistoryMatch]:
        """Return ``matches`` reordered with ``rerank_score`` set.

        The fusion ``score`` is left untouched — cross-encoder outputs live on a
        different scale and must not overwrite it.
        """

        if len(matches) < 2:
            return matches
        model = self._load()
        pairs = [(query, f"{match.title}\n{match.snippet}") for match in matches]
        scores = model.predict(pairs)
        ranked = sorted(
            zip(matches, scores, strict=False),
            key=lambda item: float(item[1]),
            reverse=True,
        )
        return [
            match.model_copy(update={"rerank_score": round(float(score), 4)})
            for match, score in ranked
        ]


@lru_cache(maxsize=1)
def get_reranker() -> CrossEncoderReranker:
    return CrossEncoderReranker(get_settings().reranker_model)


def _lexical_rerank(query: str, matches: list[HistoryMatch]) -> list[HistoryMatch]:
    """Deterministic query/document TF-IDF cosine — the labelled fallback.

    This is *not* a cross-encoder: it only measures lexical overlap, so it is
    reported as ``lexical_fallback`` and never as ``cross_encoder``. As with the
    cross-encoder it only sets ``rerank_score``; ``score`` keeps the fusion value.
    """

    if len(matches) < 2:
        return matches
    docs = [(match.record_id, f"{match.title}\n{match.snippet}") for match in matches]
    scores = dict(build_tfidf_index(docs).score(query))
    if not any(value > 0 for value in scores.values()):
        return matches
    rescored = [
        match.model_copy(
            update={"rerank_score": round(float(scores.get(match.record_id, 0.0)), 4)}
        )
        for match in matches
    ]
    return sorted(rescored, key=lambda item: item.rerank_score or 0.0, reverse=True)


def rerank_with_status(
    query: str,
    matches: list[HistoryMatch],
    *,
    max_candidates: int | None = None,
) -> tuple[list[HistoryMatch], str, str | None]:
    """Rerank ``matches`` and report *how* (or why not).

    Returns ``(matches, mode, error)``. Only the top ``max_candidates``
    candidates are scored — a cross-encoder over a large candidate set is slow
    for little gain.
    """

    settings = get_settings()
    if not settings.reranker_enabled:
        return matches, DISABLED, None
    if len(matches) < 2:
        return matches, NOT_APPLICABLE, None

    limited = matches if max_candidates is None else matches[:max_candidates]

    try:
        rescored = get_reranker().rerank(query, limited)
        tail = matches[len(limited) :]
        return rescored + tail, CROSS_ENCODER, None
    except Exception as exc:  # noqa: BLE001 - optional dependency/model missing
        reason = f"{type(exc).__name__}: {exc}"
        logger.info("Cross-encoder reranker unavailable (%s)", reason)

    if settings.reranker_fallback_enabled:
        return _lexical_rerank(query, limited), LEXICAL_FALLBACK, reason

    return matches, UNAVAILABLE, reason


def maybe_rerank(query: str, matches: list[HistoryMatch]) -> list[HistoryMatch]:
    """Back-compatible helper: rerank, ignoring the reported mode."""

    return rerank_with_status(query, matches)[0]
