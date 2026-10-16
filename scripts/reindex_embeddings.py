"""Generate embeddings (and chunks) for documents already in the index.

This is the command that repairs a database imported without vectors, or one
embedded with a superseded model. It walks ``indexed_documents`` and embeds only
what is missing or stale, so it is safe (and cheap) to re-run; batches commit as
they complete, so an interrupted run resumes on the next invocation.

Usage::

    python scripts/reindex_embeddings.py                 # embed everything pending
    python scripts/reindex_embeddings.py --limit 500     # incremental top-up
    python scripts/reindex_embeddings.py --no-chunks     # documents only
    python scripts/reindex_embeddings.py --force         # ignore existing vectors
    python scripts/reindex_embeddings.py --dry-run       # report what would be done
    python scripts/reindex_embeddings.py --json

Exits non-zero when embeddings could not run at all (e.g. the model is missing)
or when any document failed, so CI never mistakes a partial run for a clean one.
"""

from __future__ import annotations

import argparse
import json
import sys

from retrieval.db import connect, documents_needing_embedding
from retrieval.embeddings.pipeline import embedding_available, validate_vector_dimension
from retrieval.embeddings.reindex import EmbeddingUnavailableError, reembed_documents
from retrieval.config import get_settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="(Re-)embed indexed documents.")
    parser.add_argument(
        "--model",
        default=None,
        help="embedding model (default: EMBEDDING_MODEL)",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=None,
        help="documents per batch (default: EMBEDDING_BATCH_SIZE)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="stop after N documents (default: all pending)",
    )
    parser.add_argument(
        "--chunks",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="store and embed section chunks (default: RETRIEVAL_STORE_CHUNKS)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="re-embed even documents that already carry a current vector",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="report how many documents need embedding and exit without writing",
    )
    parser.add_argument("--json", action="store_true", help="emit the report as JSON")
    return parser


def _progress(done: int, total: int) -> None:
    pct = (done / total * 100) if total else 100.0
    print(f"  embedded {done}/{total} ({pct:.0f}%)", file=sys.stderr, flush=True)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = get_settings()
    model = args.model or settings.embedding_model
    dim = settings.embedding_dim

    with connect() as conn:
        if args.dry_run:
            pending = documents_needing_embedding(
                conn, model=model, dim=dim, limit=args.limit, force=args.force
            )
            print(f"model            : {model} (dim {dim})")
            print(f"embeddings ready : {embedding_available()}")
            print(f"documents to embed: {len(pending)}")
            return 0

        try:
            validate_vector_dimension(conn)
            stats = reembed_documents(
                conn,
                model=model,
                dim=dim,
                batch_size=args.batch_size,
                limit=args.limit,
                force=args.force,
                store_chunks=args.chunks,
                progress=None if args.json else _progress,
            )
        except EmbeddingUnavailableError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2

    if args.json:
        print(json.dumps(stats.as_dict(), indent=2))
    else:
        print(stats.render())
    return 0 if stats.ok else 1


if __name__ == "__main__":
    sys.exit(main())
