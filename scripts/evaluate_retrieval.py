"""Evaluate ``search_history`` against the labelled duplicate pairs.

Resolves each pair's ``expected_external_id`` to a document id, runs the hybrid
search and reports Precision@k, Recall (hit-rate) and MRR. Pairs whose expected
document is not loaded are skipped and reported as uncovered, so the harness
still works when only a subset of the corpus is seeded.

Usage::

    python scripts/evaluate_retrieval.py --k 10
"""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml

from retrieval.db import connect
from retrieval.hybrid_search.search import search_history

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PAIRS = REPO_ROOT / "data" / "duplicate_pairs.yaml"


def _external_id_map(conn) -> dict[str, str]:
    rows = conn.execute(
        "SELECT external_id, id::text FROM indexed_documents WHERE external_id IS NOT NULL"
    ).fetchall()
    return {external: doc_id for external, doc_id in rows}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=Path, default=DEFAULT_PAIRS)
    parser.add_argument("--k", type=int, default=10)
    args = parser.parse_args()

    data = yaml.safe_load(args.pairs.read_text(encoding="utf-8"))
    pairs = data["pairs"] if isinstance(data, dict) else data

    with connect() as conn:
        id_map = _external_id_map(conn)
        total_docs = conn.execute("SELECT count(*) FROM indexed_documents").fetchone()[0]
        embedded = conn.execute(
            "SELECT count(*) FROM indexed_documents WHERE embedding IS NOT NULL"
        ).fetchone()[0]

        evaluated = 0
        hits = 0
        reciprocal_rank = 0.0
        precision_sum = 0.0
        skipped: list[str] = []

        for pair in pairs:
            expected_id = id_map.get(str(pair["expected_external_id"]))
            if expected_id is None:
                skipped.append(pair["expected_external_id"])
                continue

            results = search_history(pair["query"], top_k=args.k, conn=conn)
            evaluated += 1
            retrieved = [match.record_id for match in results]
            if expected_id in retrieved:
                hits += 1
                reciprocal_rank += 1.0 / (retrieved.index(expected_id) + 1)
                # Each pair has exactly one relevant document, so P@k is 1/k on a
                # hit and 0 otherwise — counting every returned row as relevant
                # (the previous behaviour) measured nothing.
                if args.k:
                    precision_sum += 1.0 / args.k

    print(f"corpus            : {total_docs} documents ({embedded} embedded)")
    print(f"pairs total       : {len(pairs)}")
    print(f"pairs evaluated   : {evaluated}")
    print(f"pairs uncovered   : {len(skipped)}")
    if skipped:
        preview = ", ".join(skipped[:8])
        suffix = " ..." if len(skipped) > 8 else ""
        print(f"  uncovered ids   : {preview}{suffix}")
    if evaluated:
        print(f"Recall@{args.k}      : {hits / evaluated:.3f}  ({hits}/{evaluated})")
        print(f"MRR               : {reciprocal_rank / evaluated:.3f}")
        print(f"mean Prec@{args.k}  : {precision_sum / evaluated:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
