"""Reciprocal Rank Fusion (RRF).

Merges several ranked id lists into a single score per id::

    score(id) = sum over lists of weight(list) / (k + rank(id))

Higher ``k`` flattens the influence of top ranks; the canonical default is 60.
Weights let one retriever contribute more than another (e.g. trust vector
search over fuzzy when embeddings are real) and are configurable via
``RETRIEVAL_WEIGHT_*``.
"""

from __future__ import annotations


def rrf(
    rankings: list[list[str]],
    k: int = 60,
    weights: list[float] | None = None,
) -> dict[str, float]:
    """Fuse ranked id lists into ``{id: score}``.

    ``weights[i]`` scales ``rankings[i]``; defaults to 1.0 for every list.
    """

    if weights is None:
        weights = [1.0] * len(rankings)
    if len(weights) != len(rankings):  # pragma: no cover - programming error
        raise ValueError("weights must be the same length as rankings")

    scores: dict[str, float] = {}
    for ranking, weight in zip(rankings, weights, strict=False):
        if weight <= 0:
            continue
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + weight / (k + rank)
    return scores


def max_rrf_score(
    num_lists: int, k: int = 60, weights: list[float] | None = None
) -> float:
    """The score an id would get if it ranked first in every participating list."""

    if num_lists <= 0:
        return 0.0
    if weights is None:
        weights = [1.0] * num_lists
    positive = [weight for weight in weights if weight > 0]
    return sum(positive) / (k + 1)


def normalize_scores(
    scores: dict[str, float],
    num_lists: int,
    k: int = 60,
    weights: list[float] | None = None,
) -> dict[str, float]:
    """Scale RRF scores to ``[0, 1]`` where 1.0 = first in every list."""

    ceiling = max_rrf_score(num_lists, k, weights)
    if ceiling <= 0.0:
        return {}
    return {doc_id: score / ceiling for doc_id, score in scores.items()}
