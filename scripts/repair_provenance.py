"""Repair mis-flagged provenance in ``indexed_documents``.

Problem this fixes
------------------
``retrieval.indexing.loader._as_bool(row.get("synthetic"), default=True)``
turned an *empty* ``synthetic`` cell into ``True``. The archive export
(``data/processed/issues.csv``) leaves that cell empty for a set of rows
whose source description contained unquoted newlines, so the CSV parser
shifted every field: those rows carry a description fragment as their title
and the same fragment as their body.

The result: real Mozilla Bugzilla history was labelled as *generated training
data*, which hides it from real-history reasoning and lets it silently
contaminate synthetic-only analyses.

What it does
------------
1. Finds documents whose ``synthetic`` flag contradicts their source type
   (a system-of-record source flagged as synthetic).
2. Reports them, including whether they look field-misaligned.
3. With ``--apply``, sets ``synthetic = false`` and ``data_origin = 'real'``.

Nothing is ever deleted. The field-misaligned rows can optionally be
*soft*-deleted (``--soft-delete-degraded``), which sets
``indexing_status = 'DELETED'`` — the same reversible mechanism the
full-sync path uses, so provenance survives.

Usage::

    python scripts/repair_provenance.py                  # report only
    python scripts/repair_provenance.py --apply          # fix the flags
    python scripts/repair_provenance.py --apply --soft-delete-degraded
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from retrieval.db import connect  # noqa: E402

# Source types that are systems of record. A document from one of these is
# real history by definition; flagging it as synthetic is always a defect.
SYSTEM_OF_RECORD = ("JIRA", "GITHUB_ISSUE", "GITHUB_PR", "BUGZILLA")

_WS_RE = re.compile(r"\s+")


def _norm(text: str) -> str:
    return _WS_RE.sub(" ", (text or "").strip().lower())


def looks_field_misaligned(title: str, body: str) -> bool:
    """Heuristic: the title is really a fragment of the body.

    The archive rows that lost their field alignment have a title that is the
    opening of the body. A genuine title/body pair does not look like that.
    """

    norm_title = _norm(title)
    norm_body = _norm(body)
    if not norm_title or not norm_body:
        return False
    if norm_body.startswith(norm_title):
        return True
    # Or the title is so long that it is effectively the whole body.
    return len(norm_title) >= 0.6 * len(norm_body) and len(norm_title) >= 40


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="write the corrections (default: report only, nothing is written)",
    )
    parser.add_argument(
        "--soft-delete-degraded",
        action="store_true",
        help="also mark field-misaligned rows indexing_status='DELETED' "
        "(reversible; provenance is kept)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=200,
        help="maximum number of rows to list in the report (default: 200)",
    )
    args = parser.parse_args()

    with connect() as conn:
        rows = conn.execute(
            """
            SELECT id::text, source_type, external_id, title, body,
                   synthetic, data_origin, indexing_status
            FROM indexed_documents
            WHERE source_type = ANY(%s::text[])
              AND synthetic = true
              AND indexing_status <> 'DELETED'
            ORDER BY source_type, external_id
            """,
            (list(SYSTEM_OF_RECORD),),
        ).fetchall()

        total_misaligned = 0
        report: list[tuple[str, str, str, bool]] = []
        for row in rows:
            _id, source_type, external_id, title, body, _synthetic, _origin, _status = row
            misaligned = looks_field_misaligned(title or "", body or "")
            if misaligned:
                total_misaligned += 1
            report.append((source_type, external_id, title or "", misaligned))

        print(f"mis-flagged documents (real source, synthetic=true): {len(rows)}")
        print(f"  of which field-misaligned (title is a body fragment): {total_misaligned}")
        print()

        for source_type, external_id, title, misaligned in report[: args.limit]:
            flag = "MISALIGNED" if misaligned else "flag-only"
            print(f"  [{flag}] {source_type} {external_id}: {title[:90]}")
        if len(report) > args.limit:
            print(f"  ... {len(report) - args.limit} more (raise --limit to see them)")

        if not args.apply:
            print()
            print("Dry run. Re-run with --apply to write the corrections.")
            return 0

        if not rows:
            print("Nothing to repair.")
            return 0

        updated = conn.execute(
            """
            UPDATE indexed_documents
               SET synthetic = false,
                   data_origin = 'real',
                   last_indexed_at = now()
             WHERE source_type = ANY(%s::text[])
               AND synthetic = true
               AND indexing_status <> 'DELETED'
            """,
            (list(SYSTEM_OF_RECORD),),
        ).rowcount

        soft_deleted = 0
        if args.soft_delete_degraded:
            degraded_ids = [
                row[0]
                for row in conn.execute(
                    """
                    SELECT id::text, title, body
                    FROM indexed_documents
                    WHERE source_type = ANY(%s::text[])
                      AND synthetic = false
                      AND indexing_status <> 'DELETED'
                    """,
                    (list(SYSTEM_OF_RECORD),),
                ).fetchall()
                if looks_field_misaligned(row[1] or "", row[2] or "")
            ]
            if degraded_ids:
                soft_deleted = conn.execute(
                    """
                    UPDATE indexed_documents
                       SET indexing_status = 'DELETED'
                     WHERE id = ANY(%s::uuid[])
                    """,
                    (degraded_ids,),
                ).rowcount

        conn.commit()
        print()
        print(f"updated  : {updated} row(s) -> synthetic=false, data_origin='real'")
        if args.soft_delete_degraded:
            print(f"soft-deleted: {soft_deleted} field-misaligned row(s) (indexing_status='DELETED')")
        else:
            print(
                "soft-delete: skipped (pass --soft-delete-degraded to hide the "
                "field-misaligned rows from retrieval)"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
