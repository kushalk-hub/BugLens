"""Evaluation of the retrieval pipeline.

Kept deliberately separate from the search code so the evaluation can be run
against a frozen snapshot of the index and re-scored later.
"""

from __future__ import annotations

from retrieval.evaluation.datasets import (
    EvalQuery,
    load_archive_pairs,
    load_bundle_jsonl,
    load_bundle_queries,
    load_held_out_bugzilla,
    write_bundle_jsonl,
)
from retrieval.evaluation.metrics import (
    EvaluationReport,
    QueryResult,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank_at_k,
    summarize,
    write_report,
)

__all__ = [
    "EvalQuery",
    "EvaluationReport",
    "QueryResult",
    "load_archive_pairs",
    "load_bundle_jsonl",
    "load_bundle_queries",
    "load_held_out_bugzilla",
    "ndcg_at_k",
    "precision_at_k",
    "recall_at_k",
    "reciprocal_rank_at_k",
    "summarize",
    "write_bundle_jsonl",
    "write_report",
]
