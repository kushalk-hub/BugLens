"""Sentence-transformers model loading and caching.

One model (``EMBEDDING_MODEL``, default ``all-MiniLM-L6-v2``, dim 384) is
shared by indexing and querying. The model is loaded lazily and cached for the
process lifetime so it is never re-downloaded per request.
"""

from __future__ import annotations

import threading
from functools import lru_cache
from typing import Protocol, runtime_checkable

from retrieval.config import get_settings


@runtime_checkable
class Embedder(Protocol):
    """Minimal embedding interface used by indexing and search."""

    dimension: int

    def embed_texts(self, texts: list[str]) -> list[list[float]]:  # pragma: no cover
        ...

    def embed_query(self, text: str) -> list[float]:  # pragma: no cover
        ...


class SentenceTransformerEmbedder:
    """Lazy, thread-safe wrapper around ``sentence_transformers.SentenceTransformer``."""

    def __init__(self, model_name: str, dimension: int) -> None:
        self.model_name = model_name
        self.dimension = dimension
        self._model = None
        self._lock = threading.Lock()

    def _load(self):  # type: ignore[no-untyped-def]
        if self._model is None:
            with self._lock:
                if self._model is None:
                    from sentence_transformers import SentenceTransformer

                    self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._load()
        vectors = model.encode(
            list(texts),
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        return [vector.tolist() for vector in vectors]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]


@lru_cache(maxsize=1)
def get_embedder() -> Embedder:
    """Return the process-wide embedder (cached)."""

    settings = get_settings()
    return SentenceTransformerEmbedder(settings.embedding_model, settings.embedding_dim)
