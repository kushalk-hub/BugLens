"""Contract smoke tests: models import and the example payloads validate."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from shared.api_contracts.models import (
    ErrorEnvelope,
    InvestigationCreateRequest,
    ReportResponse,
)
from shared.enums.status import (
    InvestigationStatus,
    ReviewDecision,
    TestOutcome,
    VerificationStatus,
)

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def _load(name: str) -> dict:
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


def test_investigation_request_example_is_valid():
    model = InvestigationCreateRequest.model_validate(_load("investigation_request.json"))
    assert model.title
    assert model.source.value == "MANUAL"


def test_investigation_request_rejects_blank_title():
    with pytest.raises(ValidationError):
        InvestigationCreateRequest(title="   ", description="x")


def test_investigation_request_rejects_bad_jira_key():
    with pytest.raises(ValidationError):
        InvestigationCreateRequest(title="t", description="d", jira_key="pay142")


def test_report_example_is_valid():
    model = ReportResponse.model_validate(_load("report_response.json"))
    assert model.test_outcome is TestOutcome.FAILED
    assert model.verification_status is VerificationStatus.NOT_VERIFIED
    assert model.review_decision is ReviewDecision.PENDING


def test_error_example_is_valid():
    ErrorEnvelope.model_validate(_load("error_response.json"))


def test_enum_values_are_stable():
    assert InvestigationStatus.NEEDS_REVIEW.value == "NEEDS_REVIEW"
    assert {s.value for s in InvestigationStatus} == {
        "PENDING",
        "RUNNING",
        "COMPLETED",
        "BLOCKED",
        "FAILED",
        "NEEDS_REVIEW",
    }


def test_source_type_covers_every_retrievable_source():
    """The API enum must accept every source the database/retrievers support.

    Regression: BUGZILLA and SYNTHETIC documents exist in the index, so a
    missing enum member made /search raise a pydantic ValidationError.
    """
    from retrieval.hybrid_search.filters import SUPPORTED_SOURCES
    from shared.enums.status import SourceType

    assert {item.value for item in SourceType} == set(SUPPORTED_SOURCES)


def test_history_match_preserves_retrieval_provenance():
    """Provenance computed by the retrieval pipeline must survive the contract."""
    from shared.api_contracts.models import HistoryMatch

    match = HistoryMatch(
        record_id="doc-1",
        title="Legacy bug",
        source_type="BUGZILLA",
        similarity_score=0.42,
        retrieval_method="vector",
        retrieval_methods=["vector", "keyword"],
        explanation="Matched query terms 'prefix'.",
    )
    assert match.source_type.value == "BUGZILLA"
    assert match.similarity_score == 0.42
    assert match.retrieval_methods == ["vector", "keyword"]
    assert match.explanation == "Matched query terms 'prefix'."

