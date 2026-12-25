"""Search service: turns a validated :class:`SearchRequest` into a response.

Deliberately a separate module from the router so tests can stub
``search_history_detailed`` without any database I/O, and so the "retrieval is
down" case is mapped to an explicit 503 rather than to an empty result set.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from time import perf_counter

import psycopg

from retrieval.hybrid_search.search import search_history_detailed
from shared.api_contracts.models import SearchRequest, SearchResponse
from shared.errors import BugLensError, ErrorCode

logger = logging.getLogger(__name__)

# Raised when the index cannot be reached at all — structurally different from
# "the index is reachable and nothing matched".
_UNAVAILABLE_ISSUE = "The search index could not be reached."


def run_search(request: SearchRequest) -> SearchResponse:
    """Execute the hybrid pipeline and package its diagnostics."""

    started = perf_counter()
    try:
        outcome = search_history_detailed(
            request.query,
            request.top_k,
            investigation_id=request.investigation_id,
            sources=request.sources,
            document_types=request.document_types,
            data_origins=request.data_origins,
            verification_status=request.verification_status,
            related_bug_id=request.related_bug_id,
            component=request.component,
            project_id=request.project_id,
        )
    except (psycopg.OperationalError, psycopg.InterfaceError, OSError) as exc:
        logger.warning("Search index unreachable: %s", exc)
        raise BugLensError(
            ErrorCode.UPSTREAM_ERROR,
            "Search is unavailable because the index could not be reached.",
            details=[{"field": "query", "issue": _UNAVAILABLE_ISSUE}],
            http_status=503,
        ) from exc

    elapsed_ms = int((perf_counter() - started) * 1000)
    return SearchResponse(
        query=outcome.query,
        results=outcome.matches,
        retrieval_methods=outcome.retrieval_methods,
        reranker=outcome.reranker,
        embedding_backend=outcome.embedding_backend,
        sources_requested=outcome.sources_requested,
        sources_searched=outcome.sources_searched,
        sources_unavailable=outcome.sources_unavailable,
        fused_candidates=outcome.fused_candidates,
        failures=outcome.failures,
        elapsed_ms=elapsed_ms,
        generated_at=datetime.now(UTC),
    )
