"""Evaluate retrieval against the labelled evaluation sets.

Three modes, each answering a different question:

``--bundle``
    The 100 labelled synthetic queries from the bundle. Every query names the
    exact document ids that should be retrieved, so this is the only mode with
    a complete ground truth — and therefore the only one that can gate a
    release. It measures Recall@5/10, MRR@10, Precision@10 and nDCG@10.

``--pairs``
    The archive duplicate pairs (``data/duplicate_pairs.yaml``) over the real
    archive corpus: one relevant document per query.

``--real``
    The held-out Bugzilla split (``test.csv``) queried against the indexed
    real corpus. These bugs are deliberately *not* indexed, so there is no
    relevance label; the harness reports an objective proxy instead — how often
    the top hit belongs to the same component, and how confident it is. It is
    labelled as a proxy in the report and is never presented as a recall.

Usage::

    python scripts/evaluate_retrieval.py --bundle --fail-under 0.5
    python scripts/evaluate_retrieval.py --pairs --k 10
    python scripts/evaluate_retrieval.py --real --limit 200
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from retrieval.db import connect  # noqa: E402
from retrieval.evaluation import (  # noqa: E402
    QueryResult,
    load_archive_pairs,
    load_bundle_jsonl,
    load_bundle_queries,
    load_held_out_bugzilla,
    summarize,
    write_bundle_jsonl,
    write_report,
)
from retrieval.hybrid_search.search import search_history_detailed  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = REPO_ROOT / "reports" / "retrieval"


def _external_id_map(conn) -> dict[str, str]:
    rows = conn.execute(
        "SELECT external_id, id::text FROM indexed_documents WHERE external_id IS NOT NULL"
    ).fetchall()
    return {external: doc_id for external, doc_id in rows}


def _corpus_stats(conn) -> tuple[int, int]:
    total = conn.execute(
        "SELECT count(*) FROM indexed_documents WHERE indexing_status <> 'DELETED'"
    ).fetchone()[0]
    embedded = conn.execute(
        """
        SELECT count(*) FROM indexed_documents
        WHERE indexing_status <> 'DELETED' AND embedding IS NOT NULL
        """
    ).fetchone()[0]
    return int(total), int(embedded)


def _run_labelled(
    conn,
    queries,
    id_map: dict[str, str],
    *,
    k: int,
    sources: list[str] | None,
) -> tuple[list[QueryResult], int]:
    results: list[QueryResult] = []
    skipped = 0
    for query in queries:
        expected_ids = [id_map[identifier] for identifier in query.expected if identifier in id_map]
        if not expected_ids:
            skipped += 1
            continue
        outcome = search_history_detailed(query.query, top_k=k, conn=conn, sources=sources)
        results.append(
            QueryResult(
                query_id=query.query_id,
                query=query.query,
                expected=expected_ids,
                retrieved=[match.record_id for match in outcome.matches],
                category=query.category,
                data_origin=query.data_origin,
            )
        )
    return results, skipped


def _run_bugzilla_proxy(conn, queries, *, k: int, limit: int | None) -> tuple[list[QueryResult], dict]:
    """Query the index with unseen real bugs and score the top hit's component."""

    rows = conn.execute(
        """
        SELECT id::text, component
        FROM indexed_documents
        WHERE indexing_status <> 'DELETED' AND data_origin = 'real'
        """
    ).fetchall()
    component_by_id = {doc_id: component for doc_id, component in rows}

    selected = queries[:limit] if limit else queries
    results: list[QueryResult] = []
    same_component = 0
    scored = 0
    for query in selected:
        outcome = search_history_detailed(query.query, top_k=k, conn=conn)
        retrieved = [match.record_id for match in outcome.matches]
        top = retrieved[0] if retrieved else None
        results.append(
            QueryResult(
                query_id=query.query_id,
                query=query.query,
                expected=[],
                retrieved=retrieved,
                category=query.category,
                data_origin=query.data_origin,
            )
        )
        if top is not None and top in component_by_id:
            scored += 1
            if component_by_id[top] == query.category:
                same_component += 1
    extra = {
        "proxy": "top-1 component agreement",
        "scored": scored,
        "same_component": same_component,
        "same_component_rate": round(same_component / scored, 4) if scored else 0.0,
        "note": "no relevance labels exist for the held-out split — this is a "
        "proxy, not a recall",
    }
    return results, extra


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", action="store_true", help="synthetic labelled evaluation")
    parser.add_argument("--pairs", action="store_true", help="archive duplicate pairs")
    parser.add_argument("--real", action="store_true", help="held-out Bugzilla proxy")
    parser.add_argument("--eval-set", type=Path, default=None, help="JSONL evaluation set")
    parser.add_argument("--pairs-file", type=Path, default=None)
    parser.add_argument("--real-csv", type=Path, default=REPO_ROOT / "test.csv")
    parser.add_argument("--k", type=int, default=10)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--sources", nargs="*", default=None)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--build-eval-set", action="store_true",
                        help="write data/evaluation/retrieval_eval_set.jsonl and exit")
    parser.add_argument("--fail-under", type=float, default=None,
                        help="exit non-zero when recall@K is below this value")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if args.build_eval_set:
        queries = load_bundle_queries()
        path = write_bundle_jsonl(queries)
        print(f"wrote {len(queries)} queries to {path}")
        return 0

    modes = [mode for mode in (args.bundle, args.pairs, args.real) if mode]
    if not modes:
        parser.error("choose at least one of --bundle, --pairs, --real")

    started = time.perf_counter()
    reports = []
    exit_code = 0

    with connect() as conn:
        id_map = _external_id_map(conn)
        corpus_size, embedded = _corpus_stats(conn)

        for mode in modes:
            if mode == "bundle":
                queries = (
                    load_bundle_jsonl(args.eval_set)
                    if args.eval_set
                    else load_bundle_queries()
                )
                results, skipped = _run_labelled(
                    conn, queries, id_map, k=args.k, sources=args.sources
                )
                report = summarize(
                    "synthetic-bundle",
                    "buglens_synthetic_csv/retrieval_evaluation.csv",
                    results,
                    k=args.k,
                    total=len(queries),
                    skipped=skipped,
                    corpus_size=corpus_size,
                    embedded_documents=embedded,
                    extra={
                        "sources": args.sources or "all",
                        "expected_documents_per_query": 3,
                    },
                )
            elif mode == "pairs":
                queries = load_archive_pairs(args.pairs_file) if args.pairs_file else load_archive_pairs()
                results, skipped = _run_labelled(
                    conn, queries, id_map, k=args.k, sources=args.sources
                )
                report = summarize(
                    "archive-pairs",
                    "data/duplicate_pairs.yaml",
                    results,
                    k=args.k,
                    total=len(queries),
                    skipped=skipped,
                    corpus_size=corpus_size,
                    embedded_documents=embedded,
                    extra={"sources": args.sources or "all"},
                )
            else:
                queries = load_held_out_bugzilla(args.real_csv)
                results, extra = _run_bugzilla_proxy(
                    conn, queries, k=args.k, limit=args.limit
                )
                report = summarize(
                    "bugzilla-held-out",
                    str(args.real_csv),
                    results,
                    k=args.k,
                    total=len(queries),
                    corpus_size=corpus_size,
                    embedded_documents=embedded,
                    extra=extra,
                )

            json_path, md_path = write_report(report, args.out_dir)
            report.extra["report_json"] = str(json_path)
            report.extra["report_md"] = str(md_path)
            reports.append(report)

            print(f"=== {report.name} ===")
            print(f"corpus          : {corpus_size} documents ({embedded} embedded)")
            print(f"queries         : {report.total} total, {report.evaluated} evaluated, "
                  f"{report.skipped} skipped, {report.errors} errored")
            if report.evaluated:
                print(f"Recall@{report.k}    : {report.recall:.4f}  ({report.hits}/{report.evaluated})")
                print(f"MRR@{report.k}       : {report.mrr:.4f}")
                print(f"Precision@{report.k} : {report.mean_precision:.4f}")
                print(f"nDCG@{report.k}      : {report.mean_ndcg:.4f}")
            if report.extra.get("same_component_rate") is not None:
                print(f"top-1 component agreement: {report.extra['same_component_rate']:.4f} "
                      f"({report.extra['same_component']}/{report.extra['scored']})")
            print(f"report          : {md_path}")
            print()

            if args.fail_under is not None and report.evaluated and report.recall < args.fail_under:
                print(
                    f"FAIL: recall@{report.k} {report.recall:.4f} < {args.fail_under:.4f}"
                )
                exit_code = 1

    if args.json:
        print(json.dumps([report.as_dict() for report in reports], indent=2, ensure_ascii=False))
    print(f"total duration  : {time.perf_counter() - started:.1f}s")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
