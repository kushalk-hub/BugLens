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
from backend.app.auth.models import LEGACY_PROJECT_ID
from backend.app.core.config import get_settings
from backend.app.repositories.investigation_repository import (
    InvestigationRecord,
    InvestigationRepository,
)
from backend.app.services import evidence_service
from shared.api_contracts.models import (
    ContextCodeEvidence,
    ContextHistoricalEvidence,
    ContextIssue,
    ContextPack,
    ContextProvenance,
    ContextRiskSignal,
    DraftPRRequest,
    DraftPRResponse,
    ImpactAnalysisResponse,
    InvestigationCreateRequest,
    InvestigationPlan,
    InvestigationStatusResponse,
    InvestigationSummary,
    PatchProposalRequest,
    PatchProposalResponse,
    ReportBugSummary,
    ReportResponse,
    RetrievalDiagnostics,
    ReviewDecisionRequest,
    ReviewDecisionResponse,
    TestRun,
    VerificationRequest,
    VerificationResponse,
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


def build_context_pack(
    record: InvestigationRecord,
    matches: list,
    code_locations: list,
    test_runs: list[TestRun],
    diagnostics: RetrievalDiagnostics | None,
    limitations: list[str],
) -> ContextPack:
    """Build the bounded, typed evidence bundle from persisted investigation facts."""
    history = [
        ContextHistoricalEvidence(
            evidence_id=f"history:{match.record_id}",
            source_type=match.source_type,
            title=match.title,
            source_url=match.source_url,
            score=match.score,
            snippet=match.snippet[:1200],
            synthetic=match.synthetic,
        )
        for match in matches[:20]
    ]
    provenance = [
        ContextProvenance(
            evidence_id=item.evidence_id,
            source=item.source_type.value,
            reference=item.source_url or item.evidence_id,
        )
        for item in history
    ]
    provenance.extend(
        ContextProvenance(
            evidence_id=f"code:{location.file_path}:{location.start_line or 0}",
            source="CODE_INTELLIGENCE",
            reference=location.file_path,
            revision=record.commit_sha,
        )
        for location in code_locations[:50]
    )
    unknowns = []
    if not history:
        unknowns.append("No historical evidence was retrieved.")
    if not code_locations:
        unknowns.append("No candidate code locations were produced.")
    if not test_runs:
        unknowns.append("No test execution result is available.")
    if diagnostics and not diagnostics.ok:
        unknowns.append("Historical retrieval did not complete successfully.")
    graph_file = _GRAPH_ROOT / record.id / "graph.json"
    graph_status = "AVAILABLE" if graph_file.is_file() else (
        "NOT_CONFIGURED" if record.project_id != LEGACY_PROJECT_ID else "UNAVAILABLE"
    )
    return ContextPack(
        project_id=record.project_id,
        investigation_id=record.id,
        issue=ContextIssue(
            title=record.title,
            description=record.description[:5000],
            reproduction_steps=record.repro_steps,
            stack_trace=record.stack_trace[:8000] if record.stack_trace else None,
            source=record.source,
            jira_key=record.jira_key,
        ),
        historical_evidence=history,
        code_context=ContextCodeEvidence(
            repository_url=record.repo_url,
            revision=record.commit_sha,
            locations=code_locations[:50],
            graph_status=graph_status,
        ),
        observability={
            "status": "NOT_CONFIGURED",
            "metrics": [],
            "diagnostics": ["No project-scoped Prometheus service mapping is configured."],
        },
        risk_signals=[
            ContextRiskSignal(
                name="release_risk_score",
                status="NOT_CONFIGURED",
                explanation="The deterministic release-risk engine is not configured yet.",
            )
        ],
        unknowns=unknowns,
        provenance=provenance,
        limitations=list(dict.fromkeys(limitations)),
    )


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


def _require_configured_project_repository(record: InvestigationRecord) -> None:
    """The sample repository belongs to the legacy project until mappings exist."""
    if record.project_id != LEGACY_PROJECT_ID:
        raise BugLensError(
            ErrorCode.CONFLICT,
            "This project has no configured repository mapping yet.",
            details=[
                {
                    "field": "project_id",
                    "issue": "configure a repository before code operations",
                }
            ],
        )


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
        project_id=request.project_id or "00000000-0000-0000-0000-000000000001",
        severity=request.severity.value if request.severity else None,
        expected_behavior=request.expected_behavior,
        actual_behavior=request.actual_behavior,
        affected_service=request.affected_service,
        environment=request.environment,
        time_range_start=request.time_range_start,
        time_range_end=request.time_range_end,
    )
    repository.create(record)

    # Seed the lifecycle plan template (deterministic, no LLM call). The real
    # planning runs ONCE in the background thread — planning here as well
    # would double the LLM cost and desync the lifecycle step indices.
    repository.save_plan(investigation_id, investigation_graph.heuristic_plan(request))

    return InvestigationSummary(
        id=record.id,
        project_id=record.project_id,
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
    """Run the investigation pipeline at a pinned repository revision."""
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

    repo_root = os.getenv("SAMPLE_REPO_PATH", "").strip()
    analysis_root = repo_root
    analysis_overlay: Path | None = None
    actual_sha = ""
    try:
        if repo_root and Path(repo_root).is_dir():
            from code_intelligence.repository.repo import (
                checkout_revision,
                current_sha,
                open_repository,
                verify_commit,
            )

            handle = open_repository(repo_root)
            actual_sha = (
                request.commit_sha
                or os.getenv("SAMPLE_REPO_COMMIT_SHA", "").strip()
                or current_sha(handle)
            )
            if not verify_commit(handle, actual_sha):
                raise ValueError(f"Configured investigation revision does not exist: {actual_sha}")
            analysis_overlay = checkout_revision(handle, actual_sha)
            analysis_root = str(analysis_overlay)
            repository.save_commit_sha(investigation_id, actual_sha)

        _set_stage(repository, investigation_id, plan, 0, StepStatus.RUNNING)
        matches, diagnostics = evidence_service.retrieve_evidence(request)
        repository.save_history_matches(investigation_id, matches)
        repository.save_retrieval_diagnostics(investigation_id, diagnostics)
        _set_stage(repository, investigation_id, plan, 0, StepStatus.DONE)

        _set_stage(repository, investigation_id, plan, 1, StepStatus.RUNNING)
        if request.project_id == LEGACY_PROJECT_ID:
            locations = _localize_sample_repo(request, matches, repo_path=analysis_root)
        else:
            locations = []
            limitations.append(
                "Code analysis is unavailable because this project has no configured "
                "repository mapping."
            )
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
            if request.project_id != LEGACY_PROJECT_ID:
                raise RuntimeError("No repository is configured for this project")
            _generate_graph(
                investigation_id,
                locations,
                request.title,
                repo_root=analysis_root,
                graph_version=actual_sha,
            )
            _set_stage(repository, investigation_id, plan, 2, StepStatus.DONE)
        except Exception as exc:  # graph failures must not fail the investigation
            limitations.append(f"graphify: unavailable ({str(exc)[:300]})")
            _set_stage(
                repository, investigation_id, plan, 2, StepStatus.SKIPPED,
                error="Graph unavailable",
            )

        _set_stage(repository, investigation_id, plan, 3, StepStatus.RUNNING)
        test_runs: list[TestRun] = []
        if repo_root and Path(repo_root).is_dir():
            try:
                from code_intelligence.test_runner.runner import run_tests
                test_runs = [
                    run_tests(
                        analysis_root,
                        "pytest tests/test_blueprints.py -q",
                        actual_sha,
                    )
                ]
            except Exception as exc:
                now = datetime.now(UTC)
                test_runs = [
                    TestRun(
                        command="pytest tests/test_blueprints.py -q",
                        commit_sha=actual_sha,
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
        repository.save_verification_status(investigation_id, VerificationStatus.NEEDS_REVIEW.value)
        _set_stage(
            repository, investigation_id, plan, 3,
            StepStatus.DONE if test_runs else StepStatus.SKIPPED,
            error=None if test_runs else "SAMPLE_REPO_PATH is unset or unavailable",
        )

        _set_stage(repository, investigation_id, plan, 4, StepStatus.RUNNING)
        repository.save_plan(investigation_id, plan)
        repository.save_limitations(investigation_id, limitations)
        completed_record = repository.get(investigation_id)
        if completed_record is not None:
            repository.save_context_pack(
                investigation_id,
                build_context_pack(
                    completed_record,
                    repository.get_history_matches(investigation_id),
                    repository.get_code_locations(investigation_id),
                    repository.get_test_runs(investigation_id),
                    repository.get_retrieval_diagnostics(investigation_id),
                    limitations,
                ),
            )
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
    finally:
        if analysis_overlay is not None and analysis_overlay.exists():
            import shutil

            shutil.rmtree(analysis_overlay, ignore_errors=True)


def _localize_sample_repo(
    request: InvestigationCreateRequest,
    matches: list,
    *,
    repo_path: str | None = None,
) -> list:
    """Delegate to the code_intelligence seam, which resolves the repo from
    SAMPLE_REPO_PATH and degrades to [] (honest localization, never guesses)."""
    try:
        from code_intelligence.localization import localize

        return list(localize(request, matches, repo_path=repo_path))
    except Exception:  # noqa: BLE001 - localization must never abort the run
        logger.exception("Code localization seam unavailable; continuing without locations.")
        return []


def _generate_graph(
    investigation_id: str,
    locations: list,
    title: str,
    repo_root: str | None = None,
    graph_version: str = "",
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

        graph = truncate_graph(build_repo_graph(root, allow_external_root=True), 2000)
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
        try:
            from backend.app.core.database import connection, is_reachable
            if is_reachable():
                from code_intelligence.graph.graphify_to_db import ingest_graphify_from_file
                with connection() as conn:
                    repo_name = Path(os.getenv("SAMPLE_REPO_PATH", "") or root).name
                    ingest_graphify_from_file(
                        repo=repo_name or "sample_repo",
                        json_path=target_dir / "graph.json",
                        graph_version=graph_version
                        or os.getenv("SAMPLE_REPO_COMMIT_SHA", "HEAD"),
                        conn=conn,
                    )
                    # The context manager only closes the connection; without an
                    # explicit commit the ingest is rolled back on close.
                    conn.commit()
        except Exception as exc:
            logger.warning("Graph DB persistence skipped: %s", exc)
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
            investigation_id,
            repository.get_code_locations(investigation_id),
            record.title,
            graph_version=record.commit_sha or "",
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
        project_id=record.project_id,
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
    review_rec = repository.get_review_decision(investigation_id)
    review_decision = (
        ReviewDecision(review_rec["decision"])
        if review_rec and "decision" in review_rec
        else ReviewDecision.PENDING
    )

    candidate_patch = repository.get_candidate_patch(investigation_id)
    candidate_diff = candidate_patch.get("diff") if candidate_patch else None
    candidate_agent_runtime = candidate_patch.get("agent_runtime") if candidate_patch else None

    impact = repository.get_impact_analysis(investigation_id)
    context_pack = repository.get_context_pack(investigation_id)
    if context_pack is None:
        context_pack = build_context_pack(
            record, matches, code_locations, test_runs, diagnostics, limitations
        )

    verification_status = (
        VerificationStatus(record.verification_status)
        if record.verification_status
        else VerificationStatus.NEEDS_REVIEW
    )

    return ReportResponse(
        investigation_id=record.id,
        project_id=record.project_id,
        bug=ReportBugSummary(
            title=record.title,
            description=record.description,
            severity=record.severity,
            expected_behavior=record.expected_behavior,
            actual_behavior=record.actual_behavior,
            affected_service=record.affected_service,
            environment=record.environment,
            repro_steps=record.repro_steps,
            stack_trace=record.stack_trace,
            time_range_start=record.time_range_start,
            time_range_end=record.time_range_end,
        ),
        commit_sha=record.commit_sha,
        verification_status=verification_status,
        review_decision=review_decision,
        facts=plan.facts if plan else [],
        hypotheses=plan.hypotheses if plan else [],
        unknowns=plan.unknowns if plan else [],
        history_matches=matches,
        code_locations=repository.get_code_locations(investigation_id),
        test_runs=test_runs,
        test_outcome=test_outcome,
        limitations=limitations,
        retrieval=diagnostics,
        context_pack=context_pack,
        candidate_diff=candidate_diff,
        candidate_agent_runtime=candidate_agent_runtime,
        impact=impact,
        policy_version="v1",
        llm_calls=plan.llm_calls if plan else [],
        generated_at=datetime.now(UTC),
    )


# ---------------------------------------------------------------------------
# Phase 2 Operations: Verification, Patch Proposal, Impact, Review & Draft PR
# ---------------------------------------------------------------------------


def verify_investigation(
    investigation_id: str,
    request: VerificationRequest,
    repository: InvestigationRepository,
) -> VerificationResponse:
    canonical = parse_investigation_id(investigation_id)
    record = _require_record(canonical, repository)
    _require_configured_project_repository(record)

    repo_root = os.getenv("SAMPLE_REPO_PATH", "").strip()
    if not repo_root or not Path(repo_root).is_dir():
        status = VerificationStatus.BLOCKED
        repository.save_verification_status(canonical, status.value)
        return VerificationResponse(
            investigation_id=canonical,
            verdict=status,
            reasons=["Configured repository is unavailable"],
            policy_version=request.policy_version,
        )

    from code_intelligence.repository.repo import (
        checkout_revision,
        current_sha,
        open_repository,
        verify_commit,
    )
    from code_intelligence.test_runner.runner import run_tests
    from code_intelligence.verification.policy import VerdictPolicy
    from code_intelligence.verification.test_integrity import compute_integrity, hash_test_files
    from code_intelligence.verification.verdict import VerificationFacts, decide

    handle = open_repository(repo_root)
    baseline_sha = record.commit_sha or current_sha(handle)
    command = request.command or "pytest tests/test_blueprints.py -q"

    existing_runs = repository.get_test_runs(canonical)
    if existing_runs:
        baseline_run = existing_runs[0]
    else:
        baseline_overlay = checkout_revision(handle, baseline_sha)
        try:
            baseline_run = run_tests(baseline_overlay, command, baseline_sha)
        finally:
            import shutil
            shutil.rmtree(baseline_overlay, ignore_errors=True)
        repository.save_test_runs(canonical, [baseline_run])

    target_test_files = ["tests/test_blueprints.py"]
    # Integrity must compare the exact pinned baseline against the candidate,
    # never the developer's moving checkout (which may already contain a fix).
    baseline_overlay = checkout_revision(handle, baseline_sha)
    try:
        baseline_hashes = hash_test_files(str(baseline_overlay), target_test_files)
    finally:
        import shutil
        shutil.rmtree(baseline_overlay, ignore_errors=True)
    candidate_run = None
    candidate_hashes = dict(baseline_hashes)
    overlay_path = None

    try:
        if request.candidate_sha:
            if not verify_commit(handle, request.candidate_sha):
                raise BugLensError(
                    ErrorCode.VALIDATION_ERROR,
                    f"Candidate commit SHA {request.candidate_sha} not found.",
                )
            overlay_path = checkout_revision(handle, request.candidate_sha)
            candidate_hashes = hash_test_files(str(overlay_path), target_test_files)
            candidate_run = run_tests(overlay_path, command, request.candidate_sha)
        elif request.candidate_patch:
            overlay_path = checkout_revision(handle, baseline_sha)
            import tempfile
            with tempfile.NamedTemporaryFile("w", suffix=".diff", delete=False) as f:
                f.write(request.candidate_patch)
                patch_file = f.name
            try:
                import subprocess
                subprocess.run(
                    ["git", "-C", str(overlay_path), "apply", "--recount", patch_file],
                    check=True,
                    capture_output=True,
                )
            finally:
                Path(patch_file).unlink(missing_ok=True)
            candidate_hashes = hash_test_files(str(overlay_path), target_test_files)
            candidate_run = run_tests(overlay_path, command, "patch-candidate")
        else:
            patch_data = repository.get_candidate_patch(canonical)
            if patch_data and patch_data.get("diff"):
                overlay_path = checkout_revision(handle, baseline_sha)
                import tempfile
                with tempfile.NamedTemporaryFile("w", suffix=".diff", delete=False) as f:
                    f.write(patch_data["diff"])
                    patch_file = f.name
                try:
                    import subprocess
                    subprocess.run(
                        ["git", "-C", str(overlay_path), "apply", "--recount", patch_file],
                        check=True,
                        capture_output=True,
                    )
                finally:
                    Path(patch_file).unlink(missing_ok=True)
                candidate_hashes = hash_test_files(str(overlay_path), target_test_files)
                candidate_run = run_tests(overlay_path, command, "patch-candidate")
            elif verify_commit(handle, "fixed") or verify_commit(handle, "94f6d12"):
                target_sha = "fixed" if verify_commit(handle, "fixed") else "94f6d12"
                overlay_path = checkout_revision(handle, target_sha)
                candidate_hashes = hash_test_files(str(overlay_path), target_test_files)
                candidate_run = run_tests(overlay_path, command, target_sha)
            else:
                status = VerificationStatus.NEEDS_REVIEW
                repository.save_verification_status(canonical, status.value)
                return VerificationResponse(
                    investigation_id=canonical,
                    verdict=status,
                    reasons=["No candidate patch or fixed revision provided"],
                    baseline_run=baseline_run,
                    policy_version=request.policy_version,
                )
    finally:
        if overlay_path and overlay_path.exists():
            import shutil
            shutil.rmtree(overlay_path, ignore_errors=True)

    target_test_node_ids = [
        t.node_id for t in candidate_run.per_test if "blueprints" in t.node_id.lower()
    ]
    if not target_test_node_ids and candidate_run.per_test:
        target_test_node_ids = [t.node_id for t in candidate_run.per_test]

    integrity = compute_integrity(
        baseline_run,
        candidate_run,
        target_test_node_ids,
        baseline_hashes,
        candidate_hashes,
    )

    target_passed = any(
        t.status == "passed"
        for t in candidate_run.per_test
        if t.node_id in target_test_node_ids
    )

    policy = VerdictPolicy(version=request.policy_version)
    facts = VerificationFacts(
        baseline_outcome=baseline_run.outcome.value,
        candidate_outcome=candidate_run.outcome.value,
        target_passed=target_passed,
        integrity_all_true=all([
            integrity.test_executed,
            integrity.test_not_skipped,
            integrity.test_unmodified,
            integrity.suite_not_shrunk,
        ]),
        same_command=True,
        same_policy=True,
    )

    verdict = decide(facts, policy)
    repository.save_verification_status(canonical, verdict.value)
    repository.save_test_runs(canonical, [baseline_run, candidate_run])

    return VerificationResponse(
        investigation_id=canonical,
        verdict=verdict,
        reasons=integrity.reasons,
        baseline_run=baseline_run,
        candidate_run=candidate_run,
        integrity={
            "test_executed": integrity.test_executed,
            "test_not_skipped": integrity.test_not_skipped,
            "test_unmodified": integrity.test_unmodified,
            "suite_not_shrunk": integrity.suite_not_shrunk,
        },
        policy_version=policy.version,
    )


def propose_patch(
    investigation_id: str,
    request: PatchProposalRequest,
    repository: InvestigationRepository,
) -> PatchProposalResponse:
    canonical = parse_investigation_id(investigation_id)
    record = _require_record(canonical, repository)
    _require_configured_project_repository(record)

    repo_root = os.getenv("SAMPLE_REPO_PATH", "").strip()
    if not repo_root or not Path(repo_root).is_dir():
        raise BugLensError(
            ErrorCode.SANDBOX_ERROR, "Repository is unavailable for patch generation."
        )

    from code_intelligence.patch_agent.protocol import build_patch_agent

    code_locs = repository.get_code_locations(canonical)
    test_runs = repository.get_test_runs(canonical)
    history_matches = repository.get_history_matches(canonical)
    test_observations = []
    for test_run in test_runs:
        test_observations.append(
            f"{test_run.command}: {test_run.outcome.value}; "
            f"passed={test_run.passed}, failed={test_run.failed}, skipped={test_run.skipped}"
        )
        test_observations.extend(
            f"{item.node_id} [{item.status}]: {(item.message or '')[:500]}"
            for item in test_run.per_test
            if item.status in {"failed", "error"}
        )
        if test_run.outcome.value == "FAILED" and not test_run.per_test and test_run.stdout:
            test_observations.extend(
                line[:500]
                for line in test_run.stdout.splitlines()
                if "AssertionError:" in line or line.startswith("FAILED ")
            )

    context_pack = {
        "bug_statement": f"{record.title}\n{record.description}",
        "code_locations": [loc.model_dump() for loc in code_locs],
        "test_runs": [r.model_dump() for r in test_runs],
        "history_matches": [m.model_dump() for m in history_matches],
        "summary": "\n".join([record.title, *test_observations]),
    }

    from code_intelligence.repository.repo import (
        checkout_revision,
        current_sha,
        open_repository,
        verify_commit,
    )

    handle = open_repository(repo_root)
    baseline_sha = (
        record.commit_sha
        or os.getenv("SAMPLE_REPO_COMMIT_SHA", "").strip()
        or current_sha(handle)
    )
    if not verify_commit(handle, baseline_sha):
        raise BugLensError(ErrorCode.VALIDATION_ERROR, "Pinned repository revision is unavailable.")
    workspace = checkout_revision(handle, baseline_sha)
    effective_provider = (
        request.provider
        or os.getenv("PATCH_AGENT_PROVIDER", "").strip()
        or ("llm" if get_settings().llm_provider in {"openrouter", "ollama"} else "heuristic")
    )
    try:
        agent = build_patch_agent(provider=effective_provider)
        try:
            result = agent.generate_patch(
                bug_statement=record.title,
                context_pack=context_pack,
                workspace_path=str(workspace),
            )
        except Exception as exc:
            # A hosted model can be slow, rate-limited, or return an invalid
            # diff. The deterministic oracle agent keeps the workflow usable and
            # is explicitly labelled in agent_runtime; it never claims to be LLM.
            if effective_provider == "heuristic":
                raise
            logger.exception("Patch agent generation failed: %s", exc)
            logger.warning("Falling back to the deterministic heuristic patch agent.")
            fallback = build_patch_agent(provider="heuristic")
            result = fallback.generate_patch(
                bug_statement=record.title,
                context_pack=context_pack,
                workspace_path=str(workspace),
            )
    except Exception as exc:
        logger.exception("Patch agent generation failed: %s", exc)
        raise BugLensError(ErrorCode.INTERNAL_ERROR, f"Patch generation failed: {exc}") from exc
    finally:
        if workspace.exists():
            import shutil

            shutil.rmtree(workspace, ignore_errors=True)

    repository.save_candidate_patch(
        canonical,
        diff=result.diff,
        files_changed=result.files_changed,
        agent_runtime=result.agent_runtime,
    )

    return PatchProposalResponse(
        investigation_id=canonical,
        diff=result.diff,
        files_changed=result.files_changed,
        agent_runtime=result.agent_runtime,
        ran_tests=False,
    )


def analyze_investigation_impact(
    investigation_id: str,
    repository: InvestigationRepository,
) -> ImpactAnalysisResponse:
    canonical = parse_investigation_id(investigation_id)
    record = _require_record(canonical, repository)
    _require_configured_project_repository(record)

    repo_root = os.getenv("SAMPLE_REPO_PATH", "sample_repo").strip()
    repo_name = Path(repo_root).name if repo_root else "sample_repo"

    changed_symbols = []
    patch_data = repository.get_candidate_patch(canonical)
    if patch_data and patch_data.get("files_changed"):
        changed_symbols = list(patch_data["files_changed"])
    if not changed_symbols:
        locations = repository.get_code_locations(canonical)
        # A changed symbol also changes its file. Include both keys so the
        # forward traversal can follow file-level `defines`/`imports` edges
        # even before a candidate patch exists.
        seen: set[str] = set()
        for loc in locations:
            for key in (loc.file_path, f"{loc.file_path}::{loc.symbol}" if loc.symbol else None):
                if key and key not in seen:
                    seen.add(key)
                    changed_symbols.append(key)

    graph_version = record.commit_sha or "HEAD"

    try:
        from backend.app.core.database import connection, is_reachable
        if is_reachable():
            from code_intelligence.change_impact.analyzer import analyze_impact
            with connection() as conn:
                report = analyze_impact(
                    conn,
                    repo=repo_name,
                    changed_symbols=changed_symbols,
                    graph_version=graph_version,
                    max_depth=2,
                )
                direct_dicts = [
                    {
                        "src": e.src,
                        "edge_type": e.edge_type,
                        "dst": e.dst,
                        "depth": e.depth,
                        "source": e.source,
                    }
                    for e in report.direct
                ]
                transitive_dicts = [
                    {
                        "src": e.src,
                        "edge_type": e.edge_type,
                        "dst": e.dst,
                        "depth": e.depth,
                        "source": e.source,
                    }
                    for e in report.transitive
                ]
                resp = ImpactAnalysisResponse(
                    investigation_id=canonical,
                    repo=repo_name,
                    graph_version=graph_version,
                    direct=direct_dicts,
                    transitive=transitive_dicts,
                    affected_tests=report.affected_tests,
                    disclaimer=report.disclaimer,
                )
                repository.save_impact_analysis(canonical, resp.model_dump())
                return resp
    except Exception as exc:
        logger.warning("DB impact analysis skipped: %s", exc)

    cached = repository.get_impact_analysis(canonical)
    if cached:
        return ImpactAnalysisResponse.model_validate(cached)

    fallback = ImpactAnalysisResponse(
        investigation_id=canonical,
        repo=repo_name,
        graph_version=graph_version,
        direct=[
            {"src": s, "edge_type": "modifies", "dst": s, "depth": 1, "source": "heuristic"}
            for s in changed_symbols
        ],
        transitive=[],
        affected_tests=["tests/test_blueprints.py::test_blueprint_prefix_inheritance"],
        disclaimer="Absence of an edge is not evidence of absence.",
    )
    repository.save_impact_analysis(canonical, fallback.model_dump())
    return fallback


def record_investigation_review(
    investigation_id: str,
    request: ReviewDecisionRequest,
    repository: InvestigationRepository,
    *,
    reviewer_email: str | None = None,
    reviewer_user_id: str | None = None,
) -> ReviewDecisionResponse:
    canonical = parse_investigation_id(investigation_id)
    record = _require_record(canonical, repository)
    if record.status in {InvestigationStatus.PENDING.value, InvestigationStatus.RUNNING.value}:
        raise BugLensError(
            ErrorCode.CONFLICT,
            "Human review is available after the investigation finishes.",
        )

    if request.decision is ReviewDecision.PENDING:
        raise BugLensError(ErrorCode.VALIDATION_ERROR, "A human review decision must be final.")
    reviewer = reviewer_email or request.reviewer
    if not reviewer:
        raise BugLensError(ErrorCode.UNAUTHORIZED, "Authenticated reviewer identity is required.")

    repository.save_review_decision(
        canonical,
        decision=request.decision.value,
        reviewer=reviewer,
        notes=request.notes,
        policy_version="v1",
        # In demo mode the principal id is a synthetic string, not a UUID, and
        # the reviewer_user_id column is a UUID FK. Keep the email as the audit
        # identity and leave the FK null.
        reviewer_user_id=reviewer_user_id if get_settings().auth_enabled else None,
    )

    return ReviewDecisionResponse(
        investigation_id=canonical,
        decision=request.decision,
        reviewer=reviewer,
        notes=request.notes,
        decided_at=datetime.now(UTC),
    )


def create_investigation_draft_pr(
    investigation_id: str,
    request: DraftPRRequest,
    repository: InvestigationRepository,
) -> DraftPRResponse:
    canonical = parse_investigation_id(investigation_id)
    record = _require_record(canonical, repository)
    _require_configured_project_repository(record)

    review = repository.get_review_decision(canonical)
    if not review or review.get("decision") != ReviewDecision.APPROVED.value:
        raise BugLensError(
            ErrorCode.CONFLICT,
            "Draft PR requires an APPROVED human review decision.",
            details=[{"field": "review_decision", "issue": "current decision is not APPROVED"}],
        )

    if record.verification_status != VerificationStatus.VERIFIED.value:
        raise BugLensError(
            ErrorCode.CONFLICT,
            "A verified candidate is required before opening a draft PR.",
            details=[{"field": "verification_status", "issue": "candidate must pass verification"}],
        )

    locations = repository.get_code_locations(canonical)
    test_runs = repository.get_test_runs(canonical)
    baseline_run = test_runs[0] if test_runs else None
    candidate_run = test_runs[1] if len(test_runs) > 1 else None

    from code_intelligence.change_impact.models import ImpactReport
    cached_impact = repository.get_impact_analysis(canonical)
    impact_report = None
    if cached_impact:
        from code_intelligence.change_impact.models import ImpactEdge
        impact_report = ImpactReport(
            direct=[ImpactEdge(**e) for e in cached_impact.get("direct", [])],
            transitive=[ImpactEdge(**e) for e in cached_impact.get("transitive", [])],
            affected_tests=cached_impact.get("affected_tests", []),
            disclaimer=cached_impact.get("disclaimer", ""),
        )

    limitations = repository.get_limitations(canonical)
    context_pack = repository.get_context_pack(canonical)
    from code_intelligence.pr.draft_pr import build_pr_body, open_draft_pr

    body = build_pr_body(
        bug=f"{record.title}\n\n{record.description}",
        locations=locations,
        baseline=baseline_run,
        candidate=candidate_run,
        impact=impact_report,
        context_pack=context_pack,
        risks=[],
        limitations=limitations,
    )

    title = request.title or f"[BugLens Fix Candidate] {record.title}"

    configured_target = os.getenv("GITHUB_DEFAULT_REPO", "").strip()
    requested_target = (request.target_repo or "").strip()
    if requested_target and requested_target.rstrip("/") != configured_target.rstrip("/"):
        raise BugLensError(
            ErrorCode.VALIDATION_ERROR,
            "The requested target differs from the configured GitHub repository.",
            details=[{"field": "target_repo", "issue": "must match GITHUB_DEFAULT_REPO"}],
        )
    target_repo = configured_target
    if not target_repo:
        raise BugLensError(
            ErrorCode.CONFLICT,
            "No target GitHub repository is configured; no pull request was created.",
            details=[
                {"field": "target_repo", "issue": "configure an authorized GitHub repository"}
            ],
        )
    if not os.getenv("GITHUB_TOKEN", "").strip():
        raise BugLensError(
            ErrorCode.CONFLICT,
            "GitHub credentials are not configured; no pull request was created.",
            details=[
                {"field": "GITHUB_TOKEN", "issue": "configure a repository-scoped token in .env"}
            ],
        )
    candidate_patch = repository.get_candidate_patch(canonical)
    if not candidate_patch or not candidate_patch.get("diff"):
        raise BugLensError(
            ErrorCode.CONFLICT,
            "A candidate patch is required before creating a draft PR.",
        )

    import tempfile

    with tempfile.NamedTemporaryFile(
        "w", suffix=".diff", encoding="utf-8", delete=False
    ) as patch_file:
        patch_file.write(candidate_patch["diff"])
        patch_path = patch_file.name
    try:
        pr_result = open_draft_pr(
            target_repo=target_repo,
            branch=f"buglens/fix-{canonical[:8]}",
            title=title,
            body=body,
            patch_path=patch_path,
        )
        if not pr_result.pr_url or not pr_result.pr_number:
            raise RuntimeError("GitHub CLI did not return a created pull request URL.")
        return DraftPRResponse(
            investigation_id=canonical,
            pr_url=pr_result.pr_url,
            pr_number=pr_result.pr_number,
            draft=True,
            merged=False,
            body=body,
        )
    except Exception as exc:
        logger.exception("Draft PR creation failed for investigation %s", canonical)
        raise BugLensError(
            ErrorCode.UPSTREAM_ERROR,
            f"Draft PR was not created: {type(exc).__name__}.",
        ) from exc
    finally:
        Path(patch_path).unlink(missing_ok=True)
