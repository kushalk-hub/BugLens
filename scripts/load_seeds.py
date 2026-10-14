"""Load a seed corpus (JSON or CSV) into PostgreSQL.

Usage::

    python scripts/load_seeds.py                         # default JSON sample
    python scripts/load_seeds.py --seed database/seeds/seed_minimal.csv
    python scripts/load_seeds.py --seed data/processed/issues.csv --no-embed --limit 200

Upserts documents (keyed by ``(source_type, external_id)``) and, when
embeddings are enabled, computes embeddings with the shared model.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from retrieval.db import connect
from retrieval.embeddings.embed import embeddings_enabled
from retrieval.indexing.loader import load_seed_file

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SEED = REPO_ROOT / "database" / "seeds" / "seed_documents.json"


def main() -> int:
    parser = argparse.ArgumentParser(description="Load BugLens seed documents.")
    parser.add_argument("--seed", type=Path, default=DEFAULT_SEED)
    parser.add_argument(
        "--no-embed",
        action="store_true",
        help="skip embedding generation (keyword/fuzzy search still work)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="only load the first N rows (useful for large corpora)",
    )
    args = parser.parse_args()

    embed = not args.no_embed
    if embed and not embeddings_enabled():
        print("embeddings disabled by settings; loading without embeddings")
        embed = False

    with connect() as conn:
        count = load_seed_file(conn, args.seed, embed=embed, limit=args.limit)
    print(f"loaded {count} documents from {args.seed.name} (embed={embed})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
