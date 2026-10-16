from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from ai.workflows import investigation_graph
from backend.app.main import app
from shared.api_contracts.models import (
    HistoryMatch,
    InvestigationPlan,
    InvestigationStatusResponse,
    InvestigationSummary,
    ReportResponse,
    RetrievalDiagnostics,
)
from shared.enums.status import (
    InvestigationStatus,
    ReviewDecision,
    SourceType,
    StepStatus,
    VerificationStatus,
)
from shared.enums.status import TestOutcome as Outcome


def test_create_investigation_returns_pending_summary_with_unique_id():
    request_body = {
        "title": "Incorrect payment total",
        "description": "The total is incorrect after applying a coupon.",
        "repo_url": "https://github.com/example/shop",
        "commit_sha": "a1b2c3d",
    }

    with TestClient(app) as client:
        response = client.post("/api/v1/investigations", json=request_body)
        second_response = client.post("/api/v1/investigations", json=request_body)

    assert response.status_code == 201
    assert second_response.status_code == 201

    summary = InvestigationSummary.model_validate(response.json())
    second_summary = InvestigationSummary.model_validate(second_response.json())

    assert str(UUID(summary.id)) == summary.id
    assert summary.id != second_summary.id
    assert summary.status is InvestigationStatus.PENDING
    assert summary.verification_status is None
    assert summary.repo_url == request_body["repo_url"]
    assert summary.commit_sha == request_body["commit_sha"]
    assert summary.created_at.tzinfo is not None
    assert summary.updated_at == summary.created_at


def test_create_investigation_rejects_invalid_request():
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/investigations",
            json={"title": "   ", "description": "A valid description."},
        )

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"]


def test_investigation_creation_calls_real_planner_and_report_reuses_plan(monkeypatch):
    request_body = {
        "title": "Incorrect payment total",
        "description": "The total is incorrect after applying a coupon.",
        "repro_steps": "Apply the coupon after the discount.",
    }
    real_planner = investigation_graph.run_investigation
    calls = []

    def planner_spy(*args, **kwargs):
        calls.append((args, kwargs))
        return real_planner(*args, **kwargs)

    monkeypatch.setattr(investigation_graph, "run_investigation", planner_spy)

    with TestClient(app) as client:
        created = client.post("/api/v1/investigations", json=request_body)
        report_response = client.get(
            f"/api/v1/investigations/{created.json()['id']}/report"
        )

    assert created.status_code == 201
    assert len(calls) == 1
    assert calls[0][0][0].title == request_body["title"]
    assert calls[0][1]["history_matches"] == []
    assert calls[0][1]["code_locations"] == []
    assert calls[0][1]["planner"] is None
    assert report_response.status_code == 200

    plan = real_planner(calls[0][0][0])
    report = ReportResponse.model_validate(report_response.json())
    assert report.facts == plan.facts
    assert report.hypotheses == plan.hypotheses
    assert report.unknowns == plan.unknowns


def test_retrieved_history_is_stored_and_surfaces_in_the_report(monkeypatch):
    match = HistoryMatch(
        record_id="00000000-0000-4000-8000-000000000001",
        title="Coupon rounding bug",
        source_type=SourceType.JIRA,
        score=0.5,
        snippet="Rounding after the coupon discount was off by one cent.",
    )

    monkeypatch.setattr(
        "backend.app.services.evidence_service.search_evidence",
        lambda *_args, **_kwargs: (
            [match],
            RetrievalDiagnostics(
                retrieval_methods=["vector", "keyword", "fuzzy"],
                sources_searched=["JIRA"],
                returned=1,
            ),
        ),
    )

    with TestClient(app) as client:
        created = client.post(
            "/api/v1/investigations",
            json={"title": "Unexpected timeout", "description": "A request times out."},
        )
        report_response = client.get(
            f"/api/v1/investigations/{created.json()['id']}/report"
        )

    report = ReportResponse.model_validate(report_response.json())
    assert report_response.status_code == 200
    assert report.history_matches == [match]
    assert any("Coupon rounding bug" in fact for fact in report.facts)


def test_investigation_status_is_reachable_after_creation():
    with TestClient(app) as client:
        created = client.post(
            "/api/v1/investigations",
            json={"title": "Unexpected timeout", "description": "A request times out."},
        )
        status_response = client.get(f"/api/v1/investigations/{created.json()['id']}")

    assert status_response.status_code == 200
    status = InvestigationStatusResponse.model_validate(status_response.json())
    assert status.steps
    assert status.status is InvestigationStatus.COMPLETED
    assert any(step.status is StepStatus.DONE for step in status.steps)
    assert all(step.status in {StepStatus.DONE, StepStatus.SKIPPED} for step in status.steps)


def test_report_is_honest_about_missing_evidence_and_unrun_tests():
    with TestClient(app) as client:
        created = client.post(
            "/api/v1/investigations",
            json={
                "title": "Unexpected timeout",
                "description": "A request times out.",
            },
        )
        report_response = client.get(
            f"/api/v1/investigations/{created.json()['id']}/report"
        )

    report = ReportResponse.model_validate(report_response.json())
    assert report_response.status_code == 200
    assert report.test_outcome is Outcome.NOT_RUN
    assert report.verification_status is VerificationStatus.NEEDS_REVIEW
    assert report.review_decision is ReviewDecision.PENDING
    assert report.history_matches == []
    assert report.code_locations == []
    assert report.test_runs == []
    assert any("retrieval matches" in item.lower() for item in report.limitations)
    assert any("test execution" in item.lower() for item in report.limitations)
    assert any("root cause has not been independently verified" in item for item in report.unknowns)


def test_report_for_unknown_investigation_returns_documented_404_envelope():
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/investigations/00000000-0000-4000-8000-000000000000/report"
        )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_invalid_investigation_id_returns_validation_error():
    with TestClient(app) as client:
        response = client.get("/api/v1/investigations/not-a-uuid/report")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_stored_plan_is_an_investigation_plan(monkeypatch):
    plan = InvestigationPlan(
        facts=["User-reported issue: Example"],
        unknowns=["Root cause unknown."],
    )

    def planner_stub(*_args, **_kwargs):
        return plan

    monkeypatch.setattr(investigation_graph, "run_investigation", planner_stub)

    with TestClient(app) as client:
        created = client.post(
            "/api/v1/investigations",
            json={"title": "Example", "description": "An example report."},
        )
        response = client.get(f"/api/v1/investigations/{created.json()['id']}/report")

    assert response.json()["facts"] == plan.facts
    assert response.json()["unknowns"] == plan.unknowns


@pytest.mark.parametrize("source", [SourceType.MANUAL, SourceType.JIRA])
def test_source_round_trips_through_storage(source):
    body = {
        "title": "Example",
        "description": "An example report.",
        "source": source.value,
    }
    with TestClient(app) as client:
        created = client.post("/api/v1/investigations", json=body)
        report = client.get(f"/api/v1/investigations/{created.json()['id']}/report")

    assert created.status_code == 201
    assert report.status_code == 200
