
from shared.api_contracts.models import (
    DraftPRResponse,
    ImpactAnalysisResponse,
    PatchProposalResponse,
    ReportResponse,
    ReviewDecisionResponse,
    VerificationResponse,
)
from shared.enums.status import ReviewDecision, VerificationStatus


def test_verify_endpoint_blocked_when_repo_unavailable(client):
    created = client.post(
        "/api/v1/investigations",
        json={"title": "Test bug", "description": "Repo unavailable test"},
    )
    inv_id = created.json()["id"]

    res = client.post(f"/api/v1/investigations/{inv_id}/verify", json={})
    assert res.status_code == 200
    data = VerificationResponse.model_validate(res.json())
    assert data.verdict == VerificationStatus.BLOCKED
    assert any("unavailable" in r.lower() for r in data.reasons)


def test_verify_endpoint_with_sample_repo_revisions(client, monkeypatch):
    monkeypatch.setenv("SAMPLE_REPO_PATH", "sample_repo")
    created = client.post(
        "/api/v1/investigations",
        json={"title": "BL-001 blueprint prefix", "description": "Child blueprint prefix"},
    )
    inv_id = created.json()["id"]

    # Verify candidate revision a95eca7 vs baseline
    res = client.post(
        f"/api/v1/investigations/{inv_id}/verify",
        json={"candidate_sha": "fixed"},
    )
    assert res.status_code == 200
    data = VerificationResponse.model_validate(res.json())
    assert data.verdict == VerificationStatus.VERIFIED
    assert data.integrity is not None
    assert data.integrity["test_executed"] is True
    assert data.integrity["test_not_skipped"] is True
    assert data.integrity["test_unmodified"] is True
    assert data.integrity["suite_not_shrunk"] is True


def test_patch_proposal_endpoint(client, monkeypatch):
    monkeypatch.setenv("SAMPLE_REPO_PATH", "sample_repo")
    created = client.post(
        "/api/v1/investigations",
        json={"title": "BL-001 blueprint prefix", "description": "Fix url_prefix inheritance"},
    )
    inv_id = created.json()["id"]

    res = client.post(
        f"/api/v1/investigations/{inv_id}/propose",
        json={},
    )
    assert res.status_code == 200
    data = PatchProposalResponse.model_validate(res.json())
    assert data.ran_tests is False
    assert len(data.diff) > 0
    assert "url_prefix" in data.diff


def test_impact_analysis_endpoint(client):
    created = client.post(
        "/api/v1/investigations",
        json={"title": "BL-001", "description": "Child blueprint prefix"},
    )
    inv_id = created.json()["id"]

    res = client.get(f"/api/v1/investigations/{inv_id}/impact")
    assert res.status_code == 200
    data = ImpactAnalysisResponse.model_validate(res.json())
    assert "Absence of an edge is not evidence of absence." in data.disclaimer


def test_review_decision_and_draft_pr_flow(client):
    created = client.post(
        "/api/v1/investigations",
        json={"title": "BL-001 fix", "description": "Child blueprint inheritance"},
    )
    inv_id = created.json()["id"]

    # PR creation is blocked before approval
    blocked_pr = client.post(f"/api/v1/investigations/{inv_id}/draft-pr", json={})
    assert blocked_pr.status_code == 409

    # Record approval
    review_res = client.post(
        f"/api/v1/investigations/{inv_id}/review",
        json={
            "decision": "APPROVED",
            "reviewer": "maintainer@example.com",
            "notes": "Verified against test suite.",
        },
    )
    assert review_res.status_code == 200
    rev_data = ReviewDecisionResponse.model_validate(review_res.json())
    assert rev_data.decision == ReviewDecision.APPROVED

    # PR creation is attempted; in environments without GitHub CLI/auth it must fail honestly (no fake PR URL).
    pr_res = client.post(f"/api/v1/investigations/{inv_id}/draft-pr", json={})
    assert pr_res.status_code == 503
    body = pr_res.json()
    assert body["error"]["code"] == "UPSTREAM_ERROR"
    assert "not created" in body["error"]["message"].lower()

    # Check report carries review decision
    report_res = client.get(f"/api/v1/investigations/{inv_id}/report")
    assert report_res.status_code == 200
    report = ReportResponse.model_validate(report_res.json())
    assert report.review_decision == ReviewDecision.APPROVED
