"""End-to-end hybrid search tests (PostgreSQL; rolled back after each test)."""

from __future__ import annotations

from retrieval.db import upsert_document
from retrieval.hybrid_search.search import search_history
from retrieval.indexing.loader import normalize

COUPON_DOC = normalize(
    source_type="RCA",
    external_id="PAY-108",
    title="PAY-108 coupon and discount ordering",
    body=(
        "Symptom: totals were too large when a percentage coupon and a percentage "
        "discount were combined.\nRoot cause: the coupon was computed against the "
        "original subtotal instead of the discounted amount.\nAffected files: "
        "shop/pricing.py."
    ),
    source_url="confluence://RCA/PAY-108",
    affected_files=["shop/pricing.py"],
    synthetic=True,
)

TIMEOUT_DOC = normalize(
    source_type="RCA",
    external_id="INV-409",
    title="INV-409 inventory lookup timeout",
    body="Inventory lookups timed out under load because a network call had no timeout.",
    source_url="confluence://RCA/INV-409",
    affected_files=["shop/inventory.py"],
    synthetic=True,
)


def _seed(conn) -> None:
    conn.execute("DELETE FROM indexed_documents")
    for doc in (COUPON_DOC, TIMEOUT_DOC):
        upsert_document(conn, doc)


def test_true_historical_match_ranks_in_top_k(conn) -> None:
    _seed(conn)
    results = search_history(
        "checkout total is wrong when a coupon and a discount are combined",
        top_k=5,
        conn=conn,
    )
    assert results, "expected at least one historical match"
    assert results[0].record_id
    assert results[0].source_url == "confluence://RCA/PAY-108"
    assert results[0].synthetic is True
    assert "shop/pricing.py" in results[0].affected_files
    assert results[0].score > 0.0


def test_no_match_returns_empty_list(conn) -> None:
    _seed(conn)
    results = search_history("zzzzzz qqqqqq xyzzy plugh", top_k=5, conn=conn)
    assert results == []


def test_empty_query_returns_empty_list(conn) -> None:
    _seed(conn)
    assert search_history("   ", top_k=5, conn=conn) == []


def test_scores_are_descending(conn) -> None:
    _seed(conn)
    results = search_history("coupon discount subtotal inventory timeout", top_k=5, conn=conn)
    scores = [match.score for match in results]
    assert scores == sorted(scores, reverse=True)


def test_persists_source_references_for_investigation(conn) -> None:
    _seed(conn)
    investigation_id = conn.execute(
        "INSERT INTO investigations DEFAULT VALUES RETURNING id::text"
    ).fetchone()[0]
    results = search_history(
        "coupon and discount combined wrong total",
        top_k=3,
        conn=conn,
        investigation_id=investigation_id,
    )
    assert results
    stored = conn.execute(
        "SELECT count(*) FROM source_references WHERE investigation_id = %s",
        (investigation_id,),
    ).fetchone()[0]
    assert stored == len(results)
