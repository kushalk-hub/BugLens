"""Evaluation datasets and harnesses for the retrieval pipeline.

Three evaluations, each answering a different question:

``synthetic``
    The labelled bundle evaluation (100 queries, each with the exact document
    ids that should be retrieved). This is the only evaluation with a complete
    ground truth, so it is the one that gates a release.

``archive``
    The existing ``data/duplicate_pairs.yaml`` labels over the real archive
    corpus. One relevant document per query.

``bugzilla``
    The held-out real Bugzilla split (``test.csv``) queried against the
    indexed real corpus. There are no relevance labels for this one, so it
    reports an *objective proxy* instead of a recall: how often the top hit
    belongs to the same component, and how confident the top hit is. It is
    reported as a proxy, never as a recall.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

import yaml

from retrieval.evaluation.metrics import QueryResult

REPO_ROOT = Path(__file__).resolve().parents[2]
BUNDLE_DIR = REPO_ROOT / "buglens_synthetic_retrieval_csv" / "buglens_synthetic_csv"
EVAL_CSV = BUNDLE_DIR / "retrieval_evaluation.csv"
EVAL_JSONL = REPO_ROOT / "data" / "evaluation" / "retrieval_eval_set.jsonl"
ARCHIVE_PAIRS = REPO_ROOT / "data" / "duplicate_pairs.yaml"


@dataclass
class EvalQuery:
    """One labelled evaluation query."""

    query_id: str
    query: str
    expected: list[str]
    category: str | None = None
    data_origin: str | None = None


def load_bundle_queries(path: Path = EVAL_CSV) -> list[EvalQuery]:
    """Load the synthetic evaluation queries from the bundle CSV."""

    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    queries: list[EvalQuery] = []
    for row in rows:
        expected = [
            part.strip()
            for part in (row.get("expected_document_ids") or "").split(";")
            if part.strip()
        ]
        if not expected:
            continue
        queries.append(
            EvalQuery(
                query_id=(row.get("query_id") or f"Q{len(queries) + 1}").strip(),
                query=(row.get("query_text") or "").strip(),
                expected=expected,
                category=(row.get("category") or None),
                data_origin=(row.get("data_origin") or None),
            )
        )
    return queries


def write_bundle_jsonl(queries: list[EvalQuery], path: Path = EVAL_JSONL) -> Path:
    """Write the evaluation set as JSONL (one query per line)."""

    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        json.dumps(
            {
                "query_id": query.query_id,
                "query": query.query,
                "expected_document_ids": query.expected,
                "category": query.category,
                "data_origin": query.data_origin,
            },
            ensure_ascii=False,
        )
        for query in queries
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def load_bundle_jsonl(path: Path = EVAL_JSONL) -> list[EvalQuery]:
    """Read a JSONL evaluation set."""

    queries: list[EvalQuery] = []
    if not path.exists():
        return queries
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        data = json.loads(line)
        queries.append(
            EvalQuery(
                query_id=data["query_id"],
                query=data["query"],
                expected=list(data.get("expected_document_ids") or []),
                category=data.get("category"),
                data_origin=data.get("data_origin"),
            )
        )
    return queries


def load_archive_pairs(path: Path = ARCHIVE_PAIRS) -> list[EvalQuery]:
    """Load the archive duplicate pairs (one relevant document each)."""

    if not path.exists():
        return []
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    pairs = data["pairs"] if isinstance(data, dict) else data
    queries: list[EvalQuery] = []
    for index, pair in enumerate(pairs, start=1):
        queries.append(
            EvalQuery(
                query_id=str(pair.get("id") or pair.get("query_id") or f"PAIR-{index:04d}"),
                query=str(pair["query"]),
                expected=[str(pair["expected_external_id"])],
                category="archive",
                data_origin="real",
            )
        )
    return queries


def load_held_out_bugzilla(path: Path) -> list[EvalQuery]:
    """Turn the held-out ``test.csv`` split into queries.

    The query is the bug's own title and description — the thing a developer
    would type — and there is no expected document, because these bugs are
    deliberately not indexed. The harness uses the component agreement of the
    top hit as an objective proxy for usefulness.
    """

    if not path.exists():
        return []
    queries: list[EvalQuery] = []
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            title = (row.get("Title") or "").strip()
            description = (row.get("Description") or "").strip()
            if not title:
                continue
            issue_id = (row.get("Issue_id") or "").strip()
            queries.append(
                EvalQuery(
                    query_id=f"MOZTEST-{issue_id}",
                    query=f"{title}\n{description}".strip(),
                    expected=[],
                    category=(row.get("Component") or "unknown").strip() or "unknown",
                    data_origin="real",
                )
            )
    return queries
