"""Evidence retrieval pipeline.

Runs the three retrievers (vector, keyword, fuzzy), records *how each stage
went* rather than only what it returned, fuses them with weighted RRF, applies
the minimum-score threshold, optionally reranks, and hydrates ranked evidence
with provenance.

Two properties the callers depend on:

* **Backwards compatible** — :func:`search_history` keeps its exact signature
  and return type; :func:`search_history_detailed` adds the diagnostics.
* **Honest** — an unavailable source or a failed retriever is reported, never
  silently folded into "no results".
"""

from __future__ import annotations

import logging
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from enum import StrEnum

import psycopg

from retrieval.config import get_settings
from retrieval.db import connect, fetch_documents_by_ids, insert_source_reference
from retrieval.explanations import build_explanation
from retrieval.hybrid_search.filters import DocumentFilters, normalize_sources
from retrieval.hybrid_search.fuzzy import search_fuzzy
from retrieval.hybrid_search.keyword import search_keyword
from retrieval.hybrid_search.rrf import normalize_scores, rrf
from retrieval.hybrid_search.semantic import (
    index_embedding_coverage,
    search_semantic_with_sections,
    semantic_backend,
)
from retrieval.reranking.cross_encoder import rerank_with_status
from shared.api_contracts.models import HistoryMatch
from shared.errors import BugLensError

logger = logging.getLogger(__name__)

_SNIPPET_CHARS = 240
_TOKEN_RE = re.compile(r"[a-z0-9]+")


class RetrievalMethod(StrEnum):
    VECTOR = "vector"
    KEYWORD = "keyword"
    FUZZY = "fuzzy"


class StageStatus(StrEnum):
    OK = "ok"
    FAILED = "failed"
    SKIPPED = "skipped"


_SOURCE_LABELS = {
    "MANUAL": "manual",
    "JIRA": "Jira",
    "GITHUB_ISSUE": "GitHub issue",
    "GITHUB_PR": "GitHub pull request",
    "CONFLUENCE": "Confluence",
    "RCA": "RCA",
    "SYNTHETIC": "synthetic corpus",
    "BUGZILLA": "Bugzilla",
}


@dataclass
class StageReport:
    """Outcome of a single retriever, independent of what it returned."""

    method: str
    status: str = StageStatus.OK
    candidates: int = 0
    error: str | None = None


@dataclass
class RetrievalOutcome:
    """Full result of a search, including why the ranking looks the way it does."""

    query: str
    matches: list[HistoryMatch] = field(default_factory=list)
    stages: list[StageReport] = field(default_factory=list)
    reranker: str = "disabled"
    reranker_error: str | None = None
    embedding_backend: str = "tfidf-fallback"
    sources_requested: list[str] | None = None
    sources_searched: list[str] = field(default_factory=list)
    sources_unavailable: dict[str, str] = field(default_factory=dict)
    fused_candidates: int = 0
    top_k: int = 0
    min_score: float = 0.0
    embedded_documents: int = 0
    indexed_documents: int = 0
    warnings: list[str] = field(default_factory=list)

    @property
    def retrieval_methods(self) -> list[str]:
        """Retrievers that actually ran (even if they contributed no hits)."""

        return [stage.method for stage in self.stages if stage.status == StageStatus.OK]

    @property
    def method_errors(self) -> dict[str, str]:
        return {
            stage.method: stage.error or "unknown error"
            for stage in self.stages
            if stage.status == StageStatus.FAILED
        }

    @property
    def failures(self) -> list[str]:
        """Human-readable failure descriptions for API diagnostics."""

        failures = [
            f"{name}: {message}" for name, message in sorted(self.method_errors.items())
        ]
        failures.extend(self.warnings)
        failures.extend(f"{name}: {reason}" for name, reason in self.sources_unavailable.items())
        if self.reranker_error:
            failures.append(f"reranker ({self.reranker}): {self.reranker_error}")
        return failures

    @property
    def ok(self) -> bool:
        """True when every requested retrieval stage succeeded."""

        return not self.method_errors and not self.reranker_error

    def as_dict(self) -> dict[str, object]:
        """Flat diagnostics suitable for an API response."""

        return {
            "retrieval_methods": self.retrieval_methods,
            "retrieval_stages": [
                {
                    "method": stage.method,
                    "status": stage.status,
                    "candidates": stage.candidates,
                    "error": stage.error,
                }
                for stage in self.stages
            ],
            "reranker": self.reranker,
            "reranker_error": self.reranker_error,
            "embedding_backend": self.embedding_backend,
            "sources_searched": self.sources_searched,
            "sources_unavailable": self.sources_unavailable,
            "fused_candidates": self.fused_candidates,
            "returned": len(self.matches),
            "top_k": self.top_k,
            "min_score": self.min_score,
            "embedded_documents": self.embedded_documents,
            "indexed_documents": self.indexed_documents,
            "ok": self.ok,
            "failures": self.failures,
        }


def _snippet(body: str, query: str, width: int = _SNIPPET_CHARS) -> str:
    """Return a query-focused excerpt of ``body`` (or its start)."""

    collapsed = " ".join(body.split())
    if len(collapsed) <= width:
        return collapsed
    terms = set(_TOKEN_RE.findall(query.lower()))
    lowered = collapsed.lower()
    position = -1
    for term in terms:
        found = lowered.find(term)
        if found != -1 and (position == -1 or found < position):
            position = found
    if position == -1:
        return collapsed[:width].rstrip() + "…"
    start = max(0, position - width // 3)
    end = min(len(collapsed), start + width)
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(collapsed) else "…"
    return f"{prefix}{collapsed[start:end].strip()}{suffix}"


def _integration_configured(source: str) -> bool:
    """Whether a live integration could supply documents for ``source``."""

    if source in ("MANUAL", "RCA"):
        return True  # index-backed: provided by ingestion, not a live API
    if source == "CONFLUENCE":
        from retrieval.integrations.confluence.loader import confluence_configured

        return confluence_configured()
    if source == "JIRA":
        from retrieval.integrations.jira.client import jira_configured

        return jira_configured()
    if source in ("GITHUB_ISSUE", "GITHUB_PR"):
        return bool(get_settings().github_token)
    return False


def source_availability(
    conn: psycopg.Connection, sources: Sequence[str] | None, project_id: str | None = None
) -> tuple[list[str], dict[str, str]]:
    """Split requested sources into ``(searched, unavailable_with_reason)``.

    With no filter we only report what the index actually contains; with an
    explicit request a source that is empty *and* has no configured integration
    is marked unavailable instead of silently contributing zero results.
    """

    if not sources:
        rows = conn.execute(
            """
            SELECT DISTINCT source_type FROM indexed_documents
            WHERE indexing_status <> 'DELETED'
              AND (%s::uuid IS NULL OR project_id=%s::uuid)
            """
        , (project_id, project_id)).fetchall()
        return sorted(row[0] for row in rows), {}

    counts = _source_counts(conn, sources, project_id)

    searched: list[str] = []
    unavailable: dict[str, str] = {}
    for source in sources:
        if counts.get(source, 0) > 0:
            searched.append(source)
            continue
        label = _SOURCE_LABELS.get(source, source)
        if _integration_configured(source):
            unavailable[source] = (
                f"the {label} integration is configured but no documents are indexed "
                "yet — run ingestion or a sync"
            )
        else:
            unavailable[source] = (
                f"no indexed documents for {label} and the integration is not configured"
            )
    return searched, unavailable


def _source_counts(
    conn: psycopg.Connection, sources: Sequence[str], project_id: str | None = None
) -> dict[str, int]:
    rows = conn.execute(
        """
        SELECT source_type, count(*)
        FROM indexed_documents
        WHERE source_type = ANY(%s::text[])
          AND indexing_status <> 'DELETED'
          AND (%s::uuid IS NULL OR project_id=%s::uuid)
        GROUP BY source_type
        """,
        (list(sources), project_id, project_id),
    ).fetchall()
    return {row[0]: int(row[1]) for row in rows}


def _run_stages(
    conn: psycopg.Connection,
    query: str,
    limit: int,
    filters: DocumentFilters,
    *,
    semantic_limit: int | None = None,
) -> tuple[
    list[tuple[str, list[str]]],
    list[StageReport],
    dict[str, str],
    dict[str, float],
]:
    """Run each retriever, isolating failures so one broken stage never sinks all.

    Returns ``(rankings, stages, sections, similarities)``.

    ``rankings`` pairs each stage's **method** with its ordered document ids.
    Pairing the method with the ranking is what keeps the fusion weights
    aligned: a stage that fails must never shift another stage's weight onto
    its list. (Looking the weight up by position silently re-weighted keyword
    results with the vector weight whenever the vector stage failed.)
    """

    stages: list[StageReport] = []
    rankings: list[tuple[str, list[str]]] = []
    sections: dict[str, str] = {}
    similarities: dict[str, float] = {}

    def _record(method: str, results: list[tuple[str, float]]) -> None:
        rankings.append((method, [doc_id for doc_id, _ in results]))
        stages.append(StageReport(method=method, candidates=len(results)))

    try:
        scored, section_map = search_semantic_with_sections(
            conn, query, semantic_limit or limit, filters=filters
        )
        sections = section_map
        similarities = {doc_id: similarity for doc_id, similarity in scored}
        _record(RetrievalMethod.VECTOR, scored)
    except Exception as exc:  # noqa: BLE001 - a broken embedder must not kill search
        logger.exception("semantic retrieval failed")
        stages.append(
            StageReport(method=RetrievalMethod.VECTOR, status=StageStatus.FAILED,
                        error=f"{type(exc).__name__}: {exc}")
        )

    for method, runner in (
        (RetrievalMethod.KEYWORD, search_keyword),
        (RetrievalMethod.FUZZY, search_fuzzy),
    ):
        try:
            _record(method, runner(conn, query, limit, filters=filters))
        except Exception as exc:  # noqa: BLE001
            logger.exception("%s retrieval failed", method)
            stages.append(
                StageReport(method=method, status=StageStatus.FAILED,
                            error=f"{type(exc).__name__}: {exc}")
            )

    return rankings, stages, sections, similarities


def search_history_detailed(
    query: str,
    top_k: int | None = None,
    conn: psycopg.Connection | None = None,
    *,
    investigation_id: str | None = None,
    sources: Iterable[str] | None = None,
    document_types: Iterable[str] | None = None,
    data_origins: Iterable[str] | None = None,
    verification_status: Iterable[str] | str | None = None,
    related_bug_id: str | None = None,
    component: str | None = None,
    project_id: str | None = None,
) -> RetrievalOutcome:
    """Run the full hybrid pipeline and return every diagnostic it produced."""

    settings = get_settings()
    resolved_top_k = top_k or settings.retrieval_top_k
    outcome = RetrievalOutcome(
        query=query,
        top_k=resolved_top_k,
        min_score=settings.retrieval_min_score,
    )
    if not query or not query.strip():
        return outcome

    normalized_sources = normalize_sources(sources)
    outcome.sources_requested = normalized_sources

    if isinstance(verification_status, str):
        verification_status = [verification_status]

    filters = DocumentFilters.build(
        sources=normalized_sources,
        document_types=document_types,
        data_origins=data_origins,
        verification_statuses=verification_status,
        related_bug_id=related_bug_id,
        component=component,
        project_id=project_id,
    )

    owns_connection = conn is None
    if conn is not None:
        active = conn
    else:
        try:
            active = connect()
        except BugLensError as exc:
            outcome.sources_unavailable = {
                "retrieval": str(exc),
            }
            outcome.stages = []
            return outcome
    try:
        outcome.sources_searched, outcome.sources_unavailable = source_availability(
            active, normalized_sources, project_id
        )
        if normalized_sources and not outcome.sources_searched:
            return outcome

        limit = settings.retrieval_candidate_limit or resolved_top_k
        semantic_limit = limit
        if settings.retrieval_vector_candidate_limit:
            semantic_limit = min(limit, settings.retrieval_vector_candidate_limit)
        rankings, stages, sections, similarities = _run_stages(
            active, query, limit, filters, semantic_limit=semantic_limit
        )
        outcome.stages = stages
        outcome.embedding_backend = semantic_backend(active)
        outcome.embedded_documents, outcome.indexed_documents = index_embedding_coverage(
            active, project_id=project_id
        )
        if outcome.embedding_backend == "tfidf-fallback (no stored vectors)":
            outcome.warnings.append(
                "semantic search is enabled and the embedding model is available, but "
                "no indexed document carries a vector yet — results come from the "
                "keyword, fuzzy and TF-IDF stages; run scripts/reindex_embeddings.py"
            )
        if not rankings:
            return outcome

        # Weights are resolved BY METHOD, never by position: a stage that failed
        # or returned nothing must not shift another stage's weight onto its list.
        weight_by_method = {
            RetrievalMethod.VECTOR: settings.retrieval_weight_vector,
            RetrievalMethod.KEYWORD: settings.retrieval_weight_keyword,
            RetrievalMethod.FUZZY: settings.retrieval_weight_fuzzy,
        }
        participated = [
            (method, ranking) for method, ranking in rankings if ranking
        ]
        participated_weights = [
            weight_by_method.get(method, 0.0) for method, _ in participated
        ]
        if not any(weight > 0 for weight in participated_weights):
            return outcome

        fused = rrf(
            [ranking for _, ranking in participated],
            k=settings.rrf_k,
            weights=participated_weights,
        )
        outcome.fused_candidates = len(fused)
        scored = normalize_scores(
            fused,
            num_lists=len(participated),
            k=settings.rrf_k,
            weights=participated_weights,
        )
        ranked = sorted(scored.items(), key=lambda item: item[1], reverse=True)

        # Which stages surfaced each document (for the evidence fields).
        methods_by_doc: dict[str, list[str]] = {}
        for method, ranking in participated:
            for doc_id in ranking:
                methods_by_doc.setdefault(doc_id, []).append(str(method))

        eligible = [
            (doc_id, score)
            for doc_id, score in ranked
            if score >= settings.retrieval_min_score
        ]
        if not eligible:
            return outcome

        rerank_enabled = settings.reranker_enabled
        pool_limit = resolved_top_k
        if rerank_enabled:
            pool_limit = max(resolved_top_k, settings.reranker_max_candidates)
        pool = eligible[:pool_limit]

        documents = fetch_documents_by_ids(active, [doc_id for doc_id, _ in pool])
        matches: list[HistoryMatch] = []
        for doc_id, score in pool:
            document = documents.get(doc_id)
            if document is None:
                continue
            snippet = _snippet(document.body, query)
            section = sections.get(doc_id)
            doc_methods = methods_by_doc.get(doc_id, [])
            similarity = similarities.get(doc_id)
            explanation = build_explanation(
                query,
                title=document.title,
                snippet=snippet,
                section=section,
                component=document.component,
                source_type=document.source_type,
                document_type=document.document_type,
                data_origin=document.data_origin,
                retrieval_methods=doc_methods,
                similarity_score=similarity,
                fused_score=score,
            )
            matches.append(
                HistoryMatch(
                    record_id=doc_id,
                    title=document.title,
                    source_url=document.source_url,
                    source_type=document.source_type,
                    score=round(score, 4),
                    snippet=snippet,
                    synthetic=document.synthetic,
                    affected_files=document.affected_files,
                    external_id=document.external_id,
                    space=document.space_key,
                    component=document.component,
                    section=section,
                    root_cause=document.root_cause,
                    resolution=document.resolution,
                    source_modified_at=document.source_modified_at,
                    document_type=document.document_type,
                    related_bug_id=document.related_bug_id,
                    verification_status=document.verification_status,
                    data_origin=document.data_origin,
                    similarity_score=round(similarity, 4) if similarity is not None else None,
                    retrieval_method=doc_methods[0] if doc_methods else None,
                    retrieval_methods=doc_methods,
                    explanation=explanation,
                )
            )

        matches, rerank_mode, rerank_error = rerank_with_status(
            query, matches, max_candidates=settings.reranker_max_candidates
        )
        outcome.reranker = rerank_mode
        outcome.reranker_error = rerank_error
        outcome.matches = matches[:resolved_top_k]

        if investigation_id is not None:
            try:
                for match in outcome.matches:
                    insert_source_reference(
                        active,
                        investigation_id=investigation_id,
                        document_id=match.record_id,
                        source_type=match.source_type,
                        external_id=match.external_id,
                        source_url=match.source_url,
                        snippet=match.snippet,
                        score=match.score,
                    )
                if owns_connection:
                    active.commit()
            except Exception:  # noqa: BLE001 - provenance is optional, search is not
                logger.exception("Could not persist source references")
                if owns_connection:
                    active.rollback()
        return outcome
    finally:
        if owns_connection:
            active.close()


def search_history(
    query: str,
    top_k: int | None = None,
    conn: psycopg.Connection | None = None,
    *,
    investigation_id: str | None = None,
    sources: Iterable[str] | None = None,
    document_types: Iterable[str] | None = None,
    data_origins: Iterable[str] | None = None,
    verification_status: Iterable[str] | str | None = None,
    related_bug_id: str | None = None,
    component: str | None = None,
    project_id: str | None = None,
) -> list[HistoryMatch]:
    """Return ranked historical matches for a bug query.

    Args:
        query: bug title + description (free text).
        top_k: maximum results; defaults to ``RETRIEVAL_TOP_K``.
        conn: an existing connection; one is opened and closed if omitted.
        investigation_id: when given, persist ``source_references`` rows.
        sources: optional ``source_type`` filter (e.g. ``["RCA", "CONFLUENCE"]``).
        document_types: optional document-type filter (e.g. ``["BUG", "RCA"]``).
        data_origins: optional provenance filter (``["real"]``/``["synthetic"]``).
        verification_status: optional verification-status filter.
        related_bug_id: restrict to documents linked to one bug.
        component: restrict to one component.
    """

    return search_history_detailed(
        query,
        top_k,
        conn,
        investigation_id=investigation_id,
        sources=sources,
        document_types=document_types,
        data_origins=data_origins,
        verification_status=verification_status,
        related_bug_id=related_bug_id,
        component=component,
        project_id=project_id,
    ).matches
