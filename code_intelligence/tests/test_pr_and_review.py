"""Test draft PR creation and review decisions."""

import pytest

from code_intelligence.pr.draft_pr import build_pr_body, DraftPRResult
from code_intelligence.pr.review_decisions import record_review_decision
from shared.enums.status import ReviewDecision
from shared.api_contracts.models import CodeLocation, TestRun, TestOutcome


def test_pr_body_carries_evidence():
    """PR body should include all evidence sections."""
    body = build_pr_body(
        bug="BL-001: Child blueprint does not inherit parent prefix",
        locations=[
            CodeLocation(file_path="src/tinyroute/blueprints.py", symbol="register_blueprint", start_line=17, end_line=29, reason="history hint"),
        ],
        baseline=TestRun(command="pytest", commit_sha="abc", outcome=TestOutcome.FAILED, exit_code=1, passed=0, failed=1, skipped=0, per_test=[]),
        candidate=TestRun(command="pytest", commit_sha="def", outcome=TestOutcome.PASSED, exit_code=0, passed=1, failed=0, skipped=0, per_test=[]),
        impact=None,
        context_pack=None,
        risks=["Potential regression in nested blueprints"],
        limitations=["Synthetic data only"],
    )
    assert "## Bug Report" in body
    assert "BL-001" in body
    assert "## Evidence" in body
    assert "src/tinyroute/blueprints.py" in body
    assert "register_blueprint" in body
    assert "## Risks" in body
    assert "Potential regression" in body
    assert "## Limitations" in body
    assert "Synthetic data only" in body
    assert "BugLens never merges" in body


def test_pr_body_includes_per_test_diff():
    """PR body should include per-test outcome comparison when available."""
    from shared.api_contracts.models import TestOutcomeDetail

    baseline = TestRun(
        command="pytest", commit_sha="abc", outcome=TestOutcome.FAILED,
        exit_code=1, passed=0, failed=1, skipped=0,
        per_test=[TestOutcomeDetail(node_id="tests/test_foo.py::test_a", status="failed")]
    )
    candidate = TestRun(
        command="pytest", commit_sha="def", outcome=TestOutcome.PASSED,
        exit_code=0, passed=1, failed=0, skipped=0,
        per_test=[TestOutcomeDetail(node_id="tests/test_foo.py::test_a", status="passed")]
    )

    body = build_pr_body(
        bug="Test bug",
        locations=[],
        baseline=baseline,
        candidate=candidate,
        impact=None,
        context_pack=None,
        risks=[],
        limitations=[],
    )
    assert "## Per-Test Outcome Comparison" in body
    assert "test_a" in body
    assert "failed" in body
    assert "passed" in body


def test_pr_body_includes_impact_report():
    """PR body should include impact report when provided."""
    from code_intelligence.change_impact.models import ImpactEdge, ImpactReport

    impact = ImpactReport(
        direct=[ImpactEdge(src="A", dst="B", edge_type="calls", source="derived_ts", confidence=0.9, graph_version="sha", evidence_id=None, depth=1)],
        transitive=[ImpactEdge(src="B", dst="C", edge_type="calls", source="derived_ts", confidence=0.7, graph_version="sha", evidence_id=None, depth=2)],
        affected_tests=["test_A", "test_B"],
        disclaimer="Absence of an edge is not evidence of absence.",
    )

    body = build_pr_body(
        bug="Test bug",
        locations=[],
        baseline=None,
        candidate=None,
        impact=impact,
        context_pack=None,
        risks=[],
        limitations=[],
    )
    assert "## Change Impact Analysis" in body
    assert "Direct Impact" in body
    assert "Transitive Impact" in body
    assert "A" in body and "B" in body
    assert "Absence of an edge" in body
    assert "test_A" in body


def test_draft_pr_result_always_draft():
    """DraftPRResult should always have draft=True, merged=False."""
    r = DraftPRResult(pr_url="https://github.com/owner/repo/pull/1", pr_number=1)
    assert r.draft is True
    assert r.merged is False


@pytest.mark.skipif(
    True,  # Skip by default - requires PostgreSQL
    reason="Requires PostgreSQL connection"
)
def test_record_review_decision(db_conn):
    """Review decision should persist to database."""
    record_review_decision(
        db_conn,
        investigation_id="inv-1",
        decision=ReviewDecision.APPROVED,
        reviewer="reviewer-a",
        notes="Looks good",
        policy_version="p2-v1",
    )

    with db_conn.cursor() as cur:
        cur.execute("SELECT * FROM review_decisions WHERE investigation_id='inv-1'")
        rows = cur.fetchall()
        assert len(rows) == 1
        assert rows[0]["decision"] == "APPROVED"
        assert rows[0]["reviewer"] == "reviewer-a"
        assert rows[0]["notes"] == "Looks good"
        assert rows[0]["policy_version"] == "p2-v1"
