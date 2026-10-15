"""Frozen request/response contracts for the BugLens API.

The FastAPI layer (backend/) and the frontend TS types both derive from these.
Changing a field here is a contract change: update ``docs/api/API_CONTRACTS.md``
in the same pull request.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from shared.enums.status import (
    HypothesisStatus,
    InvestigationStatus,
    ReviewDecision,
    SourceType,
    StepStatus,
    TestOutcome,
    VerificationStatus,
)

JIRA_KEY_PATTERN = r"^[A-Z][A-Z0-9]+-\d+$"
COMMIT_SHA_PATTERN = r"^[0-9a-fA-F]{7,40}$"


class _StrictModel(BaseModel):
    """Base for inbound models: reject unknown fields, strip whitespace."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------


class InvestigationCreateRequest(_StrictModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=10_000)
    repro_steps: str | None = Field(default=None, max_length=5_000)
    stack_trace: str | None = Field(default=None, max_length=20_000)
    source: SourceType = SourceType.MANUAL
    jira_key: str | None = Field(default=None, max_length=50, pattern=JIRA_KEY_PATTERN)
    repo_url: str | None = None
    commit_sha: str | None = Field(default=None, pattern=COMMIT_SHA_PATTERN)

    @field_validator("repo_url")
    @classmethod
    def _validate_repo_url(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if not (v.startswith("http://") or v.startswith("https://")):
            raise ValueError("repo_url must start with http:// or https://")
        return v

    @field_validator("repro_steps", "stack_trace")
    @classmethod
    def _blank_to_none(cls, v: str | None) -> str | None:
        return v or None


# ---------------------------------------------------------------------------
# Investigation status
# ---------------------------------------------------------------------------


class InvestigationStep(BaseModel):
    name: str
    status: StepStatus
    started_at: datetime | None = None
    finished_at: datetime | None = None
    error: str | None = None


class InvestigationSummary(BaseModel):
    id: str
    status: InvestigationStatus
    verification_status: VerificationStatus | None = None
    repo_url: str | None = None
    commit_sha: str | None = None
    created_at: datetime
    updated_at: datetime


class InvestigationStatusResponse(BaseModel):
    id: str
    status: InvestigationStatus
    verification_status: VerificationStatus | None = None
    repo_url: str | None = None
    commit_sha: str | None = None
    steps: list[InvestigationStep] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Evidence pieces
# ---------------------------------------------------------------------------


class HistoryMatch(BaseModel):
    record_id: str
    title: str
    source_url: str | None = None
    source_type: SourceType = SourceType.RCA
    score: float = 0.0
    snippet: str = ""
    synthetic: bool = True
    affected_files: list[str] = Field(default_factory=list)


class CodeLocation(BaseModel):
    file_path: str
    symbol: str | None = None
    start_line: int | None = Field(default=None, ge=1)
    end_line: int | None = Field(default=None, ge=1)
    reason: str = ""


class Hypothesis(BaseModel):
    statement: str
    status: HypothesisStatus = HypothesisStatus.PROPOSED
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class InvestigationPlan(BaseModel):
    facts: list[str] = Field(default_factory=list)
    hypotheses: list[Hypothesis] = Field(default_factory=list)
    steps: list[InvestigationStep] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    source: Literal["heuristic", "llm", "fallback"] = "heuristic"


class TestRun(BaseModel):
    command: str
    commit_sha: str
    outcome: TestOutcome = TestOutcome.NOT_RUN
    exit_code: int | None = None
    passed: int | None = Field(default=None, ge=0)
    failed: int | None = Field(default=None, ge=0)
    skipped: int | None = Field(default=None, ge=0)
    duration_ms: int | None = Field(default=None, ge=0)
    stdout: str | None = None
    stderr: str | None = None
    error: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None


class CodeEvidence(BaseModel):
    """Structured code evidence for investigation reports."""
    
    code_locations: list[CodeLocation] = Field(default_factory=list)
    test_runs: list[TestRun] = Field(default_factory=list)
    history_matches: list[HistoryMatch] = Field(default_factory=list)
    summary: str = ""


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------


class ReportBugSummary(BaseModel):
    title: str
    description: str


class ReportResponse(BaseModel):
    investigation_id: str
    bug: ReportBugSummary
    commit_sha: str | None = None
    test_outcome: TestOutcome = TestOutcome.NOT_RUN
    verification_status: VerificationStatus = VerificationStatus.NEEDS_REVIEW
    review_decision: ReviewDecision = ReviewDecision.PENDING
    facts: list[str] = Field(default_factory=list)
    hypotheses: list[Hypothesis] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    history_matches: list[HistoryMatch] = Field(default_factory=list)
    code_locations: list[CodeLocation] = Field(default_factory=list)
    test_runs: list[TestRun] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    policy_version: str = "v1"
    generated_at: datetime


# ---------------------------------------------------------------------------
# Webhooks
# ---------------------------------------------------------------------------


class WebhookAcceptedResponse(BaseModel):
    status: str = "accepted"
    event_id: str
    duplicate: bool = False


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.1.0"
    components: dict[str, str] = Field(default_factory=dict)
    time: datetime


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class ErrorDetail(BaseModel):
    field: str | None = None
    issue: str


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] = Field(default_factory=list)


class ErrorEnvelope(BaseModel):
    error: ErrorResponse
