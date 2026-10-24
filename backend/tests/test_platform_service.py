"""Pure Stage-1 platform tests: no database or network access."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.app.services import platform_service
from shared.api_contracts.models import (
    InvestigationCreateRequest,
    ReportResponse,
    RepositoryCreateRequest,
)

EXAMPLES = Path(__file__).resolve().parents[2] / "shared" / "examples"


def test_risk_level_thresholds():
    assert platform_service.risk_level(0) == "LOW"
    assert platform_service.risk_level(24) == "LOW"
    assert platform_service.risk_level(25) == "MEDIUM"
    assert platform_service.risk_level(50) == "HIGH"
    assert platform_service.risk_level(75) == "CRITICAL"
    assert platform_service.risk_level(100) == "CRITICAL"


def test_risk_volume_scaling_is_bounded_and_monotonic():
    assert platform_service._scaled_volume(0) == 0
    small = platform_service._scaled_volume(100)
    large = platform_service._scaled_volume(42_000)
    assert 0 < small < large <= 35


def test_repository_url_must_be_github():
    request = RepositoryCreateRequest(url="https://github.com/psf/requests", branch="main")
    assert request.url == "https://github.com/psf/requests"
    with pytest.raises(ValidationError):
        RepositoryCreateRequest(url="https://gitlab.com/owner/repo")
    with pytest.raises(ValidationError):
        RepositoryCreateRequest(url="https://github.com/only-owner")


def test_extended_intake_fields_validate():
    request = InvestigationCreateRequest(
        title="Checkout fails",
        description="A user without a discount cannot check out.",
        severity="HIGH",
        expected_behavior="Total is calculated.",
        actual_behavior="TypeError.",
        affected_service="checkout",
        environment="staging",
        time_range_start="2026-01-01T00:00:00Z",
        time_range_end="2026-01-02T00:00:00Z",
    )
    assert request.severity is not None
    assert request.severity.value == "HIGH"
    assert request.affected_service == "checkout"
    assert request.time_range_end is not None


def test_documentation_renderer_uses_persisted_evidence():
    report = ReportResponse.model_validate(
        json.loads((EXAMPLES / "report_response.json").read_text(encoding="utf-8"))
    )
    body = platform_service.render_documentation(report, "Checkout incident")
    assert body.startswith("# Checkout incident")
    assert "## Historical evidence" in body
    assert "## Root-cause hypotheses" in body
    assert "## Tests" in body
    assert "## Limitations" in body
    assert report.investigation_id in body
    assert "is not an independent root-cause proof" in body
