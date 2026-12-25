"""Ingest real Bugzilla history (Mozilla ``train.csv``) into PostgreSQL.

These are **real recorded bugs**, so the provenance is the exact opposite of the
synthetic bundle:

* ``source_type='BUGZILLA'``
* ``synthetic=false``
* ``data_origin='real'``
* ``source_system='bugzilla'``
* ``external_id='MOZBUG-<Issue_id>'`` — namespaced so a real bug can never
  collide with the synthetic ``MOZ-<row>`` archive identifiers.

The corpus is sampled deterministically (seed 42) so a re-run indexes the same
bugs and the evaluation stays comparable.

``test.csv`` is deliberately **not** readable by this script: it is the held-out
evaluation set.

Usage::

    python scripts/ingest_bugzilla_csv.py --dry-run
    python scripts/ingest_bugzilla_csv.py --limit 100
    python scripts/ingest_bugzilla_csv.py --limit 5000 --json
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from retrieval.config import get_settings  # noqa: E402
from retrieval.db import connection  # noqa: E402
from retrieval.indexing.bulk_ingest import BulkIngestResult, bulk_ingest  # noqa: E402
from retrieval.indexing.chunker import chunk_sections_with_headings  # noqa: E402
from retrieval.indexing.loader import content_hash  # noqa: E402
from retrieval.models import Document  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = REPO_ROOT / "train.csv"
HELD_OUT = {"test.csv"}

SOURCE_TYPE = "BUGZILLA"
DATA_ORIGIN = "real"
DEFAULT_SEED = 42
DEFAULT_LIMIT = 5000


def _text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def read_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"missing csv: {path}")
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def select_rows(
    rows: list[dict[str, str]], *, limit: int | None, seed: int
) -> list[dict[str, str]]:
    """Pick the rows to index.

    Sampling is seeded and sorted by ``Issue_id`` first, so the selection does
    not depend on the order of the source file.
    """

    ordered = sorted(rows, key=lambda row: _text(row.get("Issue_id")))
    if limit is None or limit >= len(ordered):
        return ordered
    random.Random(seed).shuffle(ordered)
    return sorted(ordered[:limit], key=lambda row: _text(row.get("Issue_id")))


def build_document(row: dict[str, str]) -> Document:
    """Turn one Bugzilla row into an indexable document."""

    issue_id = _text(row.get("Issue_id"))
    title = _text(row.get("Title")) or f"Bugzilla issue {issue_id}"
    description = _text(row.get("Description"))
    component = _text(row.get("Component")) or None
    status = _text(row.get("Status")) or None
    resolution = _text(row.get("Resolution")) or None
    priority = _text(row.get("Priority")) or None
    external_id = f"MOZBUG-{issue_id}"

    metadata: dict[str, object] = {
        "issue_id": issue_id,
        "status": status,
        "resolution": resolution,
        "priority": priority,
        "product": _text(row.get("Product")) or None,
        "platform": _text(row.get("Platform")) or None,
        "os": _text(row.get("OS")) or None,
        "qa_contact": _text(row.get("Qa_contact")) or None,
        "assigned_to": _text(row.get("Assigned_to")) or None,
        "reporter": _text(row.get("Reporter")) or None,
        "creation_time": _text(row.get("Creation_time")) or None,
        "last_change_time": _text(row.get("Last_change_time")) or None,
        "num_comments": int(_text(row.get("Num_comments")) or 0),
        "source_dataset": "mozilla_bugzilla_train",
    }

    if description:
        body = description
    else:
        # A bug without a description still has to be findable by its title.
        body = title
        metadata["description_missing"] = True

    return Document(
        source_type=SOURCE_TYPE,
        external_id=external_id,
        title=title,
        body=body,
        source_url=None,
        affected_files=[],
        synthetic=False,
        content_hash=content_hash(f"{title}\n{body}"),
        source_system="bugzilla",
        space_key=None,
        project_key=None,
        component=component,
        metadata=metadata,
        source_modified_at=None,
        document_type="BUG",
        data_origin=DATA_ORIGIN,
        verification_status=status,
        related_bug_id=external_id,
        source_uri=f"bugzilla://bug/{issue_id}",
        ingest_batch=None,
    )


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
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="source CSV")
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--no-embed", dest="embed", action="store_false")
    parser.set_defaults(embed=True)
    parser.add_argument("--no-chunks", dest="chunks", action="store_false")
    parser.set_defaults(chunks=True)
    parser.add_argument("--batch-size", type=int, default=500)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if args.csv.name in HELD_OUT:
        print(
            f"refusing to ingest the held-out evaluation set: {args.csv.name}. "
            "It must stay unseen."
        )
        return 2
    if not args.csv.exists():
        print(f"csv not found: {args.csv}")
        return 2

    started = time.perf_counter()
    rows = read_rows(args.csv)
    selected = select_rows(rows, limit=args.limit, seed=args.seed)
    documents = [build_document(row) for row in selected]

    missing_description = sum(
        1 for document in documents if document.metadata.get("description_missing")
    )
    components = Counter(document.component for document in documents)
    payload: dict[str, object] = {
        "csv": str(args.csv),
        "rows_in_file": len(rows),
        "rows_selected": len(documents),
        "seed": args.seed,
        "limit": args.limit,
        "missing_description": missing_description,
        "top_components": components.most_common(10),
        "source_type": SOURCE_TYPE,
        "data_origin": DATA_ORIGIN,
        "embedded": args.embed,
        "chunked": args.chunks,
        "dry_run": args.dry_run,
    }

    if args.dry_run:
        payload["duration_ms"] = int((time.perf_counter() - started) * 1000)
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"rows in file   : {len(rows)}")
            print(f"rows selected  : {len(documents)} (seed={args.seed}, limit={args.limit})")
            print(f"no description : {missing_description}")
            print("top components :")
            for component, count in components.most_common(10):
                print(f"  {str(component):<32} {count}")
            print("dry run: nothing was written")
        return 0

    settings = get_settings()
    chunk_entries: dict[tuple[str, str], list[tuple[str, str | None]]] = {}
    if args.chunks:
        for document in documents:
            chunk_entries[(document.source_type, document.external_id)] = (
                chunk_sections_with_headings(
                    document.body,
                    max_chars=settings.retrieval_chunk_size,
                    overlap=settings.retrieval_chunk_overlap,
                )
            )

    with connection() as conn:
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

    payload["ingest"] = result.as_dict()
    payload["duration_ms"] = int((time.perf_counter() - started) * 1000)

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"documents written : {result.documents_written} "
              f"({result.documents_created} new, {result.documents_updated} updated)")
        print(f"chunks written    : {result.chunks_written}")
        print(f"documents embedded: {result.documents_embedded}")
        print(f"embedding status  : {result.embedding_status}")
        if result.embedding_error:
            print(f"embedding error   : {result.embedding_error}")
        print(f"failed            : {result.documents_failed}")
        for message in result.errors[:10]:
            print(f"  {message}")
        print(f"duration          : {payload['duration_ms'] / 1000:.1f}s")

    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
