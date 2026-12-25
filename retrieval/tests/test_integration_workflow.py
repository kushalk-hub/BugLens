"""End-to-end retrieval workflow over a live database (Phase 6).

Where the other retrieval tests each prove one piece, this one drives the whole
workflow the way the service uses it: ingest one document from each source
through the real loader, then run a hybrid search and a structured RCA pass and
assert the end-to-end guarantees — successful stages, provenance on every hit,
source fusion, and structured root causes. Skipped automatically when the
database is unreachable (the ``conn`` fixture handles that).
"""

from __future__ import annotations

from retrieval.db import upsert_document
from retrieval.hybrid_search.rca import search_root_causes
from retrieval.hybrid_search.search import search_history_detailed
from retrieval.indexing.loader import normalize

JIRA_DOC = normalize(
    source_type="JIRA",
    external_id="PAY-1",
    title="Checkout total larger than expected",
    body="The checkout total was larger than expected after applying a coupon and a discount.",
    source_url="https://example.atlassian.net/browse/PAY-1",
)

CONFLUENCE_DOC = normalize(
    source_type="CONFLUENCE",
    external_id="KB-1",
    title="Pricing rules",
    body="Discounts apply before coupons; the coupon is capped at the post-discount total.",
    source_url="https://example.atlassian.net/wiki/spaces/SHOP/pages/1",
    space_key="SHOP",
)

RCA_DOC = normalize(
    source_type="RCA",
    external_id="PAY-2",
    title="Coupon ordering incident",
    body=(
        "Symptom: total larger than expected.\n"
        "Root cause: the coupon was applied before the discount.\n"
        "Fix: apply the coupon after the discount."
    ),
    source_url="confluence://RCA/PAY-2",
)


def _seed(conn) -> None:
    # Use the non-committing upsert (not ``load_documents``, which commits) so the
    # ``conn`` fixture's rollback leaves the shared index untouched.
    conn.execute("DELETE FROM indexed_documents")
    for doc in (JIRA_DOC, CONFLUENCE_DOC, RCA_DOC):
        upsert_document(conn, doc)


def test_hybrid_search_runs_end_to_end_and_fuses_sources(conn) -> None:
    _seed(conn)

    outcome = search_history_detailed(
        "checkout total larger than expected after a coupon and discount",
        top_k=10,
        conn=conn,
    )

    assert outcome.ok, outcome.failures
    assert outcome.retrieval_methods, "expected at least one retriever to run"
    assert outcome.matches, "expected the seeded documents to be retrievable"
    # Every hit carries provenance back to a real source document.
    for match in outcome.matches:
        assert match.record_id
        assert match.title
        assert match.source_type

    sources = {match.source_type for match in outcome.matches}
    assert len(sources) >= 2, f"expected cross-source fusion, got {sources}"


def test_structured_rca_pass_in_workflow(conn) -> None:
    _seed(conn)

    results = search_root_causes(
        "the coupon was applied before the discount",
        top_k=5,
        conn=conn,
        structured_only=True,
    )

    assert results, "expected the RCA document to be returned"
    assert all(match.root_cause for match in results)
    assert {match.source_type for match in results} == {"RCA"}
