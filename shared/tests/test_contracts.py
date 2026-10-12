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
