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
    Severity,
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


def _normalize_source_list(value: object) -> object:
    """Accept a case-insensitive ``sources`` list, or ``None`` for "search all"."""

    if value is None:
        return None
    if not isinstance(value, list):
        raise ValueError("sources must be a list of source names")
    known = {member.value for member in SourceType}
    normalized: list[str] = []
    for item in value:
        name = str(item).strip().upper()
        if not name:
            continue
        if name not in known:
            raise ValueError(f"unknown source '{item}'; expected one of {sorted(known)}")
        if name not in normalized:
            normalized.append(name)
    return normalized or None


class InvestigationCreateRequest(_StrictModel):
    project_id: str | None = Field(default=None, max_length=64)
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=10_000)
    repro_steps: str | None = Field(default=None, max_length=5_000)
    stack_trace: str | None = Field(default=None, max_length=20_000)
    source: SourceType = SourceType.MANUAL
    jira_key: str | None = Field(default=None, max_length=50, pattern=JIRA_KEY_PATTERN)
    repo_url: str | None = None
    commit_sha: str | None = Field(default=None, pattern=COMMIT_SHA_PATTERN)
    # Structured intake fields (Stage 1).
    severity: Severity | None = None
    expected_behavior: str | None = Field(default=None, max_length=5_000)
    actual_behavior: str | None = Field(default=None, max_length=5_000)
    affected_service: str | None = Field(default=None, max_length=200)
    environment: str | None = Field(default=None, max_length=200)
    time_range_start: datetime | None = None
    time_range_end: datetime | None = None
    # Restrict evidence retrieval to these sources; ``None`` searches everything.
    sources: list[SourceType] | None = Field(default=None, max_length=6)

    @field_validator("sources", mode="before")
    @classmethod
    def _normalize_sources(cls, value: object) -> object:
        return _normalize_source_list(value)

    @field_validator("repo_url")
    @classmethod
    def _validate_repo_url(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if not (v.startswith("http://") or v.startswith("https://")):
            raise ValueError("repo_url must start with http:// or https://")
        return v

    @field_validator("repro_steps", "stack_trace", "expected_behavior", "actual_behavior",
                     "affected_service", "environment")
    @classmethod
    def _blank_to_none(cls, v: str | None) -> str | None:
        return v or None


# ---------------------------------------------------------------------------
# Investigation status
# ---------------------------------------------------------------------------


class InvestigationStep(BaseModel):
    """One stage of the investigation lifecycle.

    ``key`` identifies the stage (``submit``, ``retrieve``, ``localize``, ``graph``,
    ``plan``, ``tests``, ``report``) and is what execution addresses, so a stage can
    never be updated through another stage's position. ``summary`` is what the stage
    actually produced, in the reader's words ("3 historical matches · top score
    1.00"). Both are ``None`` on records created before they existed, and readers
    then fall back to name matching.
    """

    name: str
    status: StepStatus
    key: str | None = None
    summary: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    error: str | None = None


class InvestigationSummary(BaseModel):
    id: str
    project_id: str | None = None
    status: InvestigationStatus
    verification_status: VerificationStatus | None = None
    repo_url: str | None = None
    commit_sha: str | None = None
    created_at: datetime
    updated_at: datetime


class InvestigationListItem(InvestigationSummary):
    title: str


class InvestigationStatusResponse(BaseModel):
    id: str
    project_id: str | None = None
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
    """A retrieved piece of historical evidence.

    ``score`` is always the normalised fusion score (comparable across queries
    and across sources). ``rerank_score`` is only set when a reranking stage
    actually ran, and is deliberately kept separate so the two scales are never
    confused.
    """

    record_id: str
    title: str
    source_url: str | None = None
    source_type: SourceType = SourceType.RCA
    score: float = 0.0
    snippet: str = ""
    synthetic: bool = True
    affected_files: list[str] = Field(default_factory=list)

    # Provenance / structure (all additive and optional).
    external_id: str | None = None
    space: str | None = None
    component: str | None = None
    section: str | None = None
    root_cause: str | None = None
    resolution: str | None = None
    source_modified_at: datetime | None = None
    rerank_score: float | None = None
    document_type: str | None = None
    data_origin: str | None = None
    related_bug_id: str | None = None
    verification_status: str | None = None
    similarity_score: float | None = None
    retrieval_method: str | None = None
    retrieval_methods: list[str] = Field(default_factory=list)
    explanation: str | None = None


class CodeLocation(BaseModel):
    file_path: str
    symbol: str | None = None
    start_line: int | None = Field(default=None, ge=1)
    end_line: int | None = Field(default=None, ge=1)
    reason: str = ""


class ContextIssue(BaseModel):
    title: str
    description: str
    reproduction_steps: str | None = None
    stack_trace: str | None = None
    source: str
    jira_key: str | None = None


class ContextHistoricalEvidence(BaseModel):
    evidence_id: str
    source_type: SourceType
    title: str
    source_url: str | None = None
    score: float
    snippet: str
    synthetic: bool


class ContextCodeEvidence(BaseModel):
    repository_url: str | None = None
    revision: str | None = None
    locations: list[CodeLocation] = Field(default_factory=list)
    graph_status: Literal["AVAILABLE", "UNAVAILABLE", "NOT_CONFIGURED"] = "NOT_CONFIGURED"


class ContextMetric(BaseModel):
    name: str
    value: float | None = None
    unit: str
    observed_at: datetime | None = None
    source: str | None = None
    freshness_seconds: int | None = Field(default=None, ge=0)


class ContextObservability(BaseModel):
    status: Literal["AVAILABLE", "UNAVAILABLE", "NOT_CONFIGURED"] = "NOT_CONFIGURED"
    metrics: list[ContextMetric] = Field(default_factory=list)
    diagnostics: list[str] = Field(default_factory=list)


class ContextRiskSignal(BaseModel):
    name: str
    status: Literal["AVAILABLE", "UNAVAILABLE", "NOT_CONFIGURED"]
    value: float | None = None
    unit: str | None = None
    evidence_ids: list[str] = Field(default_factory=list)
    explanation: str


class ContextProvenance(BaseModel):
    evidence_id: str
    source: str
    reference: str | None = None
    revision: str | None = None


class ContextPack(BaseModel):
    """Versioned, validated evidence contract used by reports and agents."""

    schema_version: Literal["buglens.context-pack.v1"] = "buglens.context-pack.v1"
    project_id: str
    investigation_id: str
    issue: ContextIssue
    historical_evidence: list[ContextHistoricalEvidence] = Field(default_factory=list)
    code_context: ContextCodeEvidence = Field(default_factory=ContextCodeEvidence)
    observability: ContextObservability = Field(default_factory=ContextObservability)
    risk_signals: list[ContextRiskSignal] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    provenance: list[ContextProvenance] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class Hypothesis(BaseModel):
    statement: str
    status: HypothesisStatus = HypothesisStatus.PROPOSED
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class LLMCallTelemetry(BaseModel):
    """One LLM invocation recorded during an investigation (honest, from real calls)."""

    provider: str
    model: str
    latency_ms: float
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    succeeded: bool = True
    error: str | None = None


class InvestigationPlan(BaseModel):
    facts: list[str] = Field(default_factory=list)
    hypotheses: list[Hypothesis] = Field(default_factory=list)
    steps: list[InvestigationStep] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    source: Literal["heuristic", "llm", "fallback"] = "heuristic"
    llm_calls: list[LLMCallTelemetry] = Field(default_factory=list)


class TestOutcomeDetail(BaseModel):
    """Per-test outcome detail from JUnit XML or similar."""
    node_id: str
    status: str  # "passed", "failed", "skipped", "error"
    duration_ms: int | None = None
    message: str | None = None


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
    per_test: list[TestOutcomeDetail] = Field(default_factory=list)


class CodeEvidence(BaseModel):
    """Structured code evidence for investigation reports."""

    code_locations: list[CodeLocation] = Field(default_factory=list)
    test_runs: list[TestRun] = Field(default_factory=list)
    history_matches: list[HistoryMatch] = Field(default_factory=list)
    summary: str = ""


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------


class SearchRequest(_StrictModel):
    """``POST /api/v1/search`` body.

    ``sources`` accepts the enum values case-insensitively (``"jira"`` and
    ``"JIRA"`` both mean :attr:`SourceType.JIRA`) so callers can stay lowercase.
    """

    query: str = Field(min_length=1, max_length=4_000)
    project_id: str | None = Field(default=None, max_length=64)
    sources: list[SourceType] | None = Field(default=None, max_length=6)
    top_k: int = Field(default=10, ge=1, le=50)
    investigation_id: str | None = Field(default=None, max_length=64)
    document_types: list[str] | None = Field(default=None, max_length=20)
    data_origins: list[str] | None = Field(default=None, max_length=6)
    related_bug_id: str | None = Field(default=None, max_length=128)
    component: str | None = Field(default=None, max_length=128)
    verification_status: VerificationStatus | None = None

    @field_validator("sources", mode="before")
    @classmethod
    def _normalize_sources(cls, value: object) -> object:
        return _normalize_source_list(value)


class RetrievalDiagnostics(BaseModel):
    """How evidence was (or was not) retrieved for an investigation.

    Stored with the plan so a report can explain an empty ``history_matches``
    list instead of leaving the reader to guess.
    """

    retrieval_methods: list[str] = Field(default_factory=list)
    reranker: str = "disabled"
    embedding_backend: str = "tfidf-fallback"
    sources_requested: list[str] | None = None
    sources_searched: list[str] = Field(default_factory=list)
    sources_unavailable: dict[str, str] = Field(default_factory=dict)
    failures: list[str] = Field(default_factory=list)
    fused_candidates: int = 0
    returned: int = 0
    ok: bool = True


class SearchResponse(BaseModel):
    """Ranked results plus enough diagnostics to audit how they were ranked.

    ``retrieval_methods`` lists the retrievers that actually ran; a retriever
    that failed appears in ``failures`` and is *not* implied by an empty
    ``results`` list alone.
    """

    query: str
    results: list[HistoryMatch] = Field(default_factory=list)
    retrieval_methods: list[str] = Field(default_factory=list)
    reranker: str = "disabled"
    embedding_backend: str = "tfidf-fallback"
    sources_requested: list[str] | None = None
    sources_searched: list[str] = Field(default_factory=list)
    sources_unavailable: dict[str, str] = Field(default_factory=dict)
    fused_candidates: int = 0
    failures: list[str] = Field(default_factory=list)
    elapsed_ms: int = 0
    generated_at: datetime


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------


class ReportBugSummary(BaseModel):
    title: str
    description: str
    severity: Severity | None = None
    expected_behavior: str | None = None
    actual_behavior: str | None = None
    affected_service: str | None = None
    environment: str | None = None
    repro_steps: str | None = None
    stack_trace: str | None = None
    time_range_start: datetime | None = None
    time_range_end: datetime | None = None


class ReportResponse(BaseModel):
    investigation_id: str
    project_id: str | None = None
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
    retrieval: RetrievalDiagnostics | None = None
    context_pack: ContextPack | None = None
    policy_version: str = "v1"
    llm_calls: list[LLMCallTelemetry] = Field(default_factory=list)
    candidate_diff: str | None = None
    candidate_agent_runtime: str | None = None
    impact: dict | None = None
    generated_at: datetime


# ---------------------------------------------------------------------------
# Phase 2: Verification, Patch Proposal, Impact, Review Decisions & Draft PR
# ---------------------------------------------------------------------------


class VerificationRequest(_StrictModel):
    candidate_patch: str | None = None
    candidate_sha: str | None = None
    command: str | None = None
    policy_version: str = "v1"


class VerificationResponse(BaseModel):
    investigation_id: str
    verdict: VerificationStatus
    reasons: list[str] = Field(default_factory=list)
    baseline_run: TestRun | None = None
    candidate_run: TestRun | None = None
    integrity: dict | None = None
    policy_version: str = "v1"


class PatchProposalRequest(_StrictModel):
    provider: str | None = None


class PatchProposalResponse(BaseModel):
    investigation_id: str
    diff: str
    files_changed: list[str] = Field(default_factory=list)
    agent_runtime: str
    ran_tests: bool = False


class ImpactAnalysisResponse(BaseModel):
    investigation_id: str
    repo: str
    graph_version: str
    direct: list[dict] = Field(default_factory=list)
    transitive: list[dict] = Field(default_factory=list)
    affected_tests: list[str] = Field(default_factory=list)
    disclaimer: str = "Absence of an edge is not evidence of absence."


class ReviewDecisionRequest(_StrictModel):
    decision: ReviewDecision
    # Kept optional for older clients; authenticated API identity is authoritative.
    reviewer: str | None = Field(default=None, max_length=128)
    notes: str = Field(default="", max_length=2000)


class ReviewDecisionResponse(BaseModel):
    investigation_id: str
    decision: ReviewDecision
    reviewer: str
    notes: str
    decided_at: datetime


class ReviewQueueItem(BaseModel):
    investigation_id: str
    project_id: str
    title: str
    status: InvestigationStatus
    decision: ReviewDecision = ReviewDecision.PENDING
    created_at: datetime
    updated_at: datetime


class DraftPRRequest(_StrictModel):
    target_repo: str | None = None
    title: str | None = None


class DraftPRResponse(BaseModel):
    investigation_id: str
    pr_url: str
    pr_number: int | None = None
    draft: bool = True
    merged: bool = False
    body: str


# ---------------------------------------------------------------------------
# Webhooks
# ---------------------------------------------------------------------------


class GraphifyMetaResponse(BaseModel):
    """Metadata for a generated graphify artifact.

    `available` is False until generation completes (or if it failed). Counts are
    always read from the artifact's own ``graph.json``, so they can never disagree
    with the rendered page.

    `origin` says which renderer produced the page, because the two are not
    interchangeable and the UI must not present one as the other:

    * ``graphify-labs`` — the real Graphify-Labs CLI output (``nodes``/``links``,
      counted by ``source_file``/``nodes``/``links``).
    * ``buglens`` — the built-in fallback renderer, used when Graphify is absent
      or failed (``stats`` object; the reason is recorded as a report limitation).
    * ``unknown`` — an artifact written before this field existed.
    """

    available: bool = False
    origin: str = "unknown"
    schema_version: str | None = None
    files: int = 0
    symbols: int = 0
    edges: int = 0
    invalid_files: int = 0
    truncated: bool = False
    dropped_symbols: int = 0
    dropped_files: int = 0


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


class MetricsResponse(BaseModel):
    """Aggregated counts from real investigations — never fabricated."""

    total: int = 0
    by_status: dict[str, int] = Field(default_factory=dict)
    test_outcomes: dict[str, int] = Field(default_factory=dict)
    avg_duration_ms: int | None = None
    generated_at: datetime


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


# ---------------------------------------------------------------------------
# Stage 1: repository registry, Developer Confluence, proactive risk
# ---------------------------------------------------------------------------


class RepositoryCreateRequest(_StrictModel):
    project_id: str | None = Field(default=None, max_length=64)
    name: str | None = Field(default=None, max_length=120)
    url: str = Field(min_length=1, max_length=500)
    branch: str = Field(default="main", min_length=1, max_length=120)

    @field_validator("url")
    @classmethod
    def _validate_github_url(cls, value: str) -> str:
        url = value.strip().rstrip("/")
        if not url.startswith(("https://github.com/", "http://github.com/")):
            raise ValueError(
                "url must be a GitHub repository URL, e.g. https://github.com/owner/repo"
            )
        if url.count("/") < 4:
            raise ValueError("url must include the owner and repository name")
        return url


class RepositoryResponse(BaseModel):
    id: str
    project_id: str
    name: str
    url: str
    branch: str
    status: str
    commit_sha: str | None = None
    files_indexed: int = 0
    symbols_indexed: int = 0
    edges_indexed: int = 0
    last_error: str | None = None
    indexed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class DocumentationGenerateRequest(_StrictModel):
    project_id: str | None = Field(default=None, max_length=64)
    investigation_id: str = Field(min_length=1, max_length=64)
    title: str | None = Field(default=None, max_length=200)


class DocumentationPageResponse(BaseModel):
    id: str
    project_id: str
    investigation_id: str | None = None
    title: str
    slug: str
    body_markdown: str
    status: Literal["DRAFT", "PUBLISHED"] = "DRAFT"
    generated_from: dict = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime
    published_at: datetime | None = None


class RiskAnalyzeRequest(_StrictModel):
    project_id: str | None = Field(default=None, max_length=64)
    repository_id: str | None = Field(default=None, max_length=64)


class RiskModule(BaseModel):
    name: str
    defect_count: int
    share: float
    unresolved: int
    risk_score: int


class RiskEvidence(BaseModel):
    signal: str
    value: str
    weight: int
    detail: str


class RiskRecommendation(BaseModel):
    action: str
    rationale: str


class RiskAnalysisResponse(BaseModel):
    id: str
    project_id: str
    repository_id: str | None = None
    scope: str = "project"
    score: int
    level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    modules: list[RiskModule] = Field(default_factory=list)
    evidence: list[RiskEvidence] = Field(default_factory=list)
    recommendations: list[RiskRecommendation] = Field(default_factory=list)
    inputs: dict = Field(default_factory=dict)
    created_at: datetime
