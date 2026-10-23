"""Load a seed corpus (JSON or CSV) into PostgreSQL.

Usage::

    python scripts/load_seeds.py                             # default JSON sample
    python scripts/load_seeds.py --seed database/seeds/seed_minimal.csv
    python scripts/load_seeds.py --seed data/processed/issues.csv --no-embed --limit 2000
    python scripts/load_seeds.py --reembed                    # refresh vectors after a model change

Idempotent: unchanged documents that are already embedded with the current
model and already chunked are skipped, so rerunning is cheap and safe. The
run report (documents / chunks / embeddings / failures) is printed at the end
and a non-zero exit code is returned when anything failed.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from retrieval.db import connect
from retrieval.indexing.loader import load_seed_file

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SEED = REPO_ROOT / "database" / "seeds" / "seed_documents.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Load BugLens seed documents.")
    parser.add_argument("--seed", type=Path, default=DEFAULT_SEED)
    parser.add_argument(
        "--no-embed",
        action="store_true",
        help="skip embedding generation (keyword/fuzzy search still work)",
    )
    parser.add_argument(
        "--chunks",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="store section chunks (default: RETRIEVAL_STORE_CHUNKS)",
    )
    parser.add_argument(
        "--reembed",
        action="store_true",
        help="recompute embeddings even for unchanged documents (use after a model change)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="only load the first N rows (useful for large corpora)",
    )
    parser.add_argument(
        "--bulk",
        action="store_true",
        help="use the bulk write path (few statements per batch) — much faster "
        "for corpora of thousands of documents",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=2000,
        help="documents per bulk batch (only used with --bulk)",
    )
    parser.add_argument("--json", action="store_true", help="emit the report as JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    with connect() as conn:
        if args.bulk and args.seed.suffix.lower() == ".csv":
            from retrieval.indexing.loader import load_seed_documents_csv_bulk

            def _progress(number: int, total: int) -> None:
                print(f"  batch {number}/{total}", flush=True)

            stats = load_seed_documents_csv_bulk(
                conn,
                args.seed,
                embed=not args.no_embed,
                limit=args.limit,
                store_chunks=args.chunks,
                force_reembed=args.reembed,
                batch_size=args.batch_size,
                progress=_progress,
            )
        else:
            stats = load_seed_file(
                conn,
                args.seed,
                embed=not args.no_embed,
                limit=args.limit,
                store_chunks=args.chunks,
                force_reembed=args.reembed,
            )

    if args.json:
        import json

        print(json.dumps(stats.as_dict(), indent=2))
    else:
        print(stats.render())

    return 0 if stats.ok else 1


if __name__ == "__main__":
    sys.exit(main())
