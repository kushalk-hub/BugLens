"""Reciprocal Rank Fusion (RRF).

Merges several ranked id lists into a single score per id::

    score(id) = sum over lists of 1 / (k + rank(id))

Higher ``k`` flattens the influence of top ranks. The canonical default is 60.
"""

from __future__ import annotations


def rrf(rankings: list[list[str]], k: int = 60) -> dict[str, float]:
    """Fuse ranked id lists into ``{id: score}``."""

    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return scores


def max_rrf_score(num_lists: int, k: int = 60) -> float:
    """The score an id would get if it ranked first in every list."""

    if num_lists <= 0:
        return 0.0
    return num_lists * (1.0 / (k + 1))


def normalize_scores(scores: dict[str, float], num_lists: int, k: int = 60) -> dict[str, float]:
    """Scale RRF scores to ``[0, 1]`` where 1.0 = first in every list."""

    ceiling = max_rrf_score(num_lists, k)
    if ceiling <= 0.0:
        return {}
    return {doc_id: score / ceiling for doc_id, score in scores.items()}
