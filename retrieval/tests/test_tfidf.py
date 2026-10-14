"""Tests for the deterministic TF-IDF fallback scorer."""

from __future__ import annotations

from retrieval.indexing.tfidf import build_tfidf_index, tokenize


def test_tokenize_lowercases_and_splits() -> None:
    assert tokenize("Coupon & Discount!") == ["coupon", "discount"]


def test_relevant_document_ranks_first() -> None:
    docs = [
        ("coupon", "coupon discount ordering subtotal"),
        ("timeout", "inventory lookup network timeout retry"),
    ]
    index = build_tfidf_index(docs)
    ranked = index.score("coupon applied on the wrong subtotal")
    assert ranked
    assert ranked[0][0] == "coupon"


def test_no_overlap_scores_nothing() -> None:
    index = build_tfidf_index([("a", "coupon discount")])
    assert index.score("zzzz xyzzy") == []
