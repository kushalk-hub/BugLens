"""Deterministic, dependency-free TF-IDF scorer.

Used as the semantic fallback when embeddings are disabled or unavailable, so
retrieval still produces a semantic signal offline. It is not a replacement for
sentence embeddings; it only ranks by lexical overlap.
"""

from __future__ import annotations

import math
import re
from collections import Counter

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Lowercase word tokenizer."""

    return _TOKEN_RE.findall(text.lower())


class TfidfIndex:
    """An in-memory TF-IDF index over ``(id, text)`` pairs."""

    def __init__(self) -> None:
        self._vectors: dict[str, dict[str, float]] = {}
        self._idf: dict[str, float] = {}

    def build(self, docs: list[tuple[str, str]]) -> TfidfIndex:
        doc_tokens: list[tuple[str, list[str]]] = [(i, tokenize(t)) for i, t in docs]
        doc_count = len(doc_tokens)
        document_frequency: Counter[str] = Counter()
        for _, tokens in doc_tokens:
            document_frequency.update(set(tokens))

        self._idf = {
            term: math.log((doc_count + 1) / (df + 1)) + 1.0
            for term, df in document_frequency.items()
        }
        self._vectors = {}
        for doc_id, tokens in doc_tokens:
            if not tokens:
                continue
            counts = Counter(tokens)
            total = len(tokens)
            vector = {
                term: (count / total) * self._idf.get(term, 0.0)
                for term, count in counts.items()
            }
            self._vectors[doc_id] = _l2_normalize(vector)
        return self

    def score(self, query: str) -> list[tuple[str, float]]:
        tokens = tokenize(query)
        if not tokens or not self._vectors:
            return []
        counts = Counter(tokens)
        total = len(tokens)
        query_vector = _l2_normalize(
            {
                term: (count / total) * self._idf.get(term, 0.0)
                for term, count in counts.items()
            }
        )
        scored: list[tuple[str, float]] = []
        for doc_id, vector in self._vectors.items():
            similarity = sum(
                weight * query_vector.get(term, 0.0) for term, weight in vector.items()
            )
            if similarity > 0.0:
                scored.append((doc_id, similarity))
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored


def _l2_normalize(vector: dict[str, float]) -> dict[str, float]:
    norm = math.sqrt(sum(value * value for value in vector.values()))
    if norm == 0.0:
        return vector
    return {term: value / norm for term, value in vector.items()}


def build_tfidf_index(docs: list[tuple[str, str]]) -> TfidfIndex:
    """Convenience constructor: build a TF-IDF index from documents."""

    return TfidfIndex().build(docs)
