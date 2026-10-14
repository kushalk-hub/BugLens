"""Tests for folding comments / previous fixes into a document body."""

from __future__ import annotations

from retrieval.indexing.enrichment import (
    enrich_body,
    enrich_record_body,
    format_comments,
)


def test_format_comments_handles_string_list_and_mapping() -> None:
    assert format_comments(None) == ""
    assert format_comments("just text") == "just text"
    assert format_comments(["a", "", "b"]) == "a\nb"
    assert format_comments({"author": "ada", "body": "looks fixed"}) == "ada: looks fixed"
    assert format_comments([{"user": "bob", "text": "same here"}, "plain"]) == (
        "bob: same here\nplain"
    )


def test_enrich_body_is_additive_and_labels_sections() -> None:
    body = enrich_body(
        "Symptom: totals were wrong",
        root_cause="coupon ran before discount",
        previous_fix="compute coupon on the discounted amount",
        comments=[{"author": "ada", "body": "confirmed on staging"}],
    )
    assert body.startswith("Symptom: totals were wrong")
    assert "Root cause: coupon ran before discount" in body
    assert "Previous fix: compute coupon on the discounted amount" in body
    assert "Comments:\nada: confirmed on staging" in body


def test_enrich_body_without_extras_is_unchanged() -> None:
    assert enrich_body("only a body") == "only a body"
    assert enrich_body(None) == ""
    assert enrich_body("x", root_cause="", previous_fix="", comments=[]) == "x"


def test_enrich_record_body_reads_alternate_keys() -> None:
    assert enrich_body(None, previous_fix="fix body") == "Previous fix: fix body"
    record = {"body": "b", "fix": "the fix", "comments": "c1"}
    assert enrich_record_body(record) == "b\nPrevious fix: the fix\nComments:\nc1"
    assert enrich_record_body({"body": "b", "previous_fix": "the fix"}) == (
        "b\nPrevious fix: the fix"
    )
