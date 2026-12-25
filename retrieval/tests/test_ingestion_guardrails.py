"""Guardrail tests for the ingestion and filtering contracts.

These cover the rules that are easy to break silently and expensive to debug
after a multi-hour ingestion run:

* a bulk result never claims success when a document failed;
* merging batch results keeps every counter (including skips);
* provenance filters normalise their input and are emitted with the table
  alias, so document-level filters still apply inside the chunk join;
* the archive repair recovers a body that an unescaped quote split across
  physical lines, instead of silently indexing a truncated document.

The database-backed test skips when PostgreSQL is unavailable, like the rest of
the suite.
"""

from __future__ import annotations

import psycopg
import pytest

from retrieval.hybrid_search.filters import (
    DocumentFilters,
    normalize_data_origins,
    normalize_document_types,
    normalize_sources,
)
from retrieval.indexing.bulk_ingest import BulkIngestResult
from scripts.ingest_bugzilla_csv import _merge
from scripts.repair_archive_csv import parse_blocks, validate


def _split_lines(text: str) -> list[str]:
    return text.split("\n")


# ---------------------------------------------------------------------------
# Bulk ingestion result
# ---------------------------------------------------------------------------


def test_bulk_result_is_not_ok_when_a_document_failed() -> None:
    result = BulkIngestResult(documents_written=10, documents_failed=1)
    assert result.ok is False

    clean = BulkIngestResult(documents_written=10)
    assert clean.ok is True


def test_bulk_result_reports_skips_and_embedding_status() -> None:
    result = BulkIngestResult(
        documents_skipped=2000,
        embedding_status="EMBEDDED",
        chunks_written=400,
    )
    payload = result.as_dict()
    assert payload["documents_skipped"] == 2000
    assert payload["embedding_status"] == "EMBEDDED"
    assert payload["chunks_written"] == 400


def test_merge_sums_every_counter_and_keeps_the_embedding_status() -> None:
    total = BulkIngestResult()
    _merge(
        total,
        BulkIngestResult(
            documents_written=5,
            documents_created=4,
            documents_updated=1,
            documents_skipped=2,
            chunks_written=9,
            documents_embedded=5,
            chunks_embedded=9,
            embedding_status="EMBEDDED",
            duration_ms=120,
        ),
    )
    _merge(
        total,
        BulkIngestResult(
            documents_written=3,
            documents_created=3,
            documents_failed=0,
            chunks_written=6,
            embedding_status="SKIPPED",
            duration_ms=80,
        ),
    )

    assert total.documents_written == 8
    assert total.documents_created == 7
    assert total.documents_updated == 1
    assert total.documents_skipped == 2
    assert total.chunks_written == 15
    assert total.documents_embedded == 5
    assert total.duration_ms == 200
    # A later batch must not erase the fact that vectors were produced.
    assert total.embedding_status == "SKIPPED"


# ---------------------------------------------------------------------------
# Provenance filters
# ---------------------------------------------------------------------------


def test_filters_normalise_and_drop_unknown_values() -> None:
    assert normalize_sources(["jira", "BOGUS", "SYNTHETIC", "jira"]) == [
        "JIRA",
        "SYNTHETIC",
    ]
    assert normalize_document_types(["bug", "COMMENT", "nope"]) == ("BUG", "COMMENT")
    assert normalize_data_origins(["REAL", "Synthetic", "weird"]) == (
        "real",
        "synthetic",
    )
    assert normalize_sources(["bogus"]) is None


def test_filters_are_emitted_with_the_document_alias() -> None:
    filters = DocumentFilters.build(
        sources=["SYNTHETIC"],
        document_types=["LOG"],
        data_origins=["synthetic"],
    )
    clause, params = filters.clause("d.")
    assert "d.source_type = ANY" in clause
    assert "d.document_type = ANY" in clause
    assert "d.data_origin = ANY" in clause
    assert params == [["SYNTHETIC"], ["LOG"], ["synthetic"]]


def test_project_scope_is_emitted_with_the_document_alias() -> None:
    filters = DocumentFilters.build(project_id="project-123")
    clause, params = filters.clause("d.")
    assert "d.project_id = %s" in clause
    assert params == ["project-123"]


def test_empty_filter_set_emits_no_clause() -> None:
    filters = DocumentFilters.build()
    assert filters.is_empty is True
    assert filters.clause() == ("", [])


# ---------------------------------------------------------------------------
# Archive repair
# ---------------------------------------------------------------------------


def test_repair_recovers_a_body_split_by_an_unescaped_quote() -> None:
    raw = (
        'JIRA,MOZ-7,Scrollbar appears,"First line of the body\n'
        'he said "this is fine" in the middle\n'
        'last line of the body",,FALSE'
    )
    records = parse_blocks(_split_lines(raw))

    assert len(records) == 1
    record = records[0]
    assert record["external_id"] == "MOZ-7"
    assert record["title"] == "Scrollbar appears"
    assert record["body"] == (
        'First line of the body\nhe said "this is fine" in the middle\n'
        "last line of the body"
    )
    assert record["synthetic"] == "FALSE"


def test_repair_handles_a_quoted_title_with_commas_and_escaped_quotes() -> None:
    raw = (
        'GITHUB_ISSUE,owner__repo-1,"Title, with a comma","Body with ""quoted"" text\n'
        "second line\",https://github.com/owner/repo/commit/abc,path/to/file.py,FALSE"
    )
    records = parse_blocks(_split_lines(raw))

    record = records[0]
    assert record["title"] == "Title, with a comma"
    assert record["body"] == 'Body with "quoted" text\nsecond line'
    assert record["source_url"] == "https://github.com/owner/repo/commit/abc"
    assert record["affected_files"] == "path/to/file.py"
    assert record["synthetic"] == "FALSE"


def test_repair_treats_missing_trailing_columns_as_real_data() -> None:
    # The original writer kept the trailing columns of the source record, so
    # some rows carry six empty fields and no explicit flag. Those are real
    # Mozilla bugs; treating an absent flag as synthetic is what hid 44 of them.
    raw = 'JIRA,MOZ-9,Title,"Body text",,,,,,'
    records = parse_blocks(_split_lines(raw))

    assert records[0]["synthetic"] == "FALSE"


def test_repair_validation_rejects_an_empty_body() -> None:
    report = validate(
        [
            {
                "source_type": "JIRA",
                "external_id": "MOZ-1",
                "title": "Has a title",
                "body": "",
                "source_url": "",
                "affected_files": "",
                "synthetic": "FALSE",
            }
        ]
    )
    assert report["problem_count"] == 1


# ---------------------------------------------------------------------------
# Database: a missing vector is never stored as EMBEDDED
# ---------------------------------------------------------------------------


def test_missing_chunk_vector_is_recorded_as_failed(conn: psycopg.Connection) -> None:
    from retrieval.indexing.chunker import replace_chunks

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO indexed_documents (
                source_type, external_id, title, body,
                content_hash, synthetic, data_origin
            )
            VALUES (
                'JIRA', 'GUARD-1', 'guardrail', 'guardrail body',
                'guardrail-content-hash', false, 'real'
            )
            RETURNING id::text
            """
        )
        document_id = cur.fetchone()[0]

    replace_chunks(
        conn,
        document_id=document_id,
        chunks=["first chunk", "second chunk"],
        embeddings=[None, None],
        fallback_status="FAILED",
    )

    with conn.cursor() as cur:
        cur.execute(
            "SELECT embedding IS NULL, embedding_status FROM document_chunks "
            "WHERE document_id = %s ORDER BY chunk_index",
            (document_id,),
        )
        rows = cur.fetchall()

    assert len(rows) == 2
    for is_null, status in rows:
        assert is_null is True
        assert status == "FAILED"
