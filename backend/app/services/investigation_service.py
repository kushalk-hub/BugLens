"""Investigation lifecycle: create, plan, persist and report."""

from __future__ import annotations

import logging
import os
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from ai.llm import client as llm_client
from ai.workflows import investigation_graph
from backend.app.core.config import get_settings
from backend.app.repositories.investigation_repository import (
    InvestigationRecord,
    InvestigationRepository,
)
from backend.app.services import evidence_service
from shared.api_contracts.models import (
    InvestigationCreateRequest,
    InvestigationPlan,
    InvestigationStatusResponse,
    InvestigationSummary,
    ReportBugSummary,
    ReportResponse,
    RetrievalDiagnostics,
    TestRun,
)
from shared.enums.status import (
    InvestigationStatus,
    ReviewDecision,
    StepStatus,
    TestOutcome,
    VerificationStatus,
)
from shared.errors import BugLensError, ErrorCode

# Honest, static statements about what this pipeline does and does not do.
REPORT_LIMITATIONS = [
    "Retrieval matches are historical text-similarity evidence, not proof of a shared root cause.",
    "No independent root-cause verification is performed.",
]
logger = logging.getLogger(__name__)
_graph_locks: dict[str, threading.Lock] = {}
_graph_locks_guard = threading.Lock()
_GRAPH_ROOT = Path(os.getenv("BUGLENS_GRAPHIFY_DIR", ".buglens/graphify")).resolve()


def retrieval_limitations(
    diagnostics: RetrievalDiagnostics | None, match_count: int
) -> list[str]:
    """Turn retrieval diagnostics into reader-facing caveats.

    Written so that an empty ``history_matches`` list is never ambiguous: the
    report says whether the search ran, which retrievers were missing, and
    which requested sources were unavailable.
    """

    if diagnostics is None:
        return []

    limitations: list[str] = []
    for method in sorted({"vector", "keyword", "fuzzy"} - set(diagnostics.retrieval_methods)):
        limitations.append(f"The {method} retriever did not run or failed; its results are absent.")
    for source, reason in sorted(diagnostics.sources_unavailable.items()):
        limitations.append(f"Source {source} was requested but unavailable: {reason}.")
    if diagnostics.reranker == "lexical_fallback":
        limitations.append(
            "Ranking used a lexical fallback reranker, not a cross-encoder model."
        )
    elif diagnostics.reranker == "unavailable":
        limitations.append("Reranking was requested but could not run.")
    if match_count == 0:
        if diagnostics.ok:
            limitations.append(
                "The search completed successfully and found no matching historical evidence."
            )
        else:
            limitations.append(
                "The search did not complete successfully; an empty history_matches "
                "list here is not evidence that no similar bug exists."
            )
    return limitations


def parse_investigation_id(value: str) -> str:
    """Normalise and validate an investigation id, raising ``VALIDATION_ERROR``."""

    try:
        return str(UUID(value))
    except (ValueError, AttributeError, TypeError) as exc:
        raise BugLensError(
            ErrorCode.VALIDATION_ERROR,
            "investigation_id must be a UUID.",
            details=[{"field": "investigation_id", "issue": "not a valid UUID"}],
        ) from exc


def _require_record(
    investigation_id: str, repository: InvestigationRepository
) -> InvestigationRecord:
    record = repository.get(investigation_id)
    if record is None:
        raise BugLensError(ErrorCode.NOT_FOUND, "Investigation not found.")
    return record


def create_investigation(
    request: InvestigationCreateRequest, repository: InvestigationRepository
) -> InvestigationSummary:
    investigation_id = str(uuid4())
    now = datetime.now(UTC)
    record = InvestigationRecord(
        id=investigation_id,
        status=InvestigationStatus.PENDING.value,
        title=request.title,
        description=request.description,
        source=request.source.value,
        created_at=now,
        updated_at=now,
        repro_steps=request.repro_steps,
        stack_trace=request.stack_trace,
        jira_key=request.jira_key,
        repo_url=request.repo_url,
        commit_sha=request.commit_sha,
    )
    repository.create(record)

    # Seed the lifecycle plan template (deterministic, no LLM call). The real
    # planning runs ONCE in the background thread — planning here as well
    # would double the LLM cost and desync the lifecycle step indices.
    repository.save_plan(investigation_id, investigation_graph.heuristic_plan(request))

    return InvestigationSummary(
        id=record.id,
        status=InvestigationStatus(record.status),
        verification_status=None,
        repo_url=record.repo_url,
        commit_sha=record.commit_sha,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _set_stage(repository: InvestigationRepository, investigation_id: str, plan: InvestigationPlan,
               index: int, status: StepStatus, *, error: str | None = None) -> None:
    now = datetime.now(UTC)
    if index >= len(plan.steps):
        # The canvas derives stage state from context if the planner supplies fewer stages.
        return
    step = plan.steps[index]
    if status is StepStatus.RUNNING:
        step.started_at = now
    else:
        step.finished_at = now
    step.status = status
    step.error = error
    repository.update_progress(investigation_id, InvestigationStatus.RUNNING.value, plan)


def run_investigation_background(investigation_id: str, request: InvestigationCreateRequest,
                                 repository: InvestigationRepository) -> None:
    """Execute demo workflow and persist each real stage transition."""
    plan = repository.get_plan(investigation_id)
    if plan is None or not plan.steps:
        plan = investigation_graph.heuristic_plan(request)
    limitations: list[str] = list(REPORT_LIMITATIONS)

    # Watchdog: if the workflow is still RUNNING after 120s, mark it FAILED so
    # the UI stops polling and the user sees an honest failure instead of a
    # permanent "running" spinner.
    def _watchdog() -> None:
        try:
            time.sleep(120)
            rec = repository.get(investigation_id)
            if rec is not None and rec.status == InvestigationStatus.RUNNING.value:
                p = repository.get_plan(investigation_id) or plan
                for step in p.steps:
                    if step.status is StepStatus.RUNNING:
                        step.status = StepStatus.FAILED
                        step.finished_at = datetime.now(UTC)
                        step.error = "Stage timed out; see server logs."
                timeout_note = "The investigation timed out after 120s."
                repository.save_limitations(investigation_id, limitations + [timeout_note])
                repository.update_progress(investigation_id, InvestigationStatus.FAILED.value, p)
                logger.warning(
                    "Investigation %s timed out and was marked FAILED.", investigation_id
                )
        except Exception:
            logger.exception("Watchdog failed for %s", investigation_id)

    threading.Thread(target=_watchdog, daemon=True).start()

    try:
        _set_stage(repository, investigation_id, plan, 0, StepStatus.RUNNING)
        matches, diagnostics = evidence_service.retrieve_evidence(request)
        repository.save_history_matches(investigation_id, matches)
        repository.save_retrieval_diagnostics(investigation_id, diagnostics)
        _set_stage(repository, investigation_id, plan, 0, StepStatus.DONE)

        _set_stage(repository, investigation_id, plan, 1, StepStatus.RUNNING)
        locations = _localize_sample_repo(request, matches)
        repository.save_code_locations(investigation_id, locations)
        planner = llm_client.get_planner(get_settings())
        plan = investigation_graph.run_investigation(request, history_matches=matches,
            code_locations=locations, planner=planner)
        # retain lifecycle steps alongside planner facts/hypotheses
        lifecycle = repository.get_plan(investigation_id)
        if lifecycle:
            plan.steps = lifecycle.steps
        _set_stage(repository, investigation_id, plan, 1, StepStatus.DONE)

        _set_stage(repository, investigation_id, plan, 2, StepStatus.RUNNING)
        try:
            _generate_graph(investigation_id, locations, request.title)
            _set_stage(repository, investigation_id, plan, 2, StepStatus.DONE)
        except Exception as exc:  # graph failures must not fail the investigation
            limitations.append(f"graphify: unavailable ({str(exc)[:300]})")
            _set_stage(
                repository, investigation_id, plan, 2, StepStatus.SKIPPED,
                error="Graph unavailable",
            )

        _set_stage(repository, investigation_id, plan, 3, StepStatus.RUNNING)
        test_runs: list[TestRun] = []
        repo_root = os.getenv("SAMPLE_REPO_PATH", "").strip()
        if repo_root and Path(repo_root).is_dir():
            try:
                from code_intelligence.test_runner.runner import run_tests
                test_runs = [
                    run_tests(
                        repo_root,
                        "pytest tests/test_blueprints.py -q",
                        request.commit_sha or "",
                    )
                ]
            except Exception as exc:
                now = datetime.now(UTC)
                test_runs = [
                    TestRun(
                        command="pytest tests/test_blueprints.py -q",
                        commit_sha=request.commit_sha or "",
                        outcome=TestOutcome.INCONCLUSIVE,
                        error=str(exc)[:500],
                        started_at=now,
                        finished_at=now,
                    )
                ]
                limitations.append("Test execution was inconclusive because the runner failed.")
        else:
            limitations.append(
                "Test execution was skipped because SAMPLE_REPO_PATH is unset or unavailable."
            )
        repository.save_test_runs(investigation_id, test_runs)
        _set_stage(
            repository, investigation_id, plan, 3,
            StepStatus.DONE if test_runs else StepStatus.SKIPPED,
            error=None if test_runs else "SAMPLE_REPO_PATH is unset or unavailable",
        )

        _set_stage(repository, investigation_id, plan, 4, StepStatus.RUNNING)
        repository.save_plan(investigation_id, plan)
        repository.save_limitations(investigation_id, limitations)
        _set_stage(repository, investigation_id, plan, 4, StepStatus.DONE)
        repository.update_progress(investigation_id, InvestigationStatus.COMPLETED.value, plan)
    except Exception:
        logger.exception("Investigation workflow failed: %s", investigation_id)
        try:
            current = repository.get_plan(investigation_id) or plan
            for step in current.steps:
                if step.status is StepStatus.RUNNING:
                    step.status = StepStatus.FAILED
                    step.finished_at = datetime.now(UTC)
                    step.error = "Stage failed; see server logs."
            repository.save_limitations(
                investigation_id,
                limitations + ["The investigation workflow encountered an internal error."],
            )
            repository.update_progress(investigation_id, InvestigationStatus.FAILED.value, current)
        except Exception:
            logger.exception("Could not persist failed workflow state: %s", investigation_id)


def _localize_sample_repo(request: InvestigationCreateRequest, matches: list) -> list:
    """Delegate to the code_intelligence seam, which resolves the repo from
    SAMPLE_REPO_PATH and degrades to [] (honest localization, never guesses)."""
    try:
        from code_intelligence.localization import localize

        return list(localize(request, matches))
    except Exception:  # noqa: BLE001 - localization must never abort the run
        logger.exception("Code localization seam unavailable; continuing without locations.")
        return []


def _generate_graph(
    investigation_id: str, locations: list, title: str, repo_root: str | None = None
) -> Path:
    target_dir = (_GRAPH_ROOT / investigation_id).resolve()
    if not target_dir.is_relative_to(_GRAPH_ROOT):
        raise ValueError("Invalid graph artifact path")
    target_dir.mkdir(parents=True, exist_ok=True)
    artifact = target_dir / "graphify.html"
    with _graph_locks_guard:
        lock = _graph_locks.setdefault(investigation_id, threading.Lock())
    if not lock.acquire(timeout=120):
        raise TimeoutError("generation timed out waiting for another request")
    try:
        if artifact.is_file():
            return artifact
        root = (repo_root or os.getenv("SAMPLE_REPO_PATH", "")).strip()
        if not root:
            raise ValueError("SAMPLE_REPO_PATH is not set")
        from backend.app.services.graphify_render import (
            graph_stats,
            render_graphify_html,
            truncate_graph,
        )
        from code_intelligence.graph.builder import build_repo_graph

        graph = truncate_graph(build_repo_graph(root), 2000)
        flagged = list(locations or [])
        html_text = render_graphify_html(graph, flagged, title or "Code graph")
        artifact.write_text(html_text, encoding="utf-8")
        import json as _json

        payload = {
            "schema": "buglens.repo-graph.v1",
            "nodes": [
                {
                    "id": i,
                    "kind": n.kind,
                    "file_path": n.file_path,
                    "symbol": n.symbol,
                    "start_line": n.start_line,
                    "end_line": n.end_line,
                }
                for i, n in enumerate(graph.nodes)
            ],
            "edges": [
                {"id": k, "kind": e.kind, "src": e.src, "dst": e.dst}
                for k, e in enumerate(graph.edges)
            ],
            "stats": graph_stats(graph),
            "truncated": graph.truncated,
            "dropped_symbols": graph.dropped_symbols,
            "dropped_files": graph.dropped_files,
        }
        (target_dir / "graph.json").write_text(_json.dumps(payload, indent=2), encoding="utf-8")
        return artifact
    finally:
        lock.release()


def graphify_artifact(investigation_id: str, repository: InvestigationRepository) -> Path:
    target = (_GRAPH_ROOT / investigation_id / "graphify.html").resolve()
    if not target.is_relative_to(_GRAPH_ROOT):
        raise BugLensError(ErrorCode.VALIDATION_ERROR, "Invalid investigation id.")
    if target.is_file():
        return target
    record = _require_record(investigation_id, repository)
    started = time.monotonic()
    try:
        artifact = _generate_graph(
            investigation_id, repository.get_code_locations(investigation_id), record.title
        )
        if time.monotonic() - started > 120:
            raise TimeoutError("generation timed out")
        return artifact
    except TimeoutError as exc:
        reason = "generation timed out"
        _record_graph_failure(repository, investigation_id, reason)
        raise BugLensError(ErrorCode.SANDBOX_ERROR, "Graph generation timed out.") from exc
    except Exception as exc:
        _record_graph_failure(repository, investigation_id, str(exc)[:300])
        raise BugLensError(ErrorCode.SANDBOX_ERROR, "Graph is unavailable.") from exc


def graphify_meta(investigation_id: str):
    import json as _json

    from shared.api_contracts.models import GraphifyMetaResponse

    canonical = parse_investigation_id(investigation_id)
    target = (_GRAPH_ROOT / canonical / "graphify.html").resolve()
    if not target.is_file():
        return GraphifyMetaResponse(available=False)
    meta = GraphifyMetaResponse(available=True, schema_version="buglens.repo-graph.v1")
    gj = target.parent / "graph.json"
    if gj.is_file():
        try:
            data = _json.loads(gj.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return GraphifyMetaResponse(available=True, schema_version="buglens.repo-graph.v1")
        stats = data.get("stats") or {}
        meta.files = int(stats.get("files", 0))
        meta.symbols = int(stats.get("symbols", 0))
        meta.edges = int(stats.get("edges", 0))
        meta.invalid_files = int(stats.get("invalid_files", 0))
        meta.truncated = bool(data.get("truncated", False))
        meta.dropped_symbols = int(data.get("dropped_symbols", 0))
        meta.dropped_files = int(data.get("dropped_files", 0))
        meta.schema_version = data.get("schema") or meta.schema_version
    return meta


def _record_graph_failure(
    repository: InvestigationRepository, investigation_id: str, reason: str
) -> None:
    limitations = repository.get_limitations(investigation_id) or list(REPORT_LIMITATIONS)
    prefix = "graphify: "
    limitations = [item for item in limitations if not item.startswith(prefix)]
    limitations.append(f"graphify: {reason}")
    repository.save_limitations(investigation_id, limitations)


def get_investigation(
    investigation_id: str, repository: InvestigationRepository
) -> InvestigationStatusResponse:
    record = _require_record(investigation_id, repository)
    plan = repository.get_plan(investigation_id)
    return InvestigationStatusResponse(
        id=record.id,
        status=InvestigationStatus(record.status),
        verification_status=record.verification_status,
        repo_url=record.repo_url,
        commit_sha=record.commit_sha,
        steps=plan.steps if plan else [],
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def get_investigation_report(
    investigation_id: str, repository: InvestigationRepository
) -> ReportResponse:
    try:
        return _get_investigation_report_impl(investigation_id, repository)
    except BugLensError:
        # 404 / 409 / validation are documented statuses — do not mask them.
        raise
    except Exception as exc:
        import logging
        logger = logging.getLogger(__name__)
        logger.exception(f"Report generation failed for {investigation_id}: {exc}")
        raise BugLensError(
            ErrorCode.INTERNAL_ERROR,
            f"Report generation failed: {type(exc).__name__}: {exc}",
            details=[{"field": "report", "issue": str(exc)}],
        ) from exc


def _get_investigation_report_impl(
    investigation_id: str, repository: InvestigationRepository
) -> ReportResponse:
    record = _require_record(investigation_id, repository)
    if record.status in {InvestigationStatus.PENDING.value, InvestigationStatus.RUNNING.value}:
        raise BugLensError(ErrorCode.CONFLICT, "Report not ready; investigation is still running.")
    plan = repository.get_plan(investigation_id)
    matches = repository.get_history_matches(investigation_id)
    code_locations = repository.get_code_locations(investigation_id)
    diagnostics = repository.get_retrieval_diagnostics(investigation_id)
    test_runs = repository.get_test_runs(investigation_id)
    if any(run.outcome is TestOutcome.FAILED for run in test_runs):
        test_outcome = TestOutcome.FAILED
    elif test_runs and all(run.outcome is TestOutcome.PASSED for run in test_runs):
        test_outcome = TestOutcome.PASSED
    elif any(run.outcome is TestOutcome.INCONCLUSIVE for run in test_runs):
        test_outcome = TestOutcome.INCONCLUSIVE
    else:
        test_outcome = TestOutcome.NOT_RUN

    limitations = repository.get_limitations(investigation_id) or list(REPORT_LIMITATIONS)
    limitations.extend(retrieval_limitations(diagnostics, len(matches)))
    if code_locations:
        limitations = [item for item in limitations if "code localization" not in item.lower()]
    if not test_runs:
        limitations.append("Test execution was not performed; no test runs were recorded.")
    return ReportResponse(
        investigation_id=record.id,
        bug=ReportBugSummary(title=record.title, description=record.description),
        commit_sha=record.commit_sha,
        verification_status=record.verification_status or VerificationStatus.NEEDS_REVIEW,
        review_decision=ReviewDecision.PENDING,
        facts=plan.facts if plan else [],
        hypotheses=plan.hypotheses if plan else [],
        unknowns=plan.unknowns if plan else [],
        history_matches=matches,
        code_locations=repository.get_code_locations(investigation_id),
        test_runs=test_runs,
        test_outcome=test_outcome,
        limitations=limitations,
        retrieval=diagnostics,
        llm_calls=plan.llm_calls if plan else [],
        generated_at=datetime.now(UTC),
    )
