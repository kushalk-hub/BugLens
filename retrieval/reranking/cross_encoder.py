"""Optional cross-encoder reranker.

Disabled by default (``RERANKER_ENABLED=false``). When enabled it rescores the
top-k hybrid candidates with a cross-encoder for better precision. Kept
optional so the base install has no extra model dependency.
"""

from __future__ import annotations

import threading
from functools import lru_cache

from retrieval.config import get_settings
from shared.api_contracts.models import HistoryMatch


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
        """Return ``matches`` reordered (and rescored) by cross-encoder relevance."""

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
            match.model_copy(update={"score": round(float(score), 4)})
            for match, score in ranked
        ]


@lru_cache(maxsize=1)
def get_reranker() -> CrossEncoderReranker:
    return CrossEncoderReranker(get_settings().reranker_model)


def maybe_rerank(query: str, matches: list[HistoryMatch]) -> list[HistoryMatch]:
    """Rerank only when enabled and the reranker is importable; else no-op."""

    if not get_settings().reranker_enabled:
        return matches
    try:
        return get_reranker().rerank(query, matches)
    except Exception:  # pragma: no cover - optional dependency/model missing
        return matches
