"""Storage for investigations: PostgreSQL by default, in-memory for tests/demos."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime

try:
    import psycopg
except ImportError:  # optional `db` extra not installed (demo/test envs)
    psycopg = None  # type: ignore[no-redef]

from backend.app.core.database import connection
from shared.api_contracts.models import CodeLocation, HistoryMatch, InvestigationPlan
from shared.enums.status import SourceType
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


class InvestigationRepository:
    """Storage contract for investigations, plans and retrieved evidence."""

    def create(self, record: InvestigationRecord) -> None:
        raise NotImplementedError

    def get(self, investigation_id: str) -> InvestigationRecord | None:
        raise NotImplementedError

    def save_plan(self, investigation_id: str, plan: InvestigationPlan) -> None:
        raise NotImplementedError

    def get_plan(self, investigation_id: str) -> InvestigationPlan | None:
        raise NotImplementedError

    def save_history_matches(self, investigation_id: str, matches: list[HistoryMatch]) -> None:
        raise NotImplementedError

    def get_history_matches(self, investigation_id: str) -> list[HistoryMatch]:
        raise NotImplementedError

    def save_code_locations(self, investigation_id: str, locations: list[CodeLocation]) -> None:
        raise NotImplementedError

    def get_code_locations(self, investigation_id: str) -> list[CodeLocation]:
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
                        (id, status, verification_status, repo_url, commit_sha)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        record.id,
                        record.status,
                        record.verification_status,
                        record.repo_url,
                        record.commit_sha,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO bug_reports
                        (investigation_id, title, description, repro_steps, stack_trace,
                         source, jira_key)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        record.id,
                        record.title,
                        record.description,
                        record.repro_steps,
                        record.stack_trace,
                        record.source,
                        record.jira_key,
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
                           b.jira_key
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
        )

    def save_plan(self, investigation_id: str, plan: InvestigationPlan) -> None:
        with connection() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO investigation_plans
                        (investigation_id, facts, hypotheses, steps, unknowns, source)
                    VALUES (%s, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb, %s)
                    ON CONFLICT (investigation_id) DO UPDATE SET
                        facts = EXCLUDED.facts,
                        hypotheses = EXCLUDED.hypotheses,
                        steps = EXCLUDED.steps,
                        unknowns = EXCLUDED.unknowns,
                        source = EXCLUDED.source,
                        updated_at = now()
                    """,
                    (
                        investigation_id,
                        json.dumps(plan.facts),
                        json.dumps([item.model_dump(mode="json") for item in plan.hypotheses]),
                        json.dumps([item.model_dump(mode="json") for item in plan.steps]),
                        json.dumps(plan.unknowns),
                        plan.source,
                    ),
                )
                conn.commit()
            except _db_errors() as exc:
                conn.rollback()
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not persist the investigation plan."
                ) from exc

    def get_plan(self, investigation_id: str) -> InvestigationPlan | None:
        with connection() as conn:
            try:
                row = conn.execute(
                    """
                    SELECT facts, hypotheses, steps, unknowns, source
                    FROM investigation_plans
                    WHERE investigation_id = %s
                    """,
                    (investigation_id,),
                ).fetchone()
            except _db_errors() as exc:
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not load the investigation plan."
                ) from exc
        if row is None:
            return None
        return InvestigationPlan(
            facts=row[0],
            hypotheses=row[1],
            steps=row[2],
            unknowns=row[3],
            source=row[4],
        )

    def save_history_matches(self, investigation_id: str, matches: list[HistoryMatch]) -> None:
        if not matches:
            return
        with connection() as conn:
            try:
                for match in matches:
                    conn.execute(
                        """
                        INSERT INTO source_references
                            (investigation_id, document_id, source_type, source_url, snippet, score)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (
                            investigation_id,
                            _uuid_or_none(match.record_id),
                            match.source_type.value,
                            match.source_url,
                            match.snippet,
                            match.score,
                        ),
                    )
                conn.commit()
            except _db_errors() as exc:
                conn.rollback()
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not persist retrieved evidence."
                ) from exc

    def get_history_matches(self, investigation_id: str) -> list[HistoryMatch]:
        with connection() as conn:
            try:
                rows = conn.execute(
                    """
                    SELECT sr.id::text, d.id::text, d.title, d.synthetic, d.affected_files,
                           sr.source_url, sr.source_type, sr.score, sr.snippet
                    FROM source_references sr
                    LEFT JOIN indexed_documents d ON d.id = sr.document_id
                    WHERE sr.investigation_id = %s
                    ORDER BY sr.score DESC, sr.created_at
                    """,
                    (investigation_id,),
                ).fetchall()
            except _db_errors() as exc:
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not load retrieved evidence."
                ) from exc
        matches: list[HistoryMatch] = []
        for (
            reference_id,
            document_id,
            title,
            synthetic,
            affected_files,
            url,
            source_type,
            score,
            snippet,
        ) in rows:
            matches.append(
                HistoryMatch(
                    record_id=document_id or reference_id,
                    title=title or "(document removed)",
                    source_url=url,
                    source_type=self._source_type(source_type),
                    score=score or 0.0,
                    snippet=snippet or "",
                    synthetic=True if synthetic is None else synthetic,
                    affected_files=list(affected_files or []),
                )
            )
        return matches

    @staticmethod
    def _source_type(value: str) -> SourceType:
        try:
            return SourceType(value)
        except ValueError:
            return SourceType.RCA

    def save_code_locations(self, investigation_id: str, locations: list[CodeLocation]) -> None:
        if not locations:
            return
        with connection() as conn:
            try:
                row = conn.execute(
                    "SELECT commit_sha FROM investigations WHERE id = %s",
                    (investigation_id,),
                ).fetchone()
                commit_sha = (row[0] if row else None) or ""
                for location in locations:
                    conn.execute(
                        """
                        INSERT INTO code_evidence
                            (investigation_id, file_path, symbol, start_line,
                             end_line, reason, commit_sha)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            investigation_id,
                            location.file_path,
                            location.symbol,
                            location.start_line,
                            location.end_line,
                            location.reason,
                            commit_sha,
                        ),
                    )
                conn.commit()
            except _db_errors() as exc:
                conn.rollback()
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not persist code evidence."
                ) from exc

    def get_code_locations(self, investigation_id: str) -> list[CodeLocation]:
        with connection() as conn:
            try:
                rows = conn.execute(
                    """
                    SELECT file_path, symbol, start_line, end_line, reason
                    FROM code_evidence
                    WHERE investigation_id = %s
                    ORDER BY created_at
                    """,
                    (investigation_id,),
                ).fetchall()
            except _db_errors() as exc:
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Could not load code evidence."
                ) from exc
        return [
            CodeLocation(
                file_path=row[0],
                symbol=row[1],
                start_line=row[2],
                end_line=row[3],
                reason=row[4] or "",
            )
            for row in rows
        ]


class InMemoryInvestigationRepository(InvestigationRepository):
    """Process-local repository used by tests and single-process demos."""

    def __init__(self) -> None:
        self._records: dict[str, InvestigationRecord] = {}
        self._plans: dict[str, InvestigationPlan] = {}
        self._matches: dict[str, list[HistoryMatch]] = {}
        self._locations: dict[str, list[CodeLocation]] = {}

    def create(self, record: InvestigationRecord) -> None:
        self._records[record.id] = record

    def get(self, investigation_id: str) -> InvestigationRecord | None:
        return self._records.get(investigation_id)

    def save_plan(self, investigation_id: str, plan: InvestigationPlan) -> None:
        self._plans[investigation_id] = plan

    def get_plan(self, investigation_id: str) -> InvestigationPlan | None:
        return self._plans.get(investigation_id)

    def save_history_matches(self, investigation_id: str, matches: list[HistoryMatch]) -> None:
        self._matches[investigation_id] = list(matches)

    def get_history_matches(self, investigation_id: str) -> list[HistoryMatch]:
        return list(self._matches.get(investigation_id, []))

    def save_code_locations(self, investigation_id: str, locations: list[CodeLocation]) -> None:
        self._locations[investigation_id] = list(locations)

    def get_code_locations(self, investigation_id: str) -> list[CodeLocation]:
        return list(self._locations.get(investigation_id, []))
