"""Tests for Reciprocal Rank Fusion."""

from __future__ import annotations

from retrieval.hybrid_search.rrf import normalize_scores, rrf


def test_rrf_rewards_consensus() -> None:
    semantic = ["a", "b", "c"]
    keyword = ["b", "a"]
    scores = rrf([semantic, keyword], k=60)
    assert scores["a"] > scores["c"]
    assert scores["b"] > scores["c"]
    assert scores["a"] == scores["b"]


def test_rrf_handles_empty() -> None:
    assert rrf([], k=60) == {}
    assert rrf([[], []], k=60) == {}


def test_normalize_scores_bounds_top() -> None:
    fused = rrf([["a", "b"]], k=60)
    normalized = normalize_scores(fused, num_lists=1, k=60)
    assert normalized["a"] == 1.0
    assert 0.0 < normalized["b"] < 1.0
