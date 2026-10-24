"""Stage 1 platform services: repositories, Developer Confluence and risk.

Everything here is additive to the existing investigation pipeline. Repository
clones live under ``REPOSITORY_WORKSPACE_PATH`` (a named Docker volume), and
only public GitHub repositories are supported: the clone runs without
credentials so a private repository fails loudly instead of leaking a token.
"""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from backend.app.core.database import connection
from backend.app.repositories.investigation_repository import InvestigationRepository
from backend.app.services import investigation_service
from code_intelligence.graph.builder import build_repo_graph
from code_intelligence.graph.graphify_to_db import ingest_graphify_from_file
from shared.api_contracts.models import (
    DocumentationGenerateRequest,
    DocumentationPageResponse,
    ReportResponse,
    RepositoryCreateRequest,
    RepositoryResponse,
    RiskAnalysisResponse,
    RiskAnalyzeRequest,
    RiskEvidence,
    RiskModule,
    RiskRecommendation,
)
from shared.errors import BugLensError, ErrorCode

_LEGACY_PROJECT_ID = "00000000-0000-0000-0000-000000000001"
_UNRESOLVED_SQL = (
    "upper(COALESCE(metadata->>'resolution','')) IN ('WONTFIX','INVALID','INCOMPLETE') "
    "OR COALESCE(verification_status,'') IN ('Open','In Progress')"
)
_MAX_ERROR = 800


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _legacy_project_id() -> str:
    return _LEGACY_PROJECT_ID


def workspace_root() -> Path:
    root = Path(os.getenv("REPOSITORY_WORKSPACE_PATH", "/app/data/repositories"))
    root.mkdir(parents=True, exist_ok=True)
    return root.resolve()


def _repo_name_from_url(url: str) -> str:
    cleaned = url.rstrip("/").removesuffix(".git")
    return cleaned.rsplit("/", 1)[-1] or "repository"


def _repo_row(row: tuple) -> RepositoryResponse:
    return RepositoryResponse(
        id=row[0],
        project_id=row[1],
        name=row[2],
        url=row[3],
        branch=row[4],
        status=row[5],
        commit_sha=row[6],
        files_indexed=row[7] or 0,
        symbols_indexed=row[8] or 0,
        edges_indexed=row[9] or 0,
        last_error=row[10],
        indexed_at=row[11],
        created_at=row[12],
        updated_at=row[13],
    )


_REPO_COLUMNS = """id::text, project_id::text, name, url, branch, status, commit_sha,
                   files_indexed, symbols_indexed, edges_indexed, last_error,
                   indexed_at, created_at, updated_at"""


def _run_git(args: list[str], *, cwd: str | None = None, timeout: int = 300) -> str:
    env = os.environ.copy()
    # Never prompt for credentials: private repositories fail with a clear
    # error instead of hanging or leaking an interactive password prompt.
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_ASKPASS"] = "echo"
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"git {args[0]} timed out after {timeout}s") from exc
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip().splitlines()
        message = detail[-1] if detail else f"git {args[0]} failed"
        raise RuntimeError(message[-_MAX_ERROR:])
    return result.stdout.strip()


def _set_repo_state(repo_id: str, **fields: object) -> None:
    if not fields:
        return
    columns = ", ".join(f"{name}=%s" for name in fields)
    values = list(fields.values()) + [repo_id]
    with connection() as conn:
        conn.execute(
            f"UPDATE repositories SET {columns}, updated_at=now() WHERE id=%s",
            values,
        )
        conn.commit()


# ---------------------------------------------------------------------------
# Repository registry + indexing
# ---------------------------------------------------------------------------


def list_repositories(project_id: str | None = None) -> list[RepositoryResponse]:
    project_id = project_id or _legacy_project_id()
    with connection() as conn:
        rows = conn.execute(
            f"SELECT {_REPO_COLUMNS} FROM repositories WHERE project_id=%s "
            "ORDER BY created_at DESC",
            (project_id,),
        ).fetchall()
    return [_repo_row(row) for row in rows]


def get_repository(repo_id: str) -> RepositoryResponse:
    try:
        canonical = str(UUID(repo_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise BugLensError(ErrorCode.NOT_FOUND, "Repository not found.") from exc
    with connection() as conn:
        row = conn.execute(
            f"SELECT {_REPO_COLUMNS} FROM repositories WHERE id=%s", (canonical,)
        ).fetchone()
    if row is None:
        raise BugLensError(ErrorCode.NOT_FOUND, "Repository not found.")
    return _repo_row(row)


def register_repository(
    request: RepositoryCreateRequest, project_id: str | None = None
) -> RepositoryResponse:
    project_id = project_id or request.project_id or _legacy_project_id()
    name = (request.name or _repo_name_from_url(request.url)).strip()[:120]
    with connection() as conn:
        row = conn.execute(
            f"""
            INSERT INTO repositories (project_id, name, url, branch, status)
            VALUES (%s, %s, %s, %s, 'REGISTERED')
            ON CONFLICT (project_id, url, branch)
            DO UPDATE SET name=EXCLUDED.name, updated_at=now()
            RETURNING {_REPO_COLUMNS}
            """,
            (project_id, name, request.url, request.branch),
        ).fetchone()
        conn.commit()
    assert row is not None
    return _repo_row(row)


def index_repository(repo_id: str) -> RepositoryResponse:
    """Clone/fetch a public GitHub repo and index it into the code graph."""
    repo = get_repository(repo_id)
    workspace = workspace_root() / repo.id
    try:
        _set_repo_state(repo.id, status="CLONING", last_error=None)
        if (workspace / ".git").is_dir():
            _run_git(["fetch", "--depth", "1", "origin", repo.branch], cwd=str(workspace))
            _run_git(["checkout", "-B", repo.branch, f"origin/{repo.branch}"], cwd=str(workspace))
        else:
            if workspace.exists():
                import shutil

                shutil.rmtree(workspace, ignore_errors=True)
            _run_git(
                ["clone", "--depth", "1", "--branch", repo.branch, repo.url, str(workspace)]
            )
        commit_sha = _run_git(["rev-parse", "HEAD"], cwd=str(workspace))

        _set_repo_state(repo.id, status="INDEXING", commit_sha=commit_sha)
        graph = build_repo_graph(workspace, allow_external_root=True)
        meta_path = workspace.parent / f"{repo.id}.graph.json"
        payload = {
            "schema": "buglens.repo-graph.v1",
            "nodes": [
                {
                    "id": i,
                    "kind": node.kind,
                    "file_path": node.file_path,
                    "symbol": node.symbol,
                    "start_line": node.start_line,
                    "end_line": node.end_line,
                }
                for i, node in enumerate(graph.nodes)
            ],
            "edges": [
                {"id": k, "kind": edge.kind, "src": edge.src, "dst": edge.dst}
                for k, edge in enumerate(graph.edges)
            ],
            "stats": {
                "files": sum(1 for node in graph.nodes if node.kind == "file"),
                "symbols": sum(1 for node in graph.nodes if node.kind != "file"),
                "edges": len(graph.edges),
                "invalid_files": graph.skipped_files,
            },
            "truncated": graph.truncated,
            "dropped_symbols": graph.dropped_symbols,
            "dropped_files": graph.dropped_files,
        }
        meta_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

        with connection() as conn:
            ingest_graphify_from_file(
                repo=repo.id,
                json_path=meta_path,
                graph_version=commit_sha,
                conn=conn,
            )
            conn.commit()

        stats = payload["stats"]
        _set_repo_state(
            repo.id,
            status="READY",
            files_indexed=stats["files"],
            symbols_indexed=stats["symbols"],
            edges_indexed=stats["edges"],
            indexed_at=datetime.now(UTC),
            last_error=None,
        )
    except Exception as exc:  # noqa: BLE001 - persist the failure for the UI
        _set_repo_state(repo.id, status="FAILED", last_error=str(exc)[:_MAX_ERROR])
    return get_repository(repo.id)


# ---------------------------------------------------------------------------
# Developer Confluence
# ---------------------------------------------------------------------------


def _md_cell(value: object) -> str:
    return str(value if value is not None else "—").replace("|", "\\|").replace("\n", " ")


def _slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return (slug or "document")[:80]


def render_documentation(report: ReportResponse, title: str | None = None) -> str:
    """Deterministic Markdown from persisted investigation evidence only."""
    bug = report.bug
    doc_title = title or bug.title
    lines: list[str] = [
        f"# {doc_title}",
        "",
        f"> Generated by BugLens from investigation `{report.investigation_id}`. "
        "The evidence below is what the platform actually retrieved; it is not "
        "an independent root-cause proof.",
        "",
        "## Summary",
        "",
        f"- **Investigation status:** {report.test_outcome.value} test outcome, "
        f"{report.verification_status.value} verification, {report.review_decision.value} review",
        f"- **Severity:** {bug.severity or 'not supplied'}",
        f"- **Affected service:** {bug.affected_service or 'not supplied'}",
        f"- **Environment:** {bug.environment or 'not supplied'}",
        f"- **Repository revision:** `{report.commit_sha or 'not recorded'}`",
        "",
        "## Bug report",
        "",
        f"**Description:** {bug.description}",
        "",
    ]
    if bug.expected_behavior:
        lines += [f"**Expected:** {bug.expected_behavior}", ""]
    if bug.actual_behavior:
        lines += [f"**Actual:** {bug.actual_behavior}", ""]
    if bug.repro_steps:
        lines += ["**Reproduction steps:**", "", "```", bug.repro_steps, "```", ""]
    if bug.stack_trace:
        lines += ["**Stack trace:**", "", "```", bug.stack_trace, "```", ""]

    lines += ["## Historical evidence", ""]
    if report.history_matches:
        lines += ["| Source | Title | Score | Reference |", "|---|---|---:|---|"]
        for match in report.history_matches[:20]:
            lines.append(
                f"| {_md_cell(match.source_type.value)} | {_md_cell(match.title)} | "
                f"{match.score:.3f} | {_md_cell(match.source_url or match.record_id)} |"
            )
        lines.append("")
    else:
        lines += ["No historical evidence was retrieved for this report.", ""]

    lines += ["## Code locations", ""]
    if report.code_locations:
        lines += ["| File | Symbol | Lines | Reason |", "|---|---|---|---|"]
        for loc in report.code_locations:
            lines.append(
                f"| `{_md_cell(loc.file_path)}` | {_md_cell(loc.symbol)} | "
                f"{loc.start_line or '—'}-{loc.end_line or '—'} | {_md_cell(loc.reason)} |"
            )
        lines.append("")
    else:
        lines += ["No code locations were identified.", ""]

    graph_status = (
        report.context_pack.code_context.graph_status if report.context_pack else "NOT_CONFIGURED"
    )
    lines += ["## Code graph", "", f"- Graph status: `{graph_status}`"]
    if report.context_pack:
        lines += [
            f"- Repository: {report.context_pack.code_context.repository_url or 'not recorded'}",
            f"- Revision: `{report.context_pack.code_context.revision or 'not recorded'}`",
            f"- Locations recorded: {len(report.context_pack.code_context.locations)}",
        ]
    lines.append("")

    lines += ["## Root-cause hypotheses", ""]
    if report.hypotheses:
        for hypothesis in report.hypotheses:
            lines.append(f"- **{hypothesis.status.value}** — {hypothesis.statement}")
        lines.append("")
    else:
        lines += ["No hypotheses were produced.", ""]

    lines += ["## Tests", ""]
    if report.test_runs:
        lines += ["| Command | Outcome | Passed | Failed | Commit |", "|---|---|---:|---:|---|"]
        for run in report.test_runs:
            lines.append(
                f"| `{_md_cell(run.command)}` | {run.outcome.value} | "
                f"{run.passed if run.passed is not None else '—'} | "
                f"{run.failed if run.failed is not None else '—'} | "
                f"`{_md_cell((run.commit_sha or '')[:12] or '—')}` |"
            )
        lines.append("")
    else:
        lines += ["No test runs were recorded.", ""]

    lines += ["## Limitations", ""]
    lines += [f"- {item}" for item in report.limitations] or ["- None reported."]
    lines.append("")

    if report.llm_calls:
        lines += ["## LLM telemetry", ""]
        for call in report.llm_calls:
            lines.append(
                f"- {call.provider} / {call.model}: {round(call.latency_ms)} ms, "
                f"success={call.succeeded}"
            )
        lines.append("")

    lines += [
        "## Provenance",
        "",
        f"- Report generated at: {report.generated_at.isoformat()}",
        f"- Investigation: `{report.investigation_id}`",
        f"- Verification policy: `{report.policy_version}`",
        "",
    ]
    return "\n".join(lines)


def generate_documentation(
    request: DocumentationGenerateRequest,
    repository: InvestigationRepository,
) -> DocumentationPageResponse:
    canonical = investigation_service.parse_investigation_id(request.investigation_id)
    report = investigation_service.get_investigation_report(canonical, repository)
    title = (request.title or report.bug.title).strip()[:200]
    body = render_documentation(report, title)
    slug = f"{_slugify(title)}-{canonical[:8]}"
    project_id = report.project_id or request.project_id or _legacy_project_id()
    generated_from = {
        "investigation_id": canonical,
        "test_outcome": report.test_outcome.value,
        "verification_status": report.verification_status.value,
        "review_decision": report.review_decision.value,
        "history_matches": len(report.history_matches),
        "code_locations": len(report.code_locations),
        "test_runs": len(report.test_runs),
    }
    with connection() as conn:
        row = conn.execute(
            """
            INSERT INTO documentation_pages
                (project_id, investigation_id, title, slug, body_markdown, status, generated_from)
            VALUES (%s, %s, %s, %s, %s, 'DRAFT', %s::jsonb)
            ON CONFLICT (project_id, slug) DO UPDATE SET
                title=EXCLUDED.title,
                body_markdown=EXCLUDED.body_markdown,
                generated_from=EXCLUDED.generated_from,
                updated_at=now()
            RETURNING id::text
            """,
            (project_id, canonical, title, slug, body, json.dumps(generated_from)),
        ).fetchone()
        conn.commit()
    assert row is not None
    return get_documentation(row[0])


_DOC_COLUMNS = """id::text, project_id::text, investigation_id::text, title, slug,
                  body_markdown, status, generated_from, created_at, updated_at, published_at"""


def _doc_row(row: tuple) -> DocumentationPageResponse:
    return DocumentationPageResponse(
        id=row[0],
        project_id=row[1],
        investigation_id=row[2],
        title=row[3],
        slug=row[4],
        body_markdown=row[5],
        status=row[6],
        generated_from=row[7] or {},
        created_at=row[8],
        updated_at=row[9],
        published_at=row[10],
    )


def list_documentation(project_id: str | None = None) -> list[DocumentationPageResponse]:
    project_id = project_id or _legacy_project_id()
    with connection() as conn:
        rows = conn.execute(
            f"SELECT {_DOC_COLUMNS} FROM documentation_pages WHERE project_id=%s "
            "ORDER BY created_at DESC",
            (project_id,),
        ).fetchall()
    return [_doc_row(row) for row in rows]


def get_documentation(doc_id: str) -> DocumentationPageResponse:
    try:
        canonical = str(UUID(doc_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise BugLensError(ErrorCode.NOT_FOUND, "Documentation page not found.") from exc
    with connection() as conn:
        row = conn.execute(
            f"SELECT {_DOC_COLUMNS} FROM documentation_pages WHERE id=%s", (canonical,)
        ).fetchone()
    if row is None:
        raise BugLensError(ErrorCode.NOT_FOUND, "Documentation page not found.")
    return _doc_row(row)


def set_documentation_status(doc_id: str, *, published: bool) -> DocumentationPageResponse:
    canonical = get_documentation(doc_id).id
    with connection() as conn:
        conn.execute(
            """
            UPDATE documentation_pages
            SET status=%s, published_at=CASE WHEN %s THEN now() ELSE NULL END, updated_at=now()
            WHERE id=%s
            """,
            ("PUBLISHED" if published else "DRAFT", published, canonical),
        )
        conn.commit()
    return get_documentation(canonical)


# ---------------------------------------------------------------------------
# Proactive release-risk analysis
# ---------------------------------------------------------------------------


def risk_level(score: int) -> str:
    if score >= 75:
        return "CRITICAL"
    if score >= 50:
        return "HIGH"
    if score >= 25:
        return "MEDIUM"
    return "LOW"


def _scaled_volume(total: int) -> int:
    if total <= 0:
        return 0
    return int(round(35 * math.log10(1 + total) / math.log10(1 + 50_000)))


def _analysis_response(row: tuple) -> RiskAnalysisResponse:
    return RiskAnalysisResponse(
        id=row[0],
        project_id=row[1],
        repository_id=row[2],
        scope=row[3],
        score=row[4],
        level=row[5],
        modules=row[6] or [],
        evidence=row[7] or [],
        recommendations=row[8] or [],
        inputs=row[9] or {},
        created_at=row[10],
    )


_RISK_COLUMNS = """id::text, project_id::text, repository_id::text, scope, score, level,
                   modules, evidence, recommendations, inputs, created_at"""


def analyze_risk(
    request: RiskAnalyzeRequest, project_id: str | None = None
) -> RiskAnalysisResponse:
    project_id = project_id or request.project_id or _legacy_project_id()
    repository_id = request.repository_id

    with connection() as conn:
        total, unresolved = conn.execute(
            f"""
            SELECT count(*), count(*) FILTER (WHERE {_UNRESOLVED_SQL})
            FROM indexed_documents
            WHERE indexing_status <> 'DELETED' AND project_id=%s
            """,
            (project_id,),
        ).fetchone()
        module_rows = conn.execute(
            f"""
            SELECT COALESCE(NULLIF(component, ''), 'unassigned') AS component,
                   count(*) AS defect_count,
                   count(*) FILTER (WHERE {_UNRESOLVED_SQL}) AS unresolved
            FROM indexed_documents
            WHERE indexing_status <> 'DELETED' AND project_id=%s
            GROUP BY 1
            ORDER BY defect_count DESC
            LIMIT 12
            """,
            (project_id,),
        ).fetchall()
        status_rows = conn.execute(
            "SELECT status, count(*) FROM investigations WHERE project_id=%s GROUP BY 1",
            (project_id,),
        ).fetchall()
        test_rows = conn.execute(
            """
            SELECT tr.outcome, count(*)
            FROM test_runs tr
            JOIN investigations i ON i.id = tr.investigation_id
            WHERE i.project_id=%s
            GROUP BY 1
            """,
            (project_id,),
        ).fetchall()
        if repository_id:
            node_count = conn.execute(
                "SELECT count(*) FROM code_nodes WHERE repo=%s", (repository_id,)
            ).fetchone()[0]
            edge_count = conn.execute(
                """
                SELECT count(*) FROM code_edges e
                JOIN code_nodes n ON n.id=e.src_id
                WHERE n.repo=%s
                """,
                (repository_id,),
            ).fetchone()[0]
        else:
            node_count = conn.execute("SELECT count(*) FROM code_nodes").fetchone()[0]
            edge_count = conn.execute("SELECT count(*) FROM code_edges").fetchone()[0]

    total = int(total or 0)
    unresolved = int(unresolved or 0)
    unresolved_ratio = (unresolved / total) if total else 0.0
    volume_score = _scaled_volume(total)
    unresolved_score = int(round(25 * unresolved_ratio))
    tests = {row[0]: int(row[1]) for row in test_rows}
    passed = tests.get("PASSED", 0)
    failed = tests.get("FAILED", 0)
    test_total = passed + failed
    test_score = int(round(20 * (failed / test_total))) if test_total else 0
    graph_score = int(round(10 * edge_count / (edge_count + 500))) if edge_count else 0
    score = min(100, volume_score + unresolved_score + test_score + graph_score)
    level = risk_level(score)

    max_count = module_rows[0][1] if module_rows else 1
    modules = [
        RiskModule(
            name=row[0],
            defect_count=int(row[1]),
            share=round(int(row[1]) / total, 4) if total else 0.0,
            unresolved=int(row[2] or 0),
            risk_score=min(100, int(round(100 * int(row[1]) / max(1, max_count)))),
        )
        for row in module_rows
    ]

    evidence = [
        RiskEvidence(
            signal="historical_defect_volume",
            value=f"{total} indexed documents",
            weight=volume_score,
            detail=(
                "Count of non-deleted Jira/Bugzilla/GitHub/synthetic documents "
                "in the project corpus."
            ),
        ),
        RiskEvidence(
            signal="unresolved_defect_ratio",
            value=f"{unresolved}/{total} ({unresolved_ratio:.0%})",
            weight=unresolved_score,
            detail="Documents without a FIXED/VERIFIED/DONE/RESOLVED/CLOSED resolution.",
        ),
        RiskEvidence(
            signal="test_failure_rate",
            value=f"{failed}/{test_total} recorded runs" if test_total else "no test runs recorded",
            weight=test_score,
            detail="Failed vs passed test runs attached to project investigations.",
        ),
        RiskEvidence(
            signal="code_graph_coverage",
            value=f"{node_count} nodes / {edge_count} edges",
            weight=graph_score,
            detail="Indexed repository graph size; larger graphs increase the impact surface.",
        ),
        RiskEvidence(
            signal="defect_recency",
            value="not available",
            weight=0,
            detail=(
                "Most historical rows do not carry source_modified_at, "
                "so recency is not scored."
            ),
        ),
        RiskEvidence(
            signal="investigation_status_mix",
            value=", ".join(f"{name}={count}" for name, count in sorted(status_rows)) or "none",
            weight=0,
            detail="Status mix of BugLens investigations (context, not a score driver).",
        ),
    ]

    recommendations: list[RiskRecommendation] = []
    if unresolved_ratio >= 0.4:
        recommendations.append(
            RiskRecommendation(
                action="Triage unresolved historical defects before release.",
                rationale=(
                    f"{unresolved_ratio:.0%} of indexed defects have no confirmed resolution."
                ),
            )
        )
    if test_total and failed / test_total >= 0.2:
        recommendations.append(
            RiskRecommendation(
                action="Block the release until failing investigations are resolved.",
                rationale=f"{failed}/{test_total} recorded test runs failed.",
            )
        )
    if modules:
        recommendations.append(
            RiskRecommendation(
                action=f"Add regression coverage for the top module: {modules[0].name}.",
                rationale=(
                    f"{modules[0].defect_count} historical defects are mapped to this component."
                ),
            )
        )
    if edge_count == 0:
        recommendations.append(
            RiskRecommendation(
                action="Connect and index a repository to enable code-level risk analysis.",
                rationale="No code graph edges are indexed for this scope.",
            )
        )
    if not recommendations:
        recommendations.append(
            RiskRecommendation(
                action="No dominant risk driver detected; keep monitoring.",
                rationale="The deterministic signals are below the configured thresholds.",
            )
        )

    inputs = {
        "total_documents": total,
        "unresolved_documents": unresolved,
        "test_runs": {"passed": passed, "failed": failed},
        "code_nodes": node_count,
        "code_edges": edge_count,
        "investigation_statuses": {name: count for name, count in status_rows},
        "formula": "volume(35) + unresolved(25) + test_failure(20) + graph(10), capped at 100",
    }

    with connection() as conn:
        row = conn.execute(
            f"""
            INSERT INTO risk_analyses
                (project_id, repository_id, scope, score, level, modules, evidence,
                 recommendations, inputs)
            VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb)
            RETURNING {_RISK_COLUMNS}
            """,
            (
                project_id,
                repository_id,
                "repository" if repository_id else "project",
                score,
                level,
                json.dumps([m.model_dump() for m in modules]),
                json.dumps([e.model_dump() for e in evidence]),
                json.dumps([r.model_dump() for r in recommendations]),
                json.dumps(inputs),
            ),
        ).fetchone()
        conn.commit()
    assert row is not None
    return _analysis_response(row)


def list_risk_analyses(project_id: str | None = None) -> list[RiskAnalysisResponse]:
    project_id = project_id or _legacy_project_id()
    with connection() as conn:
        rows = conn.execute(
            f"SELECT {_RISK_COLUMNS} FROM risk_analyses WHERE project_id=%s "
            "ORDER BY created_at DESC LIMIT 30",
            (project_id,),
        ).fetchall()
    return [_analysis_response(row) for row in rows]
