"""Tests for section-level chunking."""

from __future__ import annotations

from retrieval.indexing.chunker import chunk_sections


def test_empty_body_yields_no_chunks() -> None:
    assert chunk_sections("") == []
    assert chunk_sections("   \n  ") == []


def test_short_sections_merge() -> None:
    body = "First symptom.\n\nRoot cause here.\n\nFix applied."
    chunks = chunk_sections(body, max_chars=800)
    assert len(chunks) == 1
    assert "Root cause" in chunks[0]


def test_oversized_block_is_hard_wrapped() -> None:
    body = "x" * 1000
    chunks = chunk_sections(body, max_chars=300)
    assert len(chunks) >= 4
    assert all(len(chunk) <= 300 for chunk in chunks)
    assert "".join(chunks) == body


def test_many_small_sections_split_at_limit() -> None:
    body = "\n\n".join(["paragraph " + str(i) for i in range(60)])
    chunks = chunk_sections(body, max_chars=120)
    assert len(chunks) > 1
    assert all(len(chunk) <= 120 for chunk in chunks)
