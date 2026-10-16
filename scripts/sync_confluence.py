"""Synchronise Confluence pages into the retrieval index.

Usage::

    python scripts/sync_confluence.py --spaces ENG,RCA
    python scripts/sync_confluence.py --since 2026-01-01T00:00:00
    python scripts/sync_confluence.py --full --prune
    python scripts/sync_confluence.py --cql 'label = "rca" and space in ("ENG")'
    python scripts/sync_confluence.py --spaces ENG --json

    # Offline: index pages from a JSON export (no credentials needed)
    python scripts/sync_confluence.py --exported database/seeds/confluence_export_sample.json

Requires ``CONFLUENCE_BASE_URL``, ``CONFLUENCE_EMAIL`` and
``CONFLUENCE_API_TOKEN`` for a live sync; ``--exported`` needs none of them.
Exits non-zero when the sync reported failures so CI and operators never mistake
a partial sync for a clean one.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime

from retrieval.db import connect
from retrieval.integrations.confluence.sync import (
    configured_spaces,
    sync_confluence,
    sync_confluence_exported,
)


def _parse_datetime(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"invalid timestamp '{value}' (expected ISO-8601, e.g. 2026-01-01T00:00:00)"
        ) from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Sync Confluence pages into BugLens.")
    parser.add_argument(
        "--exported",
        default=None,
        help="index pages from a JSON export instead of the live API (offline)",
    )
    parser.add_argument(
        "--spaces",
        default=None,
        help="comma-separated space keys (default: CONFLUENCE_SPACES)",
    )
    parser.add_argument("--cql", default=None, help="explicit CQL query (overrides spaces/since)")
    parser.add_argument(
        "--since",
        type=_parse_datetime,
        default=None,
        help="only sync pages modified after this ISO-8601 timestamp",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="treat the fetch as the complete upstream set (ignores --since)",
    )
    parser.add_argument(
        "--prune",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="mark pages missing upstream as DELETED (default: only with --full)",
    )
    parser.add_argument("--limit", type=int, default=None, help="stop after N pages")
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
        help="recompute embeddings even for unchanged pages",
    )
    parser.add_argument("--json", action="store_true", help="emit the report as JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    spaces = (
        [part.strip() for part in args.spaces.split(",") if part.strip()]
        if args.spaces
        else configured_spaces()
    )

    with connect() as conn:
        if args.exported:
            stats = sync_confluence_exported(
                conn,
                args.exported,
                store_chunks=args.chunks,
                force_reembed=args.reembed,
                embed=not args.no_embed,
            )
        else:
            stats = sync_confluence(
                conn,
                spaces=spaces or None,
                cql=args.cql,
                since=args.since,
                limit=args.limit,
                full=args.full,
                prune=args.prune,
                store_chunks=args.chunks,
                force_reembed=args.reembed,
                embed=not args.no_embed,
            )

    if args.json:
        print(json.dumps(stats.as_dict(), indent=2))
    else:
        print(stats.render())
    return 0 if stats.ok else 1


if __name__ == "__main__":
    sys.exit(main())
