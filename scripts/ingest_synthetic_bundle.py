"""Ingest the synthetic retrieval bundle into PostgreSQL.

What it ingests
---------------
Six of the bundle's CSVs become retrievable documents (4,278 in total):

============  ======  ==================================================
File          Count   Document type
============  ======  ==================================================
bugs.csv        500   ``BUG``
bug_comments   1500   ``COMMENT``
bug_logs       1003   ``LOG``
bug_resolutions 275   ``RESOLUTION_REPORT``
confluence      500   ``CONFLUENCE``
rca_documents   500   ``RCA``
============  ======  ==================================================

``bug_investigations.csv`` (500) is stored in the canonical
``synthetic_bug_investigations`` table only — it is a record of an
investigation, not a document a developer would search for.

``searchable_documents.csv`` is **never** ingested: it is the union of the six
files above and is used only to verify that this script produced exactly the
expected set of documents (``--verify-union``).

Provenance
----------
Everything written here has ``source_type='SYNTHETIC'``, ``synthetic=true`` and
``data_origin='synthetic'``. It can never be confused with real history.

Usage::

    python scripts/ingest_synthetic_bundle.py --dry-run
    python scripts/ingest_synthetic_bundle.py --limit 50
    python scripts/ingest_synthetic_bundle.py --verify-union --json
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import psycopg  # noqa: E402

from retrieval.config import get_settings  # noqa: E402
from retrieval.db import connection  # noqa: E402
from retrieval.indexing.bulk_ingest import BulkIngestResult, bulk_ingest  # noqa: E402
from retrieval.indexing.chunker import chunk_sections_with_headings  # noqa: E402
from retrieval.indexing.loader import content_hash  # noqa: E402
from retrieval.models import Document  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BUNDLE = REPO_ROOT / "buglens_synthetic_retrieval_csv" / "buglens_synthetic_csv"
DEFAULT_GENERATED = REPO_ROOT / "data" / "synthetic_generated"

SOURCE_TYPE = "SYNTHETIC"
DATA_ORIGIN = "synthetic"

# Files that must never be ingested as documents: the union file is the
# *expected output* of this script, so ingesting it would double the corpus.
FORBIDDEN_INPUTS = ("searchable_documents.csv",)

NOT_RECORDED = "Not recorded in the source data."


def _text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _field(record: dict[str, str] | None, key: str, fallback: str = NOT_RECORDED) -> str:
    if not record:
        return fallback
    value = _text(record.get(key))
    return value or fallback


def _raw(record: dict[str, str], key: str) -> str:
    return _text(record.get(key))


def _split_list(value: str, separator: str = ",") -> list[str]:
    return [part.strip() for part in (value or "").split(separator) if part.strip()]


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"missing bundle file: {path}")
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


@dataclass
class Bundle:
    """The bundle's records, indexed for lookup."""

    bugs: list[dict[str, str]] = field(default_factory=list)
    comments: list[dict[str, str]] = field(default_factory=list)
    logs: list[dict[str, str]] = field(default_factory=list)
    resolutions: list[dict[str, str]] = field(default_factory=list)
    investigations: list[dict[str, str]] = field(default_factory=list)
    confluence: list[dict[str, str]] = field(default_factory=list)
    rca: list[dict[str, str]] = field(default_factory=list)
    union: list[dict[str, str]] = field(default_factory=list)

    by_bug: dict[str, dict[str, str]] = field(default_factory=dict)
    comments_by_bug: dict[str, list[dict[str, str]]] = field(default_factory=dict)
    logs_by_bug: dict[str, list[dict[str, str]]] = field(default_factory=dict)
    resolutions_by_bug: dict[str, dict[str, str]] = field(default_factory=dict)
    investigations_by_bug: dict[str, dict[str, str]] = field(default_factory=dict)

    @classmethod
    def load(cls, bundle_dir: Path) -> Bundle:
        bundle = cls()
        bundle.bugs = _read_csv(bundle_dir / "bugs.csv")
        bundle.comments = _read_csv(bundle_dir / "bug_comments.csv")
        bundle.logs = _read_csv(bundle_dir / "bug_logs.csv")
        bundle.resolutions = _read_csv(bundle_dir / "bug_resolutions.csv")
        bundle.investigations = _read_csv(bundle_dir / "bug_investigations.csv")
        bundle.confluence = _read_csv(bundle_dir / "confluence_documents.csv")
        bundle.rca = _read_csv(bundle_dir / "rca_documents.csv")
        union_path = bundle_dir / "searchable_documents.csv"
        bundle.union = _read_csv(union_path) if union_path.exists() else []

        bundle.by_bug = {row["bug_id"]: row for row in bundle.bugs}
        for row in bundle.comments:
            bundle.comments_by_bug.setdefault(row["bug_id"], []).append(row)
        for row in bundle.logs:
            bundle.logs_by_bug.setdefault(row["bug_id"], []).append(row)
        for row in bundle.resolutions:
            bundle.resolutions_by_bug[row["bug_id"]] = row
        for row in bundle.investigations:
            bundle.investigations_by_bug[row["bug_id"]] = row
        return bundle


# ---------------------------------------------------------------------------
# Document bodies
# ---------------------------------------------------------------------------


def _bug_body(
    bug: dict[str, str],
    comments: list[dict[str, str]],
    logs: list[dict[str, str]],
    resolution: dict[str, str] | None,
    investigation: dict[str, str] | None,
    *,
    enrich: bool,
) -> str:
    """The indexed body of a synthetic bug.

    Without enrichment this is the recorded description only. With enrichment it
    also carries the discussion, the log evidence and the resolution, so a
    search for a log line or a resolution phrase reaches the bug itself.
    """

    body = _raw(bug, "description")
    if not enrich:
        return body

    parts: list[str] = [body]

    if comments:
        lines = [
            f"- {_field(comment, 'created_at')} — {_field(comment, 'author')}: "
            f"{_field(comment, 'comment')}"
            for comment in comments
        ]
        parts.append("## Discussion\n\n" + "\n".join(lines))

    if logs:
        lines = [
            f"- {_field(log, 'timestamp')} — **{_field(log, 'severity')}** "
            f"[{_field(log, 'service')}] {_field(log, 'message')}"
            for log in logs
        ]
        parts.append("## Log Evidence\n\n" + "\n".join(lines))

    if resolution:
        parts.append(
            "## Resolution\n\n"
            f"- Root cause: {_field(resolution, 'root_cause')}\n"
            f"- Change: {_field(resolution, 'resolution_description')}\n"
            f"- Verification: {_field(resolution, 'verification_tests')} "
            f"({_field(resolution, 'verification_result')})\n"
            f"- Status: {_field(resolution, 'resolution_status')}"
        )

    if investigation:
        parts.append(
            "## Investigation\n\n"
            f"- Status: {_field(investigation, 'status')}\n"
            f"- Candidate root cause: {_field(investigation, 'candidate_root_cause')}\n"
            f"- Proposed fix: {_field(investigation, 'proposed_fix')}"
        )

    return "\n\n".join(part for part in parts if part)


def _comment_body(comment: dict[str, str], bug: dict[str, str] | None) -> str:
    header = f"Comment on {_field(bug, 'issue_key') if bug else NOT_RECORDED}"
    author = _field(comment, "author")
    created = _field(comment, "created_at")
    body = _raw(comment, "comment")
    return (
        f"{header}, written by {author} on {created}.\n\n"
        f"{body}\n\n"
        f"This comment belongs to bug {_field(comment, 'bug_id')}."
    )


def _log_body(log: dict[str, str], bug: dict[str, str] | None) -> str:
    lines = [
        f"- Timestamp: {_field(log, 'timestamp')}",
        f"- Severity: {_field(log, 'severity')}",
        f"- Service: {_field(log, 'service')}",
        f"- Request id: {_field(log, 'request_id')}",
        f"- Environment: {_field(log, 'environment')}",
        "",
        _field(log, "message"),
    ]
    stack = _raw(log, "stack_trace")
    if stack:
        lines.extend(["", "```text", stack, "```"])
    lines.append("")
    lines.append(
        f"This log entry was recorded against bug {_field(log, 'bug_id')}"
        + (f" ({_field(bug, 'issue_key')})." if bug else ".")
    )
    return "\n".join(lines)


def _resolution_body(resolution: dict[str, str], bug: dict[str, str] | None) -> str:
    lines = [
        f"# Resolution Report: {_field(bug, 'issue_key') if bug else NOT_RECORDED}",
        "",
        f"## Root Cause",
        "",
        _field(resolution, "root_cause"),
        "",
        "## Resolution",
        "",
        _field(resolution, "resolution_description"),
        "",
        "## Affected Component",
        "",
        _field(resolution, "affected_component"),
        "",
        "## Verification",
        "",
        f"- Tests: {_field(resolution, 'verification_tests')}",
        f"- Result: {_field(resolution, 'verification_result')}",
        f"- Status: {_field(resolution, 'resolution_status')}",
        f"- Developer approved: {_field(resolution, 'developer_approved')}",
        "",
        "## Data Origin",
        "",
        "Synthetic training record. This resolution describes a generated "
        "scenario, not a real incident.",
    ]
    return "\n".join(lines)


def _page_body(document: dict[str, str], *, enrich: bool) -> str:
    """The body of a Confluence page or an RCA document."""

    body = _raw(document, "content")
    if not enrich:
        return body
    related = _field(document, "related_bug_id")
    if not related:
        return body
    return (
        f"{body}\n\n"
        f"---\n\n"
        f"This page is the knowledge document for bug `{related}`. "
        f"Data origin: synthetic."
    )


# ---------------------------------------------------------------------------
# Document construction
# ---------------------------------------------------------------------------


def _document(
    *,
    external_id: str,
    title: str,
    body: str,
    document_type: str,
    related_bug_id: str | None,
    source_uri: str,
    source_url: str | None,
    component: str | None,
    metadata: dict[str, object],
    verification_status: str | None = None,
) -> Document:
    return Document(
        source_type=SOURCE_TYPE,
        external_id=external_id,
        title=title,
        body=body,
        source_url=source_url,
        affected_files=[],
        synthetic=True,
        content_hash=content_hash(f"{title}\n{body}"),
        source_system="synthetic",
        space_key=None,
        project_key=None,
        component=component,
        metadata=metadata,
        source_modified_at=None,
        document_type=document_type,
        data_origin=DATA_ORIGIN,
        verification_status=verification_status,
        related_bug_id=related_bug_id,
        source_uri=source_uri,
        ingest_batch=None,
    )


def build_documents(bundle: Bundle, *, enrich: bool) -> list[Document]:
    """Build every retrievable document from the bundle."""

    documents: list[Document] = []

    for bug in bundle.bugs:
        bug_id = bug["bug_id"]
        comments = bundle.comments_by_bug.get(bug_id, [])
        logs = bundle.logs_by_bug.get(bug_id, [])
        resolution = bundle.resolutions_by_bug.get(bug_id)
        investigation = bundle.investigations_by_bug.get(bug_id)

        body = _bug_body(bug, comments, logs, resolution, investigation, enrich=enrich)
        documents.append(
            _document(
                external_id=bug_id,
                title=_field(bug, "title"),
                body=body,
                document_type="BUG",
                related_bug_id=bug_id,
                source_uri=_field(bug, "source", f"synthetic://buglens/bugs/{bug_id}"),
                source_url=_field(bug, "source_url", f"synthetic://buglens/bugs/{bug_id}"),
                component=_field(bug, "component"),
                metadata={
                    "issue_key": _field(bug, "issue_key"),
                    "project": _field(bug, "project"),
                    "issue_type": _field(bug, "issue_type"),
                    "priority": _field(bug, "priority"),
                    "assignee": _field(bug, "assignee"),
                    "reporter": _field(bug, "reporter"),
                    "labels": _split_list(_raw(bug, "labels")),
                    "environment": _field(bug, "environment"),
                    "error_message": _field(bug, "error_message"),
                    "category": _field(bug, "category"),
                    "status": _field(bug, "status"),
                    "comment_count": len(comments),
                    "log_count": len(logs),
                    "has_resolution": resolution is not None,
                    "has_investigation": investigation is not None,
                },
                verification_status=_field(bug, "status"),
            )
        )

    for comment in bundle.comments:
        bug = bundle.by_bug.get(comment.get("bug_id", ""))
        documents.append(
            _document(
                external_id=comment["comment_id"],
                title=f"Comment on {_field(bug, 'issue_key') if bug else comment['bug_id']}"
                f" — {_field(comment, 'author')}",
                body=_comment_body(comment, bug),
                document_type="COMMENT",
                related_bug_id=comment.get("bug_id"),
                source_uri=_field(
                    comment, "source", f"synthetic://buglens/comments/{comment['comment_id']}"
                ),
                source_url=None,
                component=_field(bug, "component") if bug else None,
                metadata={
                    "author": _field(comment, "author"),
                    "created_at": _field(comment, "created_at"),
                    "issue_key": _field(bug, "issue_key") if bug else None,
                },
            )
        )

    for log in bundle.logs:
        bug = bundle.by_bug.get(log.get("bug_id", ""))
        documents.append(
            _document(
                external_id=log["log_id"],
                title=f"{_field(log, 'severity')} log from "
                f"{_field(log, 'service')} ({log.get('bug_id', '')})",
                body=_log_body(log, bug),
                document_type="LOG",
                related_bug_id=log.get("bug_id"),
                source_uri=_field(
                    log, "source", f"synthetic://buglens/logs/{log['log_id']}"
                ),
                source_url=None,
                component=_field(log, "service"),
                metadata={
                    "severity": _field(log, "severity"),
                    "service": _field(log, "service"),
                    "request_id": _field(log, "request_id"),
                    "timestamp": _field(log, "timestamp"),
                    "environment": _field(log, "environment"),
                },
            )
        )

    for resolution in bundle.resolutions:
        bug = bundle.by_bug.get(resolution.get("bug_id", ""))
        documents.append(
            _document(
                external_id=resolution["resolution_id"],
                title=f"Verified Resolution: "
                f"{_field(bug, 'component') if bug else 'Unknown'} / "
                f"{_field(bug, 'issue_key') if bug else resolution.get('bug_id', '')}",
                body=_resolution_body(resolution, bug),
                document_type="RESOLUTION_REPORT",
                related_bug_id=resolution.get("bug_id"),
                source_uri=_field(
                    resolution,
                    "source",
                    f"synthetic://buglens/resolutions/{resolution['resolution_id']}",
                ),
                source_url=None,
                component=_field(resolution, "affected_component"),
                metadata={
                    "root_cause": _field(resolution, "root_cause"),
                    "resolution": _field(resolution, "resolution_description"),
                    "verification_tests": _field(resolution, "verification_tests"),
                    "verification_result": _field(resolution, "verification_result"),
                    "resolution_status": _field(resolution, "resolution_status"),
                    "developer_approved": _field(resolution, "developer_approved"),
                },
                verification_status=_field(resolution, "resolution_status"),
            )
        )

    for page in bundle.confluence:
        bug = bundle.by_bug.get(page.get("related_bug_id", ""))
        documents.append(
            _document(
                external_id=page["document_id"],
                title=_field(page, "title"),
                body=_page_body(page, enrich=enrich),
                document_type="CONFLUENCE",
                related_bug_id=page.get("related_bug_id"),
                source_uri=_field(page, "source"),
                source_url=_field(page, "source_url"),
                component=_field(bug, "component") if bug else None,
                metadata={
                    "author": _field(page, "author"),
                    "created_at": _field(page, "created_at"),
                    "issue_key": _field(bug, "issue_key") if bug else None,
                },
            )
        )

    for document in bundle.rca:
        bug = bundle.by_bug.get(document.get("related_bug_id", ""))
        documents.append(
            _document(
                external_id=document["document_id"],
                title=_field(document, "title"),
                body=_page_body(document, enrich=enrich),
                document_type="RCA",
                related_bug_id=document.get("related_bug_id"),
                source_uri=_field(document, "source"),
                source_url=_field(document, "source_url"),
                component=_field(bug, "component") if bug else None,
                metadata={
                    "author": _field(document, "author"),
                    "created_at": _field(document, "created_at"),
                    "issue_key": _field(bug, "issue_key") if bug else None,
                    "root_cause": _field(
                        bundle.resolutions_by_bug.get(document.get("related_bug_id", "")),
                        "root_cause",
                        NOT_RECORDED,
                    ),
                },
                verification_status=_field(document, "verification_status"),
            )
        )

    return documents


# ---------------------------------------------------------------------------
# Canonical tables
# ---------------------------------------------------------------------------


def canonical_rows(bundle: Bundle) -> dict[str, list[tuple]]:
    """Rows for the canonical synthetic tables, in foreign-key order."""

    bugs = [
        (
            row["bug_id"],
            row.get("issue_key") or None,
            row.get("project") or None,
            row.get("issue_type") or None,
            row.get("title") or "",
            row.get("description") or "",
            row.get("priority") or None,
            row.get("assignee") or None,
            row.get("reporter") or None,
            _split_list(row.get("labels") or ""),
            row.get("component") or None,
            row.get("environment") or None,
            row.get("error_message") or None,
            row.get("stack_trace") or None,
            row.get("status") or None,
            row.get("category") or None,
            row.get("source") or None,
            row.get("source_url") or None,
            row.get("data_origin") or DATA_ORIGIN,
            True,
            row.get("created_at") or None,
            row.get("updated_at") or None,
            row.get("resolution_timestamp") or None,
        )
        for row in bundle.bugs
    ]

    comments = [
        (
            row["comment_id"],
            row.get("bug_id") or "",
            row.get("author") or None,
            row.get("comment") or "",
            row.get("created_at") or None,
            row.get("source") or None,
            row.get("data_origin") or DATA_ORIGIN,
        )
        for row in bundle.comments
    ]

    logs = [
        (
            row["log_id"],
            row.get("bug_id") or "",
            row.get("timestamp") or None,
            row.get("severity") or None,
            row.get("service") or None,
            row.get("message") or "",
            row.get("stack_trace") or None,
            row.get("request_id") or None,
            row.get("environment") or None,
            row.get("source") or None,
            row.get("data_origin") or DATA_ORIGIN,
        )
        for row in bundle.logs
    ]

    resolutions = [
        (
            row["resolution_id"],
            row.get("bug_id") or "",
            row.get("root_cause") or None,
            row.get("resolution_description") or None,
            row.get("affected_component") or None,
            row.get("verification_tests") or None,
            row.get("verification_result") or None,
            _as_bool(row.get("developer_approved")),
            row.get("resolution_status") or None,
            row.get("created_at") or None,
            row.get("source") or None,
            row.get("data_origin") or DATA_ORIGIN,
        )
        for row in bundle.resolutions
    ]

    investigations = [
        (
            row["investigation_id"],
            row.get("bug_id") or "",
            row.get("summary") or None,
            row.get("candidate_root_cause") or None,
            row.get("proposed_fix") or None,
            _split_list(row.get("evidence_document_ids") or "", ";"),
            row.get("status") or None,
            row.get("created_at") or None,
            row.get("source") or None,
            row.get("data_origin") or DATA_ORIGIN,
        )
        for row in bundle.investigations
    ]

    return {
        "synthetic_bugs": bugs,
        "synthetic_bug_comments": comments,
        "synthetic_bug_logs": logs,
        "synthetic_bug_resolutions": resolutions,
        "synthetic_bug_investigations": investigations,
    }


def _as_bool(value: object) -> bool | None:
    if value is None:
        return None
    text = str(value).strip().lower()
    if not text:
        return None
    return text in {"1", "true", "yes", "y"}


_CANONICAL_INSERTS = {
    "synthetic_bugs": """
        INSERT INTO synthetic_bugs
            (bug_id, issue_key, project, issue_type, title, description, priority,
             assignee, reporter, labels, component, environment, error_message,
             stack_trace, status, category, source_uri, source_url, data_origin,
             synthetic, created_at, updated_at, resolution_timestamp)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (bug_id) DO UPDATE SET
            title = EXCLUDED.title,
            description = EXCLUDED.description,
            priority = EXCLUDED.priority,
            assignee = EXCLUDED.assignee,
            reporter = EXCLUDED.reporter,
            labels = EXCLUDED.labels,
            component = EXCLUDED.component,
            environment = EXCLUDED.environment,
            error_message = EXCLUDED.error_message,
            stack_trace = EXCLUDED.stack_trace,
            status = EXCLUDED.status,
            category = EXCLUDED.category,
            source_uri = EXCLUDED.source_uri,
            source_url = EXCLUDED.source_url,
            data_origin = EXCLUDED.data_origin,
            created_at = EXCLUDED.created_at,
            updated_at = EXCLUDED.updated_at,
            resolution_timestamp = EXCLUDED.resolution_timestamp
    """,
    "synthetic_bug_comments": """
        INSERT INTO synthetic_bug_comments
            (comment_id, bug_id, author, body, created_at, source_uri, data_origin)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (comment_id) DO UPDATE SET
            bug_id = EXCLUDED.bug_id,
            author = EXCLUDED.author,
            body = EXCLUDED.body,
            created_at = EXCLUDED.created_at,
            source_uri = EXCLUDED.source_uri,
            data_origin = EXCLUDED.data_origin
    """,
    "synthetic_bug_logs": """
        INSERT INTO synthetic_bug_logs
            (log_id, bug_id, occurred_at, severity, service, message, stack_trace,
             request_id, environment, source_uri, data_origin)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (log_id) DO UPDATE SET
            bug_id = EXCLUDED.bug_id,
            occurred_at = EXCLUDED.occurred_at,
            severity = EXCLUDED.severity,
            service = EXCLUDED.service,
            message = EXCLUDED.message,
            stack_trace = EXCLUDED.stack_trace,
            request_id = EXCLUDED.request_id,
            environment = EXCLUDED.environment,
            source_uri = EXCLUDED.source_uri,
            data_origin = EXCLUDED.data_origin
    """,
    "synthetic_bug_resolutions": """
        INSERT INTO synthetic_bug_resolutions
            (resolution_id, bug_id, root_cause, resolution_description,
             affected_component, verification_tests, verification_result,
             developer_approved, resolution_status, created_at, source_uri,
             data_origin)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (resolution_id) DO UPDATE SET
            bug_id = EXCLUDED.bug_id,
            root_cause = EXCLUDED.root_cause,
            resolution_description = EXCLUDED.resolution_description,
            affected_component = EXCLUDED.affected_component,
            verification_tests = EXCLUDED.verification_tests,
            verification_result = EXCLUDED.verification_result,
            developer_approved = EXCLUDED.developer_approved,
            resolution_status = EXCLUDED.resolution_status,
            created_at = EXCLUDED.created_at,
            source_uri = EXCLUDED.source_uri,
            data_origin = EXCLUDED.data_origin
    """,
    "synthetic_bug_investigations": """
        INSERT INTO synthetic_bug_investigations
            (investigation_id, bug_id, summary, candidate_root_cause, proposed_fix,
             evidence_document_ids, status, created_at, source_uri, data_origin)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (investigation_id) DO UPDATE SET
            bug_id = EXCLUDED.bug_id,
            summary = EXCLUDED.summary,
            candidate_root_cause = EXCLUDED.candidate_root_cause,
            proposed_fix = EXCLUDED.proposed_fix,
            evidence_document_ids = EXCLUDED.evidence_document_ids,
            status = EXCLUDED.status,
            created_at = EXCLUDED.created_at,
            source_uri = EXCLUDED.source_uri,
            data_origin = EXCLUDED.data_origin
    """,
}


def write_canonical(conn: psycopg.Connection, rows: dict[str, list[tuple]]) -> dict[str, int]:
    """Write the canonical tables in foreign-key order."""

    written: dict[str, int] = {}
    for table, values in rows.items():
        if not values:
            written[table] = 0
            continue
        with conn.cursor() as cursor:
            cursor.executemany(_CANONICAL_INSERTS[table], values)
        written[table] = len(values)
    return written


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _merge(target: BulkIngestResult, other: BulkIngestResult) -> None:
    """Fold one batch's result into the run total."""

    target.documents_written += other.documents_written
    target.documents_created += other.documents_created
    target.documents_updated += other.documents_updated
    target.documents_failed += other.documents_failed
    target.documents_skipped += other.documents_skipped
    target.chunks_written += other.chunks_written
    target.documents_embedded += other.documents_embedded
    target.chunks_embedded += other.chunks_embedded
    target.duration_ms += other.duration_ms
    target.errors.extend(other.errors)
    if other.embedding_error:
        target.embedding_error = other.embedding_error
    if other.embedding_status != "NOT_REQUESTED":
        target.embedding_status = other.embedding_status


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-dir", type=Path, default=DEFAULT_BUNDLE)
    parser.add_argument(
        "--generated-dir",
        type=Path,
        default=DEFAULT_GENERATED,
        help="directory holding the long-form generated pages (preferred over the "
        "bundle's short pages)",
    )
    parser.add_argument(
        "--no-enrich",
        dest="enrich",
        action="store_false",
        help="index the raw recorded text without the derived sections",
    )
    parser.set_defaults(enrich=True)
    parser.add_argument("--no-embed", dest="embed", action="store_false")
    parser.set_defaults(embed=True)
    parser.add_argument("--no-chunks", dest="chunks", action="store_false")
    parser.set_defaults(chunks=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--batch-size", type=int, default=500)
    parser.add_argument("--no-canonical", dest="canonical", action="store_false")
    parser.set_defaults(canonical=True)
    parser.add_argument(
        "--verify-union",
        action="store_true",
        help="check that the produced document ids match searchable_documents.csv",
    )
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args()

    if not args.bundle_dir.is_dir():
        print(f"bundle directory not found: {args.bundle_dir}")
        return 2

    started = time.perf_counter()
    bundle = Bundle.load(args.bundle_dir)

    # Prefer the long-form generated pages when they are available.
    generated_conf = args.generated_dir / "confluence_documents.csv"
    generated_rca = args.generated_dir / "rca_documents.csv"
    if generated_conf.exists() and generated_rca.exists():
        bundle.confluence = _read_csv(generated_conf)
        bundle.rca = _read_csv(generated_rca)
        source_note = "generated long-form pages"
    else:
        source_note = "bundle pages (long-form pages not generated yet)"

    documents = build_documents(bundle, enrich=args.enrich)
    if args.limit is not None:
        documents = documents[: args.limit]

    by_type: dict[str, int] = defaultdict(int)
    for document in documents:
        by_type[document.document_type or "?"] += 1

    payload: dict[str, object] = {
        "bundle_dir": str(args.bundle_dir),
        "page_source": source_note,
        "documents": len(documents),
        "documents_by_type": dict(sorted(by_type.items())),
        "enriched": args.enrich,
        "embedded": args.embed,
        "chunked": args.chunks,
        "dry_run": args.dry_run,
    }

    if args.verify_union and bundle.union:
        expected = {row["document_id"] for row in bundle.union}
        produced = {document.external_id for document in documents}
        missing = sorted(expected - produced)
        unexpected = sorted(produced - expected)
        payload["union_expected"] = len(expected)
        payload["union_missing"] = missing[:20]
        payload["union_unexpected"] = unexpected[:20]
        payload["union_ok"] = not missing and not unexpected
        if missing or unexpected:
            print(
                f"union check FAILED: {len(missing)} missing, {len(unexpected)} unexpected"
            )
            for external_id in missing[:10]:
                print(f"  missing: {external_id}")
            for external_id in unexpected[:10]:
                print(f"  unexpected: {external_id}")
            return 1
        print(f"union check OK: {len(expected)} documents match searchable_documents.csv")

    if args.dry_run:
        payload["duration_ms"] = int((time.perf_counter() - started) * 1000)
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"documents: {len(documents)}")
            for document_type, count in sorted(by_type.items()):
                print(f"  {document_type:<20} {count}")
            print(f"page source: {source_note}")
            print("dry run: nothing was written")
        return 0

    settings = get_settings()
    chunk_size = settings.retrieval_chunk_size
    chunk_entries: dict[tuple[str, str], list[tuple[str, str | None]]] = {}
    if args.chunks:
        for document in documents:
            chunk_entries[(document.source_type, document.external_id)] = (
                chunk_sections_with_headings(
                    document.body,
                    max_chars=chunk_size,
                    overlap=settings.retrieval_chunk_overlap,
                )
            )

    total_chunks = sum(len(value) for value in chunk_entries.values())

    with connection() as conn:
        canonical_written: dict[str, int] = {}
        if args.canonical:
            canonical_written = write_canonical(conn, canonical_rows(bundle))
            conn.commit()

        result = BulkIngestResult()
        batches = [
            documents[start : start + args.batch_size]
            for start in range(0, len(documents), args.batch_size)
        ]
        for number, batch in enumerate(batches, start=1):
            batch_result = bulk_ingest(
                conn,
                batch,
                chunk_entries=chunk_entries if args.chunks else None,
                embed=args.embed,
                model_name=settings.embedding_model,
                dim=settings.embedding_dim,
                commit=True,
            )
            _merge(result, batch_result)
            if not args.json and len(batches) > 1:
                print(
                    f"  batch {number}/{len(batches)}: {batch_result.documents_written} documents, "
                    f"{batch_result.chunks_written} chunks, {batch_result.duration_ms / 1000:.1f}s",
                    flush=True,
                )

    payload["canonical_rows"] = canonical_written
    payload["chunks_planned"] = total_chunks
    payload["ingest"] = result.as_dict()
    payload["duration_ms"] = int((time.perf_counter() - started) * 1000)

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"documents written : {result.documents_written} "
              f"({result.documents_created} new, {result.documents_updated} updated)")
        print(f"chunks written    : {result.chunks_written}")
        print(f"documents embedded: {result.documents_embedded}")
        print(f"chunks embedded   : {result.chunks_embedded}")
        print(f"embedding status  : {result.embedding_status}")
        if result.embedding_error:
            print(f"embedding error   : {result.embedding_error}")
        print(f"failed            : {result.documents_failed}")
        for message in result.errors[:10]:
            print(f"  {message}")
        if canonical_written:
            print("canonical rows    :")
            for table, count in canonical_written.items():
                print(f"  {table:<32} {count}")
        print(f"duration          : {payload['duration_ms'] / 1000:.1f}s")

    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
