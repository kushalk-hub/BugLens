"""Relevance-quality gates for the hybrid pipeline (Phase 4).

These pin the behaviour that keeps unrelated documents out of results:

* the trigram floor is applied absolutely (trigram similarity *is* calibrated on
  this corpus, unlike cosine similarity);
* the vector candidate list is capped rather than thresholded with a fabricated
  cosine floor;
* the reported semantic backend tells the truth about index coverage.
"""

from __future__ import annotations

import pytest

from retrieval.config import get_settings
from retrieval.db import upsert_document
from retrieval.hybrid_search import search as search_module
from retrieval.hybrid_search.fuzzy import search_fuzzy
from retrieval.hybrid_search.search import RetrievalOutcome
from retrieval.indexing.loader import normalize

QUERY = "checkout total is wrong when a coupon is applied"

STRONG = normalize(
    source_type="RCA",
    external_id="PAY-900",
    title=QUERY,
    body=f"{QUERY}. Root cause: coupon applied to the original subtotal.",
    source_url="confluence://RCA/PAY-900",
    synthetic=True,
)

WEAK = normalize(
    source_type="JIRA",
    external_id="NET-1",
    title="Mail compose window charset selection is ignored",
    body="Selecting a charset in the mail compose window has no effect at all.",
    source_url="confluence://JIRA/NET-1",
    synthetic=True,
)


def test_fuzzy_floor_default_is_calibrated() -> None:
    # Guards against a silent revert to the old, noise-admitting 0.05 floor.
    assert get_settings().retrieval_min_fuzzy_similarity == pytest.approx(0.28)
    assert get_settings().retrieval_vector_candidate_limit == 25


def test_fuzzy_floor_excludes_unrelated_documents(conn) -> None:
    conn.execute("DELETE FROM indexed_documents")
    strong_id = upsert_document(conn, STRONG)
    weak_id = upsert_document(conn, WEAK)

    results = dict(search_fuzzy(conn, QUERY, top_k=10))
    assert strong_id in results
    assert weak_id not in results, "unrelated document slipped past the trigram floor"

    # Proof the exclusion is the floor and not paragraph-level luck.
    permissive = dict(search_fuzzy(conn, QUERY, top_k=10, min_similarity=0.0))
    assert weak_id in permissive


def test_vector_candidate_limit_caps_semantic_stage(conn, monkeypatch) -> None:
    conn.execute("DELETE FROM indexed_documents")
    captured: dict[str, int] = {}

    def _fake_semantic(_conn, _query, top_k, sources=None, filters=None):
        captured["top_k"] = top_k
        return [], {}

    monkeypatch.setattr(
        search_module, "search_semantic_with_sections", _fake_semantic
    )
    outcome = search_module.search_history_detailed(QUERY, top_k=10, conn=conn)
    settings = get_settings()
    expected = min(settings.retrieval_candidate_limit, settings.retrieval_vector_candidate_limit)
    assert captured["top_k"] == expected == 25
    # Empty index still reports counts honestly.
    assert outcome.embedded_documents == 0
    assert outcome.indexed_documents == 0


def test_semantic_backend_reports_missing_vectors(conn, monkeypatch) -> None:
    from retrieval.hybrid_search import semantic

    class _Settings:
        retrieval_embeddings_enabled = True
        embedding_model = "test-model"

    monkeypatch.setattr(semantic, "get_settings", lambda: _Settings())
    monkeypatch.setattr(semantic, "sentence_transformers_available", lambda: True)

    conn.execute("DELETE FROM indexed_documents")
    assert semantic.semantic_backend(conn) == "tfidf-fallback (no stored vectors)"

    from pgvector import Vector

    doc_id = upsert_document(conn, STRONG)
    conn.execute(
        "UPDATE indexed_documents SET embedding = %s WHERE id = %s",
        (Vector([0.0] * 384), doc_id),
    )
    assert semantic.semantic_backend(conn) == "pgvector+test-model"


def test_warnings_surface_in_failures_without_failing() -> None:
    outcome = RetrievalOutcome(query="q")
    outcome.warnings.append("embeddings not built")
    assert "embeddings not built" in outcome.failures
    assert outcome.as_dict()["embedded_documents"] == 0
    assert outcome.ok is True  # a warning is not a stage failure
