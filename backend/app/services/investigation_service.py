"""Investigation lifecycle: create, plan, persist and report."""

from __future__ import annotations

from datetime import UTC, datetime
import json
import logging
import os
from pathlib import Path
import shutil
import subprocess
import threading
import time
from uuid import UUID, uuid4

from ai.llm.fallback import get_fallback_planner
from ai.workflows import investigation_graph
from backend.app.core.config import get_settings
from backend.app.repositories.investigation_repository import (
    InvestigationRecord,
    InvestigationRepository,
)
from backend.app.services import evidence_service
from shared.api_contracts.models import (
    InvestigationCreateRequest,
    InvestigationStatusResponse,
    InvestigationSummary,
    ReportBugSummary,
    ReportResponse,
    RetrievalDiagnostics,
    InvestigationPlan,
    InvestigationStep,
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

# Wall-clock budget for one background run. A real LLM plan may take
# ``LLM_REQUEST_TIMEOUT_SECONDS`` per attempt (with ``LLM_MAX_RETRIES`` attempts),
# so this must clear the planner's own bound plus retrieval, graph generation and
# test execution. A run that exceeds it is marked FAILED rather than left
# spinning forever.
WORKFLOW_DEADLINE_SECONDS = 300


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


# The investigation lifecycle, owned by the backend. Order is the order they run in;
# the canvas renders these labels, and execution addresses stages by key so a renamed
# or reordered planner step can never shift work onto the wrong label.
STAGE_KEYS: tuple[str, ...] = (
    "submit",
    "retrieve",
    "localize",
    "plan",
    "graph",
    "tests",
    "report",
)
LIFECYCLE_STAGE_NAMES: dict[str, str] = {
    "submit": "Submit Bug",
    "retrieve": "Retrieve History",
    "localize": "Localize Code",
    "plan": "Plan Hypotheses",
    "graph": "Code Graph",
    "tests": "Run Tests",
    "report": "Evidence Report",
}


def _seed_lifecycle_steps(created_at: datetime) -> list[InvestigationStep]:
    """The seven real stages, with ``submit`` already done.

    The backend owns lifecycle naming — ``ai/`` must stay free of HTTP concerns, and
    the planner's own steps are a template for hypotheses, not a progress bar.
    """

    steps = [
        InvestigationStep(
            key=key, name=LIFECYCLE_STAGE_NAMES[key], status=StepStatus.PENDING
        )
        for key in STAGE_KEYS
    ]
    steps[0].status = StepStatus.DONE
    steps[0].started_at = created_at
    steps[0].finished_at = created_at
    steps[0].summary = "Created via POST /investigations (201)."
    return steps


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

    # Seed the lifecycle stages (deterministic, no LLM call) plus the offline
    # template's facts/unknowns. The real planning runs ONCE in the background
    # thread — planning here as well would double the LLM cost. Steps are seeded by
    # the backend so the canvas shows real stage names from the first poll.
    seed = investigation_graph.heuristic_plan(request)
    seed.steps = _seed_lifecycle_steps(now)
    repository.save_plan(investigation_id, seed)

    return InvestigationSummary(
        id=record.id,
        status=InvestigationStatus(record.status),
        verification_status=None,
        repo_url=record.repo_url,
        commit_sha=record.commit_sha,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _set_stage(
    repository: InvestigationRepository,
    investigation_id: str,
    plan: InvestigationPlan,
    key: str,
    status: StepStatus,
    *,
    summary: str | None = None,
    error: str | None = None,
) -> None:
    """Move one lifecycle stage, addressed by *key*.

    Addressing by key (never by position) is what stops execution progress from
    landing on the wrong label; the steps are the backend's own, so a stage is
    always present.
    """

    now = datetime.now(UTC)
    index = STAGE_KEYS.index(key)
    if index >= len(plan.steps):
        return
    step = plan.steps[index]
    if status is StepStatus.RUNNING:
        step.started_at = now
    else:
        step.finished_at = now
    step.status = status
    if summary is not None:
        step.summary = summary
    step.error = error
    repository.update_progress(investigation_id, InvestigationStatus.RUNNING.value, plan)


def _short(text: str, limit: int = 160) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _retrieve_summary(matches: list, diagnostics: RetrievalDiagnostics | None) -> str:
    if not matches:
        return "No historical matches found."
    backend = f" · {diagnostics.reranker}" if diagnostics is not None and diagnostics.reranker else ""
    return f"{len(matches)} historical matches · top score {matches[0].score:.2f}{backend}"


def _localize_summary(locations: list) -> str:
    if not locations:
        return "No code locations matched."
    files = {location.file_path for location in locations}
    return f"{len(locations)} code locations across {len(files)} files"


def _graph_summary(investigation_id: str) -> str:
    meta = graphify_meta(investigation_id)
    if not meta.available:
        return "Graph generation produced no artifact."
    rendered_by = "Graphify-Labs" if meta.origin == "graphify-labs" else f"{meta.origin} renderer"
    return (
        f"{meta.files} files · {meta.symbols} symbols · {meta.edges} edges · {rendered_by}"
    )


def _plan_summary(plan: InvestigationPlan) -> str:
    calls = list(plan.llm_calls)
    last = calls[-1] if calls else None
    if plan.source == "llm" and last is not None and last.succeeded:
        return f"source=llm · {last.model} · {last.latency_ms / 1000:.1f}s"
    reason = (last.error if last is not None and last.error else "no LLM call recorded")
    return f"deterministic template · {_short(reason, 120)}"


def _tests_summary(test_runs: list[TestRun], skip_reason: str | None) -> str:
    if not test_runs:
        return skip_reason or "No test run was recorded."
    run = test_runs[0]
    exit_code = "" if run.exit_code is None else f" · exit {run.exit_code}"
    return f"{run.command} · {run.outcome.value}{exit_code}"


def _report_summary(plan: InvestigationPlan) -> str:
    return (
        f"{len(plan.facts)} facts · {len(plan.hypotheses)} hypotheses · "
        f"{len(plan.unknowns)} unknowns"
    )


def run_investigation_background(investigation_id: str, request: InvestigationCreateRequest,
                                 repository: InvestigationRepository) -> None:
    """Execute demo workflow and persist each real stage transition."""
    plan = repository.get_plan(investigation_id)
    if plan is None or not plan.steps:
        plan = investigation_graph.heuristic_plan(request)
    limitations: list[str] = list(REPORT_LIMITATIONS)

    # Watchdog: if the workflow is still RUNNING after the deadline, mark it
    # FAILED so the UI stops polling and the user sees an honest failure instead
    # of a permanent "running" spinner.
    def _watchdog() -> None:
        try:
            time.sleep(WORKFLOW_DEADLINE_SECONDS)
            rec = repository.get(investigation_id)
            if rec is not None and rec.status == InvestigationStatus.RUNNING.value:
                p = repository.get_plan(investigation_id) or plan
                for step in p.steps:
                    if step.status is StepStatus.RUNNING:
                        step.status = StepStatus.FAILED
                        step.finished_at = datetime.now(UTC)
                        step.error = "Stage timed out; see server logs."
                repository.save_limitations(
                    investigation_id,
                    limitations
                    + [f"The investigation timed out after {WORKFLOW_DEADLINE_SECONDS}s."],
                )
                repository.update_progress(investigation_id, InvestigationStatus.FAILED.value, p)
                logger.warning("Investigation %s timed out and was marked FAILED.", investigation_id)
        except Exception:
            logger.exception("Watchdog failed for %s", investigation_id)

    threading.Thread(target=_watchdog, daemon=True).start()

    try:
        _set_stage(repository, investigation_id, plan, "retrieve", StepStatus.RUNNING)
        matches, diagnostics = evidence_service.retrieve_evidence(request)
        repository.save_history_matches(investigation_id, matches)
        repository.save_retrieval_diagnostics(investigation_id, diagnostics)
        _set_stage(repository, investigation_id, plan, "retrieve", StepStatus.DONE,
                   summary=_retrieve_summary(matches, diagnostics))

        _set_stage(repository, investigation_id, plan, "localize", StepStatus.RUNNING)
        locations = _localize_sample_repo(request, matches)
        repository.save_code_locations(investigation_id, locations)
        _set_stage(repository, investigation_id, plan, "localize", StepStatus.DONE,
                   summary=_localize_summary(locations))

        _set_stage(repository, investigation_id, plan, "plan", StepStatus.RUNNING)
        planner = get_fallback_planner(get_settings())
        plan = investigation_graph.run_investigation(request, history_matches=matches,
            code_locations=locations, planner=planner)
        # retain lifecycle steps alongside planner facts/hypotheses
        lifecycle = repository.get_plan(investigation_id)
        if lifecycle:
            plan.steps = lifecycle.steps
        _set_stage(repository, investigation_id, plan, "plan", StepStatus.DONE,
                   summary=_plan_summary(plan))

        _set_stage(repository, investigation_id, plan, "graph", StepStatus.RUNNING)
        try:
            _generate_graph(investigation_id, locations, request.title)
            graph_reason = _graph_origin_reason(_GRAPH_ROOT / investigation_id)
            if graph_reason is not None:
                limitations.append(f"graphify: {graph_reason}")
            _set_stage(repository, investigation_id, plan, "graph", StepStatus.DONE,
                       summary=_graph_summary(investigation_id))
        except Exception as exc:  # graph failures must not fail the investigation
            reason = f"unavailable ({str(exc)[:300]})"
            limitations.append(f"graphify: {reason}")
            _set_stage(repository, investigation_id, plan, "graph", StepStatus.SKIPPED,
                       summary=f"Graph unavailable: {_short(str(exc))}", error="Graph unavailable")

        _set_stage(repository, investigation_id, plan, "tests", StepStatus.RUNNING)
        test_runs: list[TestRun] = []
        skip_reason: str | None = None
        repo_root = os.getenv("SAMPLE_REPO_PATH", "").strip()
        if repo_root and Path(repo_root).is_dir():
            try:
                from code_intelligence.test_runner.runner import run_tests
                test_runs = [run_tests(repo_root, "pytest tests/test_blueprints.py -q", request.commit_sha or "")]
            except Exception as exc:
                now = datetime.now(UTC)
                test_runs = [TestRun(command="pytest tests/test_blueprints.py -q", commit_sha=request.commit_sha or "",
                    outcome=TestOutcome.INCONCLUSIVE, error=str(exc)[:500], started_at=now, finished_at=now)]
                limitations.append("Test execution was inconclusive because the runner failed.")
        else:
            skip_reason = "Skipped: SAMPLE_REPO_PATH is unset or unavailable."
            limitations.append("Test execution was skipped because SAMPLE_REPO_PATH is unset or unavailable.")
        repository.save_test_runs(investigation_id, test_runs)
        _set_stage(repository, investigation_id, plan, "tests",
                   StepStatus.DONE if test_runs else StepStatus.SKIPPED,
                   summary=_tests_summary(test_runs, skip_reason),
                   error=None if test_runs else skip_reason)

        _set_stage(repository, investigation_id, plan, "report", StepStatus.RUNNING)
        repository.save_plan(investigation_id, plan)
        repository.save_limitations(investigation_id, limitations)
        _set_stage(repository, investigation_id, plan, "report", StepStatus.DONE,
                   summary=_report_summary(plan))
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
            repository.save_limitations(investigation_id, limitations + ["The investigation workflow encountered an internal error."])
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


_GRAPH_SOURCE_FILE = "graphify-source.json"


def _export_real_graphify(repo_root: str, output_dir: Path):
    """Seam for tests: invoke the real Graphify-Labs CLI, never raising here."""
    from code_intelligence.graph.graphify_adapter import export_graphify_artifacts

    return export_graphify_artifacts(repo_root, output_dir)


def _render_builtin_graph(
    target_dir: Path, artifact: Path, root: str, locations: list, title: str
) -> None:
    """Fallback renderer, used only when the real Graphify page is unavailable."""

    from code_intelligence.graph.builder import build_repo_graph

    from backend.app.services.graphify_render import (
        graph_stats,
        render_graphify_html,
        truncate_graph,
    )

    graph = truncate_graph(build_repo_graph(root), 2000)
    artifact.write_text(
        render_graphify_html(graph, list(locations or []), title or "Code graph"),
        encoding="utf-8",
    )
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
    (target_dir / "graph.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _try_real_graphify(repo_root: str, target_dir: Path) -> str | None:
    """Copy the real Graphify artifacts into ``target_dir``.

    Returns ``None`` on success, or a one-line reason the caller must not hide.
    """

    try:
        result = _export_real_graphify(repo_root, target_dir)
    except Exception as exc:  # noqa: BLE001 - a graph must never abort an investigation
        logger.exception("Graphify adapter raised for %s", repo_root)
        return f"{type(exc).__name__}: {exc}"

    if not result.success:
        return result.error or "graphify produced no artifacts"

    html = Path(result.html_path or "")
    if not html.is_file():
        return f"graphify reported success but {html} is missing"

    shutil.copyfile(html, target_dir / "graphify.html")
    report = Path(result.report_path) if result.report_path else None
    if report is not None and report.is_file():
        shutil.copyfile(report, target_dir / "GRAPH_REPORT.md")
    graph_json = Path(result.json_path) if result.json_path else None
    if graph_json is not None and graph_json.is_file():
        shutil.copyfile(graph_json, target_dir / "graph.json")
    return None


def _write_graph_source(target_dir: Path, origin: str, note: str | None) -> None:
    payload = {"origin": origin, "note": note}
    (target_dir / _GRAPH_SOURCE_FILE).write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )


def _graph_source(target_dir: Path) -> dict:
    """Which renderer produced the page in ``target_dir``, and any caveat."""

    path = target_dir / _GRAPH_SOURCE_FILE
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = None
        if isinstance(data, dict) and data.get("origin"):
            return data

    # Artifacts written before graphify-source.json existed: infer from the shape.
    graph_json = target_dir / "graph.json"
    if graph_json.is_file():
        try:
            data = json.loads(graph_json.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        return {"origin": "buglens" if "stats" in data else "graphify-labs", "note": None}
    return {"origin": "unknown", "note": None}


def _graph_origin_reason(target_dir: Path) -> str | None:
    """Why the page is *not* Graphify's, when it is not. ``None`` when it is."""

    source = _graph_source(target_dir)
    if source.get("origin") != "buglens":
        return None
    return (
        "Graphify-Labs could not render this repository "
        f"({source.get('note')}); the built-in renderer was used instead."
    )


def _generate_graph(
    investigation_id: str, locations: list, title: str, repo_root: str | None = None
) -> Path:
    """Write ``graphify.html`` for an investigation.

    The real Graphify-Labs page is preferred. If Graphify is unavailable or fails,
    the built-in renderer is used and the reason is recorded in
    ``graphify-source.json`` so the report can say which page it is showing —
    a page must never be presented as Graphify output when it is not.
    """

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

        reason = _try_real_graphify(root, target_dir)
        if reason is None:
            _write_graph_source(target_dir, "graphify-labs", None)
            logger.info("Investigation %s graph rendered by Graphify-Labs.", investigation_id)
            return artifact

        logger.warning(
            "Graphify-Labs unavailable for %s (%s); using built-in renderer.",
            investigation_id,
            reason,
        )
        _render_builtin_graph(target_dir, artifact, root, locations, title)
        _write_graph_source(target_dir, "buglens", reason)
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
    except TimeoutError as exc:
        _record_graph_failure(repository, investigation_id, "generation timed out")
        raise BugLensError(ErrorCode.SANDBOX_ERROR, "Graph generation timed out.") from exc
    except Exception as exc:
        _record_graph_failure(repository, investigation_id, str(exc)[:300])
        raise BugLensError(ErrorCode.SANDBOX_ERROR, "Graph is unavailable.") from exc

    # Degraded but working: the page shown is the built-in renderer's, not Graphify's.
    reason = _graph_origin_reason(artifact.parent)
    if reason is not None:
        _record_graph_failure(repository, investigation_id, reason)
    return artifact


def graphify_meta(investigation_id: str):
    from shared.api_contracts.models import GraphifyMetaResponse

    canonical = parse_investigation_id(investigation_id)
    target_dir = (_GRAPH_ROOT / canonical).resolve()
    target = target_dir / "graphify.html"
    if not target.is_file():
        return GraphifyMetaResponse(available=False)

    source = _graph_source(target_dir)
    meta = GraphifyMetaResponse(
        available=True, origin=str(source.get("origin") or "unknown")
    )

    graph_json = target_dir / "graph.json"
    if not graph_json.is_file():
        return meta
    try:
        data = json.loads(graph_json.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return meta

    stats = data.get("stats") or {}
    if stats:
        # Built-in renderer artifact: it records its own counts.
        meta.files = int(stats.get("files", 0))
        meta.symbols = int(stats.get("symbols", 0))
        meta.edges = int(stats.get("edges", 0))
        meta.invalid_files = int(stats.get("invalid_files", 0))
        meta.truncated = bool(data.get("truncated", False))
        meta.dropped_symbols = int(data.get("dropped_symbols", 0))
        meta.dropped_files = int(data.get("dropped_files", 0))
        meta.schema_version = data.get("schema") or "buglens.repo-graph.v1"
        return meta

    # Graphify-Labs artifact: `nodes`/`links`, files counted from `source_file`.
    nodes = [node for node in (data.get("nodes") or []) if isinstance(node, dict)]
    links = data.get("links")
    if links is None:
        links = data.get("edges") or []
    meta.files = len(
        {node.get("source_file") for node in nodes if node.get("source_file")}
    )
    meta.symbols = len(nodes)
    meta.edges = len(links)
    meta.schema_version = data.get("schema") or "graphify-labs"
    return meta


def graphify_report(investigation_id: str, repository: InvestigationRepository) -> str | None:
    """Graphify-Labs' own `GRAPH_REPORT.md` for an investigation, if it exists.

    ``None`` when no report was written — which is the case for investigations whose
    page came from the built-in renderer — so callers can say so instead of showing
    an empty panel and letting the reader wonder.
    """

    canonical = parse_investigation_id(investigation_id)
    _require_record(canonical, repository)
    path = (_GRAPH_ROOT / canonical / "GRAPH_REPORT.md").resolve()
    if not path.is_relative_to(_GRAPH_ROOT):
        raise BugLensError(ErrorCode.VALIDATION_ERROR, "Invalid investigation id.")
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8")


def _record_graph_failure(repository: InvestigationRepository, investigation_id: str, reason: str) -> None:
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
        )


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

    limitations = list(REPORT_LIMITATIONS)
    limitations.extend(retrieval_limitations(diagnostics, len(matches)))
    if code_locations:
        limitations = [item for item in limitations if "code localization" not in item.lower()]
    if not test_runs:
        limitations.append("Test execution was not performed; no test runs were recorded.")
    # Reasons recorded while the run executed (a graph that could not be rendered by
    # Graphify, a watchdog timeout) must reach the report: a limitation the reader
    # cannot see is indistinguishable from one that never happened.
    for item in repository.get_limitations(investigation_id) or []:
        if item not in limitations:
            limitations.append(item)
    return ReportResponse(
        investigation_id=record.id,
        bug=ReportBugSummary(title=record.title, description=record.description),
        commit_sha=record.commit_sha,
        test_outcome=(TestOutcome.FAILED if any(r.outcome is TestOutcome.FAILED for r in test_runs)
                      else TestOutcome.PASSED if test_runs and all(r.outcome is TestOutcome.PASSED for r in test_runs)
                      else TestOutcome.INCONCLUSIVE if any(r.outcome is TestOutcome.INCONCLUSIVE for r in test_runs)
                      else TestOutcome.NOT_RUN),
        verification_status=record.verification_status or VerificationStatus.NEEDS_REVIEW,
        review_decision=ReviewDecision.PENDING,
        facts=plan.facts if plan else [],
        hypotheses=plan.hypotheses if plan else [],
        unknowns=plan.unknowns if plan else [],
        history_matches=matches,
        code_locations=repository.get_code_locations(investigation_id),
        test_runs=test_runs,
        limitations=limitations,
        retrieval=diagnostics,
        llm_calls=plan.llm_calls if plan else [],
        generated_at=datetime.now(UTC),
    )
