"""Investigation lifecycle: create, plan, persist and report."""

from __future__ import annotations

from datetime import UTC, datetime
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
    InvestigationStatusResponse,
    InvestigationSummary,
    ReportBugSummary,
    ReportResponse,
)
from shared.enums.status import InvestigationStatus
from shared.errors import BugLensError, ErrorCode

# Honest, static statements about what this pipeline does and does not do.
REPORT_LIMITATIONS = [
    "Retrieval matches are historical text-similarity evidence, not proof of a shared root cause.",
    "Code localization and test execution are not integrated; no locations or tests are produced.",
]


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

    matches = evidence_service.retrieve_history_matches(request)
    code_locations = evidence_service.localize(request, matches)
    planner = llm_client.get_planner(get_settings())
    plan = investigation_graph.run_investigation(
        request,
        history_matches=matches,
        code_locations=code_locations,
        planner=planner,
    )

    repository.save_history_matches(investigation_id, matches)
    repository.save_code_locations(investigation_id, code_locations)
    repository.save_plan(investigation_id, plan)

    return InvestigationSummary(
        id=record.id,
        status=InvestigationStatus(record.status),
        verification_status=None,
        repo_url=record.repo_url,
        commit_sha=record.commit_sha,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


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
    record = _require_record(investigation_id, repository)
    plan = repository.get_plan(investigation_id)
    matches = repository.get_history_matches(investigation_id)
    code_locations = repository.get_code_locations(investigation_id)

    limitations = list(REPORT_LIMITATIONS)
    if code_locations:
        limitations = [item for item in limitations if "code localization" not in item.lower()]
        if not any("test execution" in item.lower() for item in limitations):
            limitations.append("Test execution is not integrated; no tests are produced.")

    return ReportResponse(
        investigation_id=record.id,
        bug=ReportBugSummary(title=record.title, description=record.description),
        commit_sha=record.commit_sha,
        facts=plan.facts if plan else [],
        hypotheses=plan.hypotheses if plan else [],
        unknowns=plan.unknowns if plan else [],
        history_matches=matches,
        code_locations=code_locations,
        test_runs=[],
        limitations=limitations,
        generated_at=datetime.now(UTC),
    )
