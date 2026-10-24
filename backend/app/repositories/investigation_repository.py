"""Storage for investigations: PostgreSQL by default, in-memory for tests/demos."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

try:
    import psycopg
except ImportError:  # optional `db` extra not installed (demo/test envs)
    psycopg = None  # type: ignore[no-redef]

from backend.app.auth.models import LEGACY_PROJECT_ID
from backend.app.core.database import connection
from shared.api_contracts.models import (
    CodeLocation,
    ContextPack,
    HistoryMatch,
    InvestigationPlan,
    RetrievalDiagnostics,
    TestRun,
)
from shared.errors import BugLensError, ErrorCode


def _db_errors() -> tuple[type[BaseException], ...]:
    """Driver error types for Postgres handlers.

    Empty when the optional driver is absent: ``connection()`` already raises
    ``BugLensError`` in that case, which must propagate (not be converted).
    """

    return (psycopg.Error,) if psycopg is not None else ()


@dataclass(slots=True)
class InvestigationRecord:
    """A persisted investigation joined with its bug report."""

    id: str
    status: str
    title: str
    description: str
    source: str
    created_at: datetime
    updated_at: datetime
    verification_status: str | None = None
    repro_steps: str | None = None
    stack_trace: str | None = None
    jira_key: str | None = None
    repo_url: str | None = None
    commit_sha: str | None = None
    project_id: str = LEGACY_PROJECT_ID
    severity: str | None = None
    expected_behavior: str | None = None
    actual_behavior: str | None = None
    affected_service: str | None = None
    environment: str | None = None
    time_range_start: datetime | None = None
    time_range_end: datetime | None = None


class InvestigationRepository:
    """Storage contract for investigations, plans and retrieved evidence."""

    def create(self, record: InvestigationRecord) -> None:
        raise NotImplementedError

    def get(self, investigation_id: str) -> InvestigationRecord | None:
        raise NotImplementedError

    def list_records(self, project_id: str | None = None) -> list[InvestigationRecord]:
        raise NotImplementedError

    def save_plan(self, investigation_id: str, plan: InvestigationPlan) -> None:
        raise NotImplementedError

    def get_plan(self, investigation_id: str) -> InvestigationPlan | None:
        raise NotImplementedError

    def save_history_matches(self, investigation_id: str, matches: list[HistoryMatch]) -> None:
        raise NotImplementedError

    def get_history_matches(self, investigation_id: str) -> list[HistoryMatch]:
        raise NotImplementedError

    def save_retrieval_diagnostics(
        self, investigation_id: str, diagnostics: RetrievalDiagnostics
    ) -> None:
        raise NotImplementedError

    def get_retrieval_diagnostics(self, investigation_id: str) -> RetrievalDiagnostics | None:
        raise NotImplementedError

    def update_progress(self, investigation_id: str, status: str, plan: InvestigationPlan) -> None:
        raise NotImplementedError

    def save_code_locations(self, investigation_id: str, locations: list[CodeLocation]) -> None:
        raise NotImplementedError

    def get_code_locations(self, investigation_id: str) -> list[CodeLocation]:
        raise NotImplementedError

    def save_test_runs(self, investigation_id: str, runs: list[TestRun]) -> None:
        raise NotImplementedError

    def get_test_runs(self, investigation_id: str) -> list[TestRun]:
        raise NotImplementedError

    def save_verification_status(
        self, investigation_id: str, status: str | None
    ) -> None:
        raise NotImplementedError

    def save_commit_sha(self, investigation_id: str, commit_sha: str) -> None:
        raise NotImplementedError

    def save_review_decision(
        self,
        investigation_id: str,
        decision: str,
        reviewer: str,
        notes: str,
        policy_version: str,
        reviewer_user_id: str | None = None,
    ) -> None:
        raise NotImplementedError

    def get_review_decision(self, investigation_id: str) -> dict | None:
        raise NotImplementedError

    def save_candidate_patch(
        self,
        investigation_id: str,
        diff: str,
        files_changed: list[str],
        agent_runtime: str,
    ) -> None:
        raise NotImplementedError

    def get_candidate_patch(self, investigation_id: str) -> dict | None:
        raise NotImplementedError

    def save_impact_analysis(self, investigation_id: str, impact: dict) -> None:
        raise NotImplementedError

    def get_impact_analysis(self, investigation_id: str) -> dict | None:
        raise NotImplementedError

    def save_limitations(self, investigation_id: str, limitations: list[str]) -> None:
        raise NotImplementedError

    def get_limitations(self, investigation_id: str) -> list[str]:
        raise NotImplementedError

    def save_context_pack(self, investigation_id: str, context_pack: ContextPack) -> None:
        raise NotImplementedError

    def get_context_pack(self, investigation_id: str) -> ContextPack | None:
        raise NotImplementedError


def _uuid_or_none(value: str | None) -> str | None:
    try:
        return str(uuid.UUID(value)) if value else None
    except (ValueError, AttributeError, TypeError):
        return None


class PostgresInvestigationRepository(InvestigationRepository):
    """PostgreSQL repository (schema: ``database/schema.sql``)."""

    def create(self, record: InvestigationRecord) -> None:
        with connection() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO investigations
                        (id, status, verification_status, repo_url, commit_sha, project_id)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        record.id,
                        record.status,
                        record.verification_status,
                        record.repo_url,
                        record.commit_sha,
                        record.project_id,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO bug_reports
                        (investigation_id, title, description, repro_steps, stack_trace,
                         source, jira_key, severity, expected_behavior, actual_behavior,
                         affected_service, environment, time_range_start, time_range_end)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        record.id,
                        record.title,
                        record.description,
                        record.repro_steps,
                        record.stack_trace,
                        record.source,
                        record.jira_key,
                        record.severity,
                        record.expected_behavior,
                        record.actual_behavior,
                        record.affected_service,
                        record.environment,
                        record.time_range_start,
                        record.time_range_end,
                    ),
                )
                conn.commit()
            except _db_errors() as exc:
                conn.rollback()
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not persist the investigation."
                ) from exc

    def get(self, investigation_id: str) -> InvestigationRecord | None:
        with connection() as conn:
            try:
                row = conn.execute(
                    """
                    SELECT i.id::text, i.status, i.verification_status, i.repo_url, i.commit_sha,
                           i.created_at, i.updated_at,
                           b.title, b.description, b.repro_steps, b.stack_trace, b.source,
                           b.jira_key, i.project_id::text,
                           b.severity, b.expected_behavior, b.actual_behavior,
                           b.affected_service, b.environment, b.time_range_start, b.time_range_end
                    FROM investigations i
                    JOIN bug_reports b ON b.investigation_id = i.id
                    WHERE i.id = %s
                    """,
                    (investigation_id,),
                ).fetchone()
            except _db_errors() as exc:
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not load the investigation."
                ) from exc
        if row is None:
            return None
        return InvestigationRecord(
            id=row[0],
            status=row[1],
            verification_status=row[2],
            repo_url=row[3],
            commit_sha=row[4],
            created_at=row[5],
            updated_at=row[6],
            title=row[7],
            description=row[8],
            repro_steps=row[9],
            stack_trace=row[10],
            source=row[11],
            jira_key=row[12],
            project_id=row[13],
            severity=row[14],
            expected_behavior=row[15],
            actual_behavior=row[16],
            affected_service=row[17],
            environment=row[18],
            time_range_start=row[19],
            time_range_end=row[20],
        )

    def list_records(self, project_id: str | None = None) -> list[InvestigationRecord]:
        with connection() as conn:
            try:
                rows = conn.execute(
                    """
                    SELECT i.id::text, i.status, i.verification_status, i.repo_url, i.commit_sha,
                           i.created_at, i.updated_at,
                           b.title, b.description, b.repro_steps, b.stack_trace, b.source,
                           b.jira_key, i.project_id::text,
                           b.severity, b.expected_behavior, b.actual_behavior,
                           b.affected_service, b.environment, b.time_range_start, b.time_range_end
                    FROM investigations i
                    JOIN bug_reports b ON b.investigation_id = i.id
                    WHERE (%s::uuid IS NULL OR i.project_id=%s::uuid)
                    ORDER BY i.created_at DESC
                    """,
                    (project_id, project_id),
                ).fetchall()
            except _db_errors() as exc:
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not list investigations."
                ) from exc
        return [
            InvestigationRecord(
                id=r[0], status=r[1], verification_status=r[2], repo_url=r[3],
                commit_sha=r[4], created_at=r[5], updated_at=r[6], title=r[7],
                description=r[8], repro_steps=r[9], stack_trace=r[10], source=r[11],
                jira_key=r[12],
                project_id=r[13],
                severity=r[14],
                expected_behavior=r[15],
                actual_behavior=r[16],
                affected_service=r[17],
                environment=r[18],
                time_range_start=r[19],
                time_range_end=r[20],
            )
            for r in rows
        ]

    def save_plan(self, investigation_id: str, plan: InvestigationPlan) -> None:
        with connection() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO investigation_plans
                        (investigation_id, facts, hypotheses, steps, unknowns, source, llm_calls)
                    VALUES (%s, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb, %s, %s::jsonb)
                    ON CONFLICT (investigation_id) DO UPDATE SET
                        facts=EXCLUDED.facts, hypotheses=EXCLUDED.hypotheses,
                        steps=EXCLUDED.steps, unknowns=EXCLUDED.unknowns,
                        source=EXCLUDED.source, llm_calls=EXCLUDED.llm_calls
                    """,
                    (
                        investigation_id,
                        json.dumps(plan.facts),
                        json.dumps([item.model_dump(mode="json") for item in plan.hypotheses]),
                        json.dumps([item.model_dump(mode="json") for item in plan.steps]),
                        json.dumps(plan.unknowns),
                        plan.source,
                        json.dumps([item.model_dump(mode="json") for item in plan.llm_calls]),
                    ),
                )
                conn.commit()
            except _db_errors() as exc:
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not save investigation plan."
                ) from exc

    def get_plan(self, investigation_id: str) -> InvestigationPlan | None:
        with connection() as conn:
            try:
                row = conn.execute(
                    """
                    SELECT facts, hypotheses, steps, unknowns, source, llm_calls
                    FROM investigation_plans WHERE investigation_id=%s
                    """,
                    (investigation_id,),
                ).fetchone()
            except _db_errors() as exc:
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not load investigation plan."
                ) from exc
        if row is None:
            return None
        try:
            return InvestigationPlan.model_validate({
                "facts": row[0], "hypotheses": row[1], "steps": row[2],
                "unknowns": row[3], "source": row[4], "llm_calls": row[5] or [],
            })
        except (ValueError, TypeError, json.JSONDecodeError):
            return None

    def save_history_matches(self, investigation_id: str, matches: list[HistoryMatch]) -> None:
        with connection() as conn:
            try:
                conn.execute(
                    "DELETE FROM investigation_history_matches WHERE investigation_id=%s",
                    (investigation_id,),
                )
                for match in matches:
                    conn.execute(
                        """
                        INSERT INTO investigation_history_matches
                            (investigation_id, record_id, title, source_url, source_type, score,
                             snippet, affected_files, external_id, space, component, section,
                             root_cause, resolution, source_modified_at, rerank_score, synthetic)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                        """,
                        (
                            investigation_id, match.record_id, match.title, match.source_url,
                            match.source_type.value, match.score, match.snippet,
                            json.dumps(match.affected_files), match.external_id, match.space,
                            match.component, match.section, match.root_cause, match.resolution,
                            match.source_modified_at, match.rerank_score, match.synthetic,
                        ),
                    )
                conn.commit()
            except _db_errors() as exc:
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not persist history matches."
                ) from exc

    def get_history_matches(self, investigation_id: str) -> list[HistoryMatch]:
        with connection() as conn:
            try:
                rows = conn.execute(
                    "SELECT record_id,title,source_url,source_type,score,snippet,"
                    "affected_files,external_id,space,component,section,root_cause,resolution,"
                    "source_modified_at,rerank_score,synthetic "
                    "FROM investigation_history_matches WHERE investigation_id=%s ORDER BY id",
                    (investigation_id,),
                ).fetchall()
            except _db_errors() as exc:
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not load history matches."
                ) from exc
        return [
            HistoryMatch(
                record_id=r[0], title=r[1], source_url=r[2], source_type=r[3], score=r[4],
                snippet=r[5],
                affected_files=(
                    json.loads(r[6]) if isinstance(r[6], str) else (r[6] or [])
                ),
                external_id=r[7], space=r[8], component=r[9], section=r[10],
                root_cause=r[11], resolution=r[12], source_modified_at=r[13],
                rerank_score=r[14], synthetic=r[15],
            )
            for r in rows
        ]

    def save_retrieval_diagnostics(
        self, investigation_id: str, diagnostics: RetrievalDiagnostics
    ) -> None:
        with connection() as conn:
            try:
                conn.execute(
                    "UPDATE investigation_plans SET retrieval=%s::jsonb WHERE investigation_id=%s",
                    (diagnostics.model_dump_json(), investigation_id),
                )
                conn.commit()
            except _db_errors() as exc:
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not save retrieval diagnostics."
                ) from exc

    def get_retrieval_diagnostics(self, investigation_id: str) -> RetrievalDiagnostics | None:
        with connection() as conn:
            try:
                row = conn.execute(
                    "SELECT retrieval FROM investigation_plans WHERE investigation_id=%s",
                    (investigation_id,),
                ).fetchone()
            except _db_errors() as exc:
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not load retrieval diagnostics."
                ) from exc
        if row is None or row[0] is None:
            return None
        try:
            data = json.loads(row[0]) if isinstance(row[0], str) else row[0]
            return RetrievalDiagnostics.model_validate(data)
        except ValueError:
            return None

    def update_progress(self, investigation_id: str, status: str, plan: InvestigationPlan) -> None:
        self.save_plan(investigation_id, plan)
        with connection() as conn:
            conn.execute(
                "UPDATE investigations SET status=%s WHERE id=%s",
                (status, investigation_id),
            )
            conn.commit()

    def save_code_locations(self, investigation_id: str, locations: list[CodeLocation]) -> None:
        with connection() as conn:
            conn.execute("DELETE FROM code_evidence WHERE investigation_id=%s", (investigation_id,))
            for item in locations:
                conn.execute(
                    "INSERT INTO code_evidence "
                    "(investigation_id,file_path,symbol,start_line,end_line,reason,commit_sha) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (investigation_id, item.file_path, item.symbol, item.start_line,
                     item.end_line, item.reason, ""),
                )
            conn.commit()

    def get_code_locations(self, investigation_id: str) -> list[CodeLocation]:
        with connection() as conn:
            rows = conn.execute(
                "SELECT file_path,symbol,start_line,end_line,reason FROM code_evidence "
                "WHERE investigation_id=%s ORDER BY id",
                (investigation_id,),
            ).fetchall()
        return [
            CodeLocation(file_path=r[0], symbol=r[1], start_line=r[2], end_line=r[3], reason=r[4])
            for r in rows
        ]

    def save_test_runs(self, investigation_id: str, runs: list[TestRun]) -> None:
        with connection() as conn:
            conn.execute("DELETE FROM test_runs WHERE investigation_id=%s", (investigation_id,))
            for run in runs:
                conn.execute(
                    "INSERT INTO test_runs "
                    "(investigation_id,command,commit_sha,outcome,exit_code,passed,failed,"
                    "skipped,duration_ms,stdout,stderr,error,started_at,finished_at) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    (investigation_id, run.command, run.commit_sha, run.outcome.value,
                     run.exit_code, run.passed, run.failed, run.skipped, run.duration_ms,
                     run.stdout, run.stderr, run.error, run.started_at, run.finished_at),
                )
            conn.commit()

    def get_test_runs(self, investigation_id: str) -> list[TestRun]:
        with connection() as conn:
            rows = conn.execute(
                "SELECT command,commit_sha,outcome,exit_code,passed,failed,skipped,duration_ms,"
                "stdout,stderr,error,started_at,finished_at FROM test_runs "
                "WHERE investigation_id=%s ORDER BY started_at NULLS LAST,id",
                (investigation_id,),
            ).fetchall()
        return [
            TestRun(command=r[0], commit_sha=r[1], outcome=r[2], exit_code=r[3], passed=r[4],
                    failed=r[5], skipped=r[6], duration_ms=r[7], stdout=r[8], stderr=r[9],
                    error=r[10], started_at=r[11], finished_at=r[12])
            for r in rows
        ]

    def save_verification_status(
        self, investigation_id: str, status: str | None
    ) -> None:
        with connection() as conn:
            conn.execute(
                "UPDATE investigations SET verification_status=%s WHERE id=%s",
                (status, investigation_id),
            )
            conn.commit()

    def save_commit_sha(self, investigation_id: str, commit_sha: str) -> None:
        with connection() as conn:
            conn.execute(
                "UPDATE investigations SET commit_sha=%s WHERE id=%s",
                (commit_sha, investigation_id),
            )
            conn.commit()

    def save_review_decision(
        self,
        investigation_id: str,
        decision: str,
        reviewer: str,
        notes: str,
        policy_version: str,
        reviewer_user_id: str | None = None,
    ) -> None:
        with connection() as conn:
            conn.execute(
                """
                INSERT INTO review_decisions
                    (investigation_id, decision, reviewer, comment, created_at, reviewer_user_id)
                VALUES (%s, %s, %s, %s, now(), %s)
                """,
                (investigation_id, decision, reviewer, notes, reviewer_user_id),
            )
            conn.commit()

    def get_review_decision(self, investigation_id: str) -> dict | None:
        with connection() as conn:
            row = conn.execute(
                """
                SELECT investigation_id, decision, reviewer, comment, created_at, reviewer_user_id
                FROM review_decisions
                WHERE investigation_id = %s
                ORDER BY created_at DESC LIMIT 1
                """,
                (investigation_id,),
            ).fetchone()
        if not row:
            return None
        return {
            "investigation_id": str(row[0]),
            "decision": row[1],
            "reviewer": row[2],
            "notes": row[3] or "",
            "policy_version": "v1",
            "decided_at": row[4],
            "reviewer_user_id": str(row[5]) if row[5] else None,
        }

    def save_candidate_patch(
        self,
        investigation_id: str,
        diff: str,
        files_changed: list[str],
        agent_runtime: str,
    ) -> None:
        with connection() as conn:
            conn.execute(
                """
                INSERT INTO candidate_patches
                    (investigation_id, diff, files_changed, agent_runtime, ran_tests)
                VALUES (%s, %s, %s::jsonb, %s, false)
                ON CONFLICT (investigation_id) DO UPDATE SET
                    diff=EXCLUDED.diff, files_changed=EXCLUDED.files_changed,
                    agent_runtime=EXCLUDED.agent_runtime, ran_tests=false,
                    updated_at=now()
                """,
                (investigation_id, diff, json.dumps(files_changed), agent_runtime),
            )
            conn.commit()

    def get_candidate_patch(self, investigation_id: str) -> dict | None:
        with connection() as conn:
            row = conn.execute(
                "SELECT diff,files_changed,agent_runtime,ran_tests "
                "FROM candidate_patches WHERE investigation_id=%s",
                (investigation_id,),
            ).fetchone()
        if row is None:
            return None
        files = json.loads(row[1]) if isinstance(row[1], str) else row[1]
        return {
            "investigation_id": investigation_id, "diff": row[0],
            "files_changed": files or [], "agent_runtime": row[2], "ran_tests": row[3],
        }

    def save_impact_analysis(self, investigation_id: str, impact: dict) -> None:
        with connection() as conn:
            conn.execute(
                """INSERT INTO impact_analyses (investigation_id, impact)
                   VALUES (%s, %s::jsonb)
                   ON CONFLICT (investigation_id) DO UPDATE SET
                       impact=EXCLUDED.impact, updated_at=now()""",
                (investigation_id, json.dumps(impact, default=str)),
            )
            conn.commit()

    def get_impact_analysis(self, investigation_id: str) -> dict | None:
        with connection() as conn:
            row = conn.execute(
                "SELECT impact FROM impact_analyses WHERE investigation_id=%s",
                (investigation_id,),
            ).fetchone()
        if row is None:
            return None
        return json.loads(row[0]) if isinstance(row[0], str) else row[0]

    def save_limitations(self, investigation_id: str, limitations: list[str]) -> None:
        with connection() as conn:
            conn.execute(
                "UPDATE investigations SET run_error=%s WHERE id=%s",
                (json.dumps(limitations), investigation_id),
            )
            conn.commit()

    def get_limitations(self, investigation_id: str) -> list[str]:
        with connection() as conn:
            row = conn.execute(
                "SELECT run_error FROM investigations WHERE id=%s",
                (investigation_id,),
            ).fetchone()
        try:
            value = json.loads(row[0]) if row and row[0] else []
            return value if isinstance(value, list) else []
        except (ValueError, TypeError):
            return []

    def save_context_pack(self, investigation_id: str, context_pack: ContextPack) -> None:
        with connection() as conn:
            conn.execute(
                "UPDATE investigations SET context_pack=%s::jsonb WHERE id=%s",
                (context_pack.model_dump_json(), investigation_id),
            )
            conn.commit()

    def get_context_pack(self, investigation_id: str) -> ContextPack | None:
        with connection() as conn:
            row = conn.execute(
                "SELECT context_pack FROM investigations WHERE id=%s",
                (investigation_id,),
            ).fetchone()
        if row is None or row[0] is None:
            return None
        try:
            value = json.loads(row[0]) if isinstance(row[0], str) else row[0]
            return ContextPack.model_validate(value)
        except (ValueError, TypeError, json.JSONDecodeError):
            return None


class InMemoryInvestigationRepository(InvestigationRepository):
    """Process-local repository used by tests and single-process demos."""

    def __init__(self) -> None:
        self._records: dict[str, InvestigationRecord] = {}
        self._plans: dict[str, InvestigationPlan] = {}
        self._matches: dict[str, list[HistoryMatch]] = {}
        self._diagnostics: dict[str, RetrievalDiagnostics] = {}
        self._locations: dict[str, list[CodeLocation]] = {}
        self._test_runs: dict[str, list[TestRun]] = {}
        self._limitations: dict[str, list[str]] = {}
        self._verification_status: dict[str, str | None] = {}
        self._review_decisions: dict[str, dict] = {}
        self._candidate_patches: dict[str, dict] = {}
        self._impact_analyses: dict[str, dict] = {}
        self._context_packs: dict[str, ContextPack] = {}

    def create(self, record: InvestigationRecord) -> None:
        self._records[record.id] = record

    def get(self, investigation_id: str) -> InvestigationRecord | None:
        rec = self._records.get(investigation_id)
        if rec and investigation_id in self._verification_status:
            rec.verification_status = self._verification_status[investigation_id]
        return rec

    def list_records(self, project_id: str | None = None) -> list[InvestigationRecord]:
        records = list(self._records.values())
        return [
            record
            for record in records
            if project_id is None or record.project_id == project_id
        ]

    def save_plan(self, investigation_id: str, plan: InvestigationPlan) -> None:
        self._plans[investigation_id] = plan

    def get_plan(self, investigation_id: str) -> InvestigationPlan | None:
        return self._plans.get(investigation_id)

    def save_history_matches(self, investigation_id: str, matches: list[HistoryMatch]) -> None:
        self._matches[investigation_id] = list(matches)

    def get_history_matches(self, investigation_id: str) -> list[HistoryMatch]:
        return list(self._matches.get(investigation_id, []))

    def save_retrieval_diagnostics(
        self, investigation_id: str, diagnostics: RetrievalDiagnostics
    ) -> None:
        self._diagnostics[investigation_id] = diagnostics

    def get_retrieval_diagnostics(self, investigation_id: str) -> RetrievalDiagnostics | None:
        return self._diagnostics.get(investigation_id)

    def update_progress(self, investigation_id: str, status: str, plan: InvestigationPlan) -> None:
        record = self._records[investigation_id]
        record.status = status
        record.updated_at = datetime.now(UTC)
        self._plans[investigation_id] = plan

    def save_code_locations(self, investigation_id: str, locations: list[CodeLocation]) -> None:
        self._locations[investigation_id] = list(locations)

    def get_code_locations(self, investigation_id: str) -> list[CodeLocation]:
        return list(self._locations.get(investigation_id, []))

    def save_test_runs(self, investigation_id: str, runs: list[TestRun]) -> None:
        self._test_runs[investigation_id] = list(runs)

    def get_test_runs(self, investigation_id: str) -> list[TestRun]:
        return list(self._test_runs.get(investigation_id, []))

    def save_verification_status(
        self, investigation_id: str, status: str | None
    ) -> None:
        self._verification_status[investigation_id] = status
        if investigation_id in self._records:
            self._records[investigation_id].verification_status = status

    def save_commit_sha(self, investigation_id: str, commit_sha: str) -> None:
        if investigation_id in self._records:
            self._records[investigation_id].commit_sha = commit_sha

    def save_review_decision(
        self,
        investigation_id: str,
        decision: str,
        reviewer: str,
        notes: str,
        policy_version: str,
        reviewer_user_id: str | None = None,
    ) -> None:
        self._review_decisions[investigation_id] = {
            "investigation_id": investigation_id,
            "decision": decision,
            "reviewer": reviewer,
            "notes": notes,
            "policy_version": policy_version,
            "decided_at": datetime.now(UTC),
            "reviewer_user_id": reviewer_user_id,
        }

    def get_review_decision(self, investigation_id: str) -> dict | None:
        return self._review_decisions.get(investigation_id)

    def save_candidate_patch(
        self,
        investigation_id: str,
        diff: str,
        files_changed: list[str],
        agent_runtime: str,
    ) -> None:
        self._candidate_patches[investigation_id] = {
            "investigation_id": investigation_id,
            "diff": diff,
            "files_changed": files_changed,
            "agent_runtime": agent_runtime,
            "ran_tests": False,
        }

    def get_candidate_patch(self, investigation_id: str) -> dict | None:
        return self._candidate_patches.get(investigation_id)

    def save_impact_analysis(self, investigation_id: str, impact: dict) -> None:
        self._impact_analyses[investigation_id] = impact

    def get_impact_analysis(self, investigation_id: str) -> dict | None:
        return self._impact_analyses.get(investigation_id)

    def save_limitations(self, investigation_id: str, limitations: list[str]) -> None:
        self._limitations[investigation_id] = list(limitations)

    def get_limitations(self, investigation_id: str) -> list[str]:
        return list(self._limitations.get(investigation_id, []))

    def save_context_pack(self, investigation_id: str, context_pack: ContextPack) -> None:
        self._context_packs[investigation_id] = context_pack

    def get_context_pack(self, investigation_id: str) -> ContextPack | None:
        return self._context_packs.get(investigation_id)
