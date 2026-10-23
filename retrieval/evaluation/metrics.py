"""Retrieval evaluation: metrics, datasets and the report writer.

The metrics are deliberately plain and auditable:

* **Recall@k** — the share of queries where *at least one* relevant document
  is in the top ``k``. This is the metric that matters for an agent: one useful
  hit is enough to start an investigation.
* **MRR@k** — the mean reciprocal rank of the *first* relevant document. It
  punishes a correct document that is buried at position 9.
* **Precision@k** — the share of the top ``k`` that is relevant.
* **nDCG@k** — the standard graded ranking metric, kept because the archive
  evaluation already reports it.

Every metric is computed from a :class:`QueryResult`, which records the ids
that were expected and the ids that came back, so a report can be re-derived
from the raw results without re-running the search.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class QueryResult:
    """The outcome of one evaluation query."""

    query_id: str
    query: str
    expected: list[str]
    retrieved: list[str]
    category: str | None = None
    data_origin: str | None = None
    error: str | None = None

    @property
    def hit_at(self) -> dict[int, bool]:
        """Which cut-offs contain at least one relevant document."""

        return {
            k: any(identifier in self.retrieved[:k] for identifier in self.expected)
            for k in (1, 3, 5, 10, 20)
        }

    @property
    def first_relevant_rank(self) -> int | None:
        """1-based rank of the first relevant document, or ``None``."""

        for position, identifier in enumerate(self.retrieved, start=1):
            if identifier in self.expected:
                return position
        return None

    def as_dict(self) -> dict[str, Any]:
        return {
            "query_id": self.query_id,
            "query": self.query,
            "expected": self.expected,
            "retrieved": self.retrieved,
            "category": self.category,
            "data_origin": self.data_origin,
            "error": self.error,
            "first_relevant_rank": self.first_relevant_rank,
        }


@dataclass
class EvaluationReport:
    """Aggregated metrics for one evaluation run."""

    name: str
    dataset: str
    k: int = 10
    total: int = 0
    evaluated: int = 0
    skipped: int = 0
    errors: int = 0
    hits: int = 0
    reciprocal_rank: float = 0.0
    precision: float = 0.0
    ndcg: float = 0.0
    results: list[QueryResult] = field(default_factory=list)
    by_category: dict[str, dict[str, float]] = field(default_factory=dict)
    corpus_size: int = 0
    embedded_documents: int = 0
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def recall(self) -> float:
        return self.hits / self.evaluated if self.evaluated else 0.0

    @property
    def mrr(self) -> float:
        return self.reciprocal_rank / self.evaluated if self.evaluated else 0.0

    @property
    def mean_precision(self) -> float:
        return self.precision / self.evaluated if self.evaluated else 0.0

    @property
    def mean_ndcg(self) -> float:
        return self.ndcg / self.evaluated if self.evaluated else 0.0

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "dataset": self.dataset,
            "generated_at": datetime.now(UTC).isoformat(),
            "k": self.k,
            "corpus_size": self.corpus_size,
            "embedded_documents": self.embedded_documents,
            "total": self.total,
            "evaluated": self.evaluated,
            "skipped": self.skipped,
            "errors": self.errors,
            "hits": self.hits,
            "recall": round(self.recall, 4),
            "mrr": round(self.mrr, 4),
            "precision": round(self.mean_precision, 4),
            "ndcg": round(self.mean_ndcg, 4),
            "by_category": self.by_category,
            "extra": self.extra,
            "results": [result.as_dict() for result in self.results],
        }


def recall_at_k(results: list[QueryResult], k: int) -> float:
    """Share of queries with at least one relevant document in the top ``k``."""

    if not results:
        return 0.0
    hits = sum(1 for result in results if result.hit_at.get(k, False))
    return hits / len(results)


def reciprocal_rank_at_k(results: list[QueryResult], k: int) -> float:
    """Mean reciprocal rank of the first relevant document within the top ``k``."""

    if not results:
        return 0.0
    total = 0.0
    for result in results:
        rank = result.first_relevant_rank
        if rank is not None and rank <= k:
            total += 1.0 / rank
    return total / len(results)


def precision_at_k(results: list[QueryResult], k: int) -> float:
    """Mean share of the top ``k`` that is relevant."""

    if not results:
        return 0.0
    total = 0.0
    for result in results:
        if not result.expected:
            continue
        relevant = sum(1 for identifier in result.retrieved[:k] if identifier in result.expected)
        total += relevant / k
    return total / len(results)


def ndcg_at_k(results: list[QueryResult], k: int) -> float:
    """Mean normalised discounted cumulative gain over the top ``k``."""

    if not results:
        return 0.0
    total = 0.0
    for result in results:
        if not result.expected:
            continue
        gain = 0.0
        for position, identifier in enumerate(result.retrieved[:k], start=1):
            if identifier in result.expected:
                gain += 1.0 / math.log2(position + 1)
        ideal = sum(1.0 / math.log2(position + 1) for position in range(1, min(k, len(result.expected)) + 1))
        total += gain / ideal if ideal else 0.0
    return total / len(results)


def summarize(
    name: str,
    dataset: str,
    results: list[QueryResult],
    *,
    k: int = 10,
    total: int | None = None,
    skipped: int = 0,
    corpus_size: int = 0,
    embedded_documents: int = 0,
    extra: dict[str, Any] | None = None,
) -> EvaluationReport:
    """Aggregate per-query results into a report."""

    evaluated = [result for result in results if not result.error and result.expected]
    report = EvaluationReport(
        name=name,
        dataset=dataset,
        k=k,
        total=total if total is not None else len(results),
        evaluated=len(evaluated),
        skipped=skipped,
        errors=sum(1 for result in results if result.error),
        corpus_size=corpus_size,
        embedded_documents=embedded_documents,
        results=results,
        extra=extra or {},
    )
    if evaluated:
        report.hits = sum(1 for result in evaluated if result.hit_at.get(k, False))
        report.reciprocal_rank = sum(
            (1.0 / result.first_relevant_rank)
            for result in evaluated
            if result.first_relevant_rank is not None and result.first_relevant_rank <= k
        )
        report.precision = sum(
            sum(1 for identifier in result.retrieved[:k] if identifier in result.expected) / k
            for result in evaluated
        )
        report.ndcg = sum(_ndcg(result, k) for result in evaluated)

        categories: dict[str, list[QueryResult]] = {}
        for result in evaluated:
            categories.setdefault(result.category or "uncategorised", []).append(result)
        report.by_category = {
            category: {
                "count": len(group),
                f"recall@{k}": round(
                    sum(1 for result in group if result.hit_at.get(k, False)) / len(group), 4
                ),
                f"mrr@{k}": round(reciprocal_rank_at_k(group, k), 4),
            }
            for category, group in sorted(categories.items())
        }
    return report


def _ndcg(result: QueryResult, k: int) -> float:
    if not result.expected:
        return 0.0
    gain = 0.0
    for position, identifier in enumerate(result.retrieved[:k], start=1):
        if identifier in result.expected:
            gain += 1.0 / math.log2(position + 1)
    ideal = sum(
        1.0 / math.log2(position + 1)
        for position in range(1, min(k, len(result.expected)) + 1)
    )
    return gain / ideal if ideal else 0.0


def write_report(report: EvaluationReport, out_dir: Path, *, stem: str | None = None) -> tuple[Path, Path]:
    """Write the JSON and Markdown reports; return their paths."""

    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    name = stem or f"{report.name}-{stamp}"
    json_path = out_dir / f"{name}.json"
    md_path = out_dir / f"{name}.md"

    json_path.write_text(
        json.dumps(report.as_dict(), indent=2, ensure_ascii=False), encoding="utf-8"
    )

    lines: list[str] = []
    lines.append(f"# Retrieval evaluation — {report.name}")
    lines.append("")
    lines.append(f"- Dataset: `{report.dataset}`")
    lines.append(f"- Generated: {datetime.now(UTC).isoformat()}")
    lines.append(f"- Corpus: {report.corpus_size} documents "
                 f"({report.embedded_documents} embedded)")
    lines.append(f"- Queries: {report.total} total, {report.evaluated} evaluated, "
                 f"{report.skipped} skipped, {report.errors} errored")
    lines.append("")
    lines.append("## Metrics")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("| --- | --- |")
    lines.append(f"| Recall@{report.k} | {report.recall:.4f} ({report.hits}/{report.evaluated}) |")
    lines.append(f"| MRR@{report.k} | {report.mrr:.4f} |")
    lines.append(f"| Precision@{report.k} | {report.mean_precision:.4f} |")
    lines.append(f"| nDCG@{report.k} | {report.mean_ndcg:.4f} |")
    for cut in (1, 3, 5):
        lines.append(
            f"| Recall@{cut} | {recall_at_k([r for r in report.results if r.expected and not r.error], cut):.4f} |"
        )
    lines.append("")
    if report.by_category:
        lines.append("## By category")
        lines.append("")
        lines.append(f"| Category | Count | Recall@{report.k} | MRR@{report.k} |")
        lines.append("| --- | --- | --- | --- |")
        for category, values in report.by_category.items():
            lines.append(
                f"| {category} | {values['count']} | {values[f'recall@{report.k}']:.4f} | "
                f"{values[f'mrr@{report.k}']:.4f} |"
            )
        lines.append("")
    if report.extra:
        lines.append("## Notes")
        lines.append("")
        for key, value in report.extra.items():
            lines.append(f"- **{key}**: {value}")
        lines.append("")

    failures = [result for result in report.results if result.first_relevant_rank is None]
    if failures:
        lines.append("## Misses")
        lines.append("")
        for result in failures[:40]:
            lines.append(f"- `{result.query_id}` — {result.query[:110]}")
        lines.append("")

    md_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, md_path
