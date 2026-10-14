"""Investigation creation service with temporary in-memory demo storage."""

from datetime import UTC, datetime
from uuid import uuid4

from ai.workflows import investigation_graph
from shared.api_contracts.models import (
    InvestigationCreateRequest,
    InvestigationPlan,
    InvestigationSummary,
    ReportBugSummary,
    ReportResponse,
)
from shared.enums.status import InvestigationStatus
from shared.errors import BugLensError, ErrorCode

REPORT_LIMITATIONS = [
    "Retrieval and code evidence are not integrated.",
    "Test execution is not integrated; no tests were run.",
]


class _InvestigationRecord:
    def __init__(
        self,
        request: InvestigationCreateRequest,
        summary: InvestigationSummary,
        plan: InvestigationPlan,
    ) -> None:
        self.request = request
        self.summary = summary
        self.plan = plan

# Temporary demo storage; data is lost on restart and is not shared across workers.
_investigations: dict[str, _InvestigationRecord] = {}


def create_investigation(request: InvestigationCreateRequest) -> InvestigationSummary:
    plan = investigation_graph.run_investigation(request)
    investigation_id = str(uuid4())
    now = datetime.now(UTC)
    summary = InvestigationSummary(
        id=investigation_id,
        status=InvestigationStatus.PENDING,
        repo_url=request.repo_url,
        commit_sha=request.commit_sha,
        created_at=now,
        updated_at=now,
    )
    _investigations[investigation_id] = _InvestigationRecord(request, summary, plan)
    return summary


def get_investigation_report(investigation_id: str) -> ReportResponse:
    record = _investigations.get(investigation_id)
    if record is None:
        raise BugLensError(
            ErrorCode.NOT_FOUND,
            "No such investigation.",
        )

    return ReportResponse(
        investigation_id=investigation_id,
        bug=ReportBugSummary(
            title=record.request.title,
            description=record.request.description,
        ),
        commit_sha=record.request.commit_sha,
        facts=record.plan.facts,
        hypotheses=record.plan.hypotheses,
        unknowns=record.plan.unknowns,
        history_matches=[],
        code_locations=[],
        test_runs=[],
        limitations=REPORT_LIMITATIONS,
        generated_at=datetime.now(UTC),
    )
