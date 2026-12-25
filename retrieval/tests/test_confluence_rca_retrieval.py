"""Confluence/RCA retrieval end-to-end (Phase 5).

Proves the Phase 5 promises against a real database:

* exported Confluence pages load into the same Document shape as live pages;
* a source-filtered search searches only the requested source;
* root-cause retrieval prefers documents that actually explain the incident;
* a matching chunk vector surfaces its *named section* heading, not a text prefix.
"""

from __future__ import annotations

from pathlib import Path

from retrieval.db import apply_embedding, documents_needing_embedding, upsert_document
from retrieval.hybrid_search import semantic
from retrieval.hybrid_search.rca import search_root_causes
from retrieval.hybrid_search.search import search_history
from retrieval.indexing.chunker import replace_chunks
from retrieval.indexing.loader import content_hash, normalize
from retrieval.integrations.confluence.loader import load_exported_pages
from retrieval.models import Document

SAMPLE_EXPORT = (
    Path(__file__).resolve().parents[2]
    / "database"
    / "seeds"
    / "confluence_export_sample.json"
)

CONFLUENCE_DOC = normalize(
    source_type="CONFLUENCE",
    external_id="SHOP-RUNBOOK",
    title="Checkout pricing runbook",
    body=(
        "Discounts apply before coupons. The coupon is capped at the post-discount "
        "subtotal and rounding happens once at the order total."
    ),
    source_url="https://example.atlassian.net/wiki/spaces/SHOP/pages/90001",
    space_key="SHOP",
)

JIRA_DOC = normalize(
    source_type="JIRA",
    external_id="CHECKOUT-57",
    title="Incorrect tax rounding for multi-item orders",
    body="Tax was rounded per line item then summed, accumulating rounding error.",
    source_url="https://example.atlassian.net/browse/CHECKOUT-57",
)

#: An RCA with a structured root cause, and a Confluence page that only mentions it.
RCA_DOC = Document(
    source_type="RCA",
    external_id="INV-409",
    title="Inventory lookup timeout",
    body="Inventory lookups timed out intermittently under load.",
    metadata={
        "root_cause": "A network call ran without a timeout.",
        "resolution": "Added a timeout.",
    },
    source_url="confluence://RCA/INV-409",
    content_hash=content_hash(
        "Inventory lookup timeout\nInventory lookups timed out intermittently under load."
    ),
)


def test_load_exported_pages_parses_sample_export() -> None:
    documents = load_exported_pages(SAMPLE_EXPORT)

    assert len(documents) == 3
    assert {doc.source_type for doc in documents} == {"CONFLUENCE"}
    assert all(doc.synthetic for doc in documents)
    first = documents[0]
    assert first.space_key == "SHOP"
    assert "<" not in first.body  # storage HTML flattened to text
    assert "Root cause" in first.body


def test_source_filter_returns_only_the_requested_source(conn) -> None:
    conn.execute("DELETE FROM indexed_documents")
    upsert_document(conn, CONFLUENCE_DOC)
    upsert_document(conn, JIRA_DOC)

    results = search_history(
        "discounts before coupons and rounding at the order total",
        top_k=5,
        conn=conn,
        sources=["CONFLUENCE"],
    )

    assert results, "expected the Confluence page to be retrievable"
    assert {match.source_type for match in results} == {"CONFLUENCE"}


def test_root_cause_retrieval_prefers_structured_documents(conn) -> None:
    conn.execute("DELETE FROM indexed_documents")
    upsert_document(conn, RCA_DOC)
    upsert_document(conn, CONFLUENCE_DOC)

    results = search_root_causes(
        "inventory lookups timed out under load",
        top_k=5,
        conn=conn,
        structured_only=True,
    )

    ids = [match.record_id for match in results]
    assert ids, "expected the structured RCA to be returned"
    assert all(match.root_cause for match in results)
    assert not any(match.source_type == "CONFLUENCE" for match in results)


def test_rca_prose_labels_become_structured_metadata(conn) -> None:
    """An RCA that only labels its root cause in prose is still structured."""

    prose_rca = normalize(
        source_type="RCA",
        external_id="PAY-777",
        title="PAY-777 coupon ordering",
        body=(
            "Symptom: totals were larger than expected.\n"
            "Root cause: the coupon used the pre-discount subtotal.\n"
            "Fix: compute the coupon on the discounted amount."
        ),
        source_url="confluence://RCA/PAY-777",
    )

    assert prose_rca.metadata["root_cause"] == "the coupon used the pre-discount subtotal."
    assert prose_rca.metadata["resolution"] == "compute the coupon on the discounted amount."

    conn.execute("DELETE FROM indexed_documents")
    upsert_document(conn, prose_rca)

    results = search_root_causes(
        "coupon used the pre-discount subtotal",
        top_k=5,
        conn=conn,
        structured_only=True,
    )

    assert [match.record_id for match in results]


def test_matching_chunk_vector_surfaces_named_section(conn, monkeypatch) -> None:
    conn.execute("DELETE FROM indexed_documents")
    vector = [1.0] * 384
    doc_id = upsert_document(conn, CONFLUENCE_DOC, embedding=vector)
    replace_chunks(
        conn,
        document_id=doc_id,
        chunks=["The coupon is capped at the post-discount subtotal."],
        embeddings=[vector],
        headings=["Root cause"],
        model="test-model",
    )

    class _Settings:
        retrieval_embeddings_enabled = True
        embedding_model = "test-model"

    monkeypatch.setattr(semantic, "get_settings", lambda: _Settings())
    monkeypatch.setattr(semantic, "sentence_transformers_available", lambda: True)
    monkeypatch.setattr(semantic, "embed_query", lambda _q: vector)

    scores, sections = semantic.search_semantic_with_sections(
        conn, "how is the coupon capped", top_k=5
    )

    ranked_ids = [record_id for record_id, _ in scores]
    assert doc_id in ranked_ids
    assert sections.get(doc_id) == "Root cause"

    # Clean up the injected vector/chunk so the rolled-back fixture stays tidy.
    conn.execute("UPDATE indexed_documents SET embedding = NULL WHERE id = %s", (doc_id,))


def test_reindex_predicate_repairs_missing_chunk_embeddings(conn) -> None:
    conn.execute("DELETE FROM indexed_documents")
    vector = [1.0] * 384
    doc_id = upsert_document(conn, CONFLUENCE_DOC)
    apply_embedding(
        conn,
        document_id=doc_id,
        vector=vector,
        status="EMBEDDED",
        model="test-model",
        dim=384,
        chunk_count=1,
    )
    replace_chunks(
        conn,
        document_id=doc_id,
        chunks=["orphan section"],
        embeddings=[None],
        headings=["Root cause"],
        model="test-model",
    )

    # The document vector is fine, so it is only selected when chunk repair is asked for.
    assert doc_id not in documents_needing_embedding(conn, model="test-model", dim=384)
    assert doc_id in documents_needing_embedding(
        conn, model="test-model", dim=384, include_missing_chunks=True
    )
