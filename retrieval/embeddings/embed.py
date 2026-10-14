"""Convenience wrappers for embedding text.

Embedding is local (no per-request API cost). When embeddings are disabled or
the sentence-transformers package/model is unavailable, callers fall back to the
deterministic TF-IDF scorer in ``retrieval.indexing.tfidf``.
"""

from __future__ import annotations

import importlib.util

from retrieval.config import get_settings
from retrieval.embeddings.model import get_embedder


def embeddings_enabled() -> bool:
    """Whether the configured embeddings path is switched on."""

    return get_settings().retrieval_embeddings_enabled


def sentence_transformers_available() -> bool:
    """Whether the ``sentence_transformers`` package can be imported."""

    return importlib.util.find_spec("sentence_transformers") is not None


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a batch of texts into normalised vectors."""

    return get_embedder().embed_texts(texts)


def embed_query(text: str) -> list[float]:
    """Embed a single query string."""

    return get_embedder().embed_query(text)
