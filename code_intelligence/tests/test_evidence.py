"""Tests for evidence extraction."""

from code_intelligence.evidence.extract import extract_evidence
from shared.api_contracts.models import (
    CodeLocation,
    HistoryMatch,
    InvestigationCreateRequest,
    TestOutcome,
    TestRun,
)


def test_extract_evidence_combines_locations_and_tests():
    """extract_evidence combines code locations and test runs into structured evidence."""
    locs = [
        CodeLocation(
            file_path="sample_repo/src/tinyroute/blueprints.py",
            symbol="register_blueprint",
            start_line=17,
            end_line=29,
            reason="history hint; not proof",
        )
    ]
    tests = [
        TestRun(
            command="pytest sample_repo/tests/test_blueprints.py -v",
            commit_sha="abc123",
            outcome=TestOutcome.FAILED,
            exit_code=1,
            passed=0,
            failed=1,
            skipped=0,
            duration_ms=100,
        )
    ]
    bug = InvestigationCreateRequest(
        title="Child blueprint does not inherit parent prefix",
        description="register_blueprint loses /shop prefix, /items instead of /shop/items",
    )
    hist = [
        HistoryMatch(
            record_id="1",
            title="Prefix bug in blueprints",
            affected_files=["sample_repo/src/tinyroute/blueprints.py"],
        )
    ]
    
    evidence = extract_evidence(locs, tests, bug, hist)
    
    assert evidence.code_locations == locs
    assert evidence.test_runs == tests
    assert evidence.history_matches == hist
    assert "register_blueprint" in evidence.summary
    assert "FAILED" in evidence.summary


def test_extract_evidence_handles_empty_lists():
    """extract_evidence handles empty lists gracefully."""
    bug = InvestigationCreateRequest(title="x", description="y")
    
    evidence = extract_evidence([], [], bug, [])
    
    assert evidence.code_locations == []
    assert evidence.test_runs == []
    assert evidence.history_matches == []
    assert "No code locations" in evidence.summary or "No test runs" in evidence.summary


def test_extract_evidence_summary_includes_key_info():
    """Summary includes key information from evidence."""
    locs = [
        CodeLocation(file_path="a.py", symbol="func1", start_line=1, end_line=10),
        CodeLocation(file_path="b.py", symbol="func2", start_line=5, end_line=15),
    ]
    tests = [
        TestRun(
            command="pytest",
            commit_sha="a",
            outcome=TestOutcome.PASSED,
            exit_code=0,
            passed=5,
            failed=0,
        ),
        TestRun(
            command="pytest",
            commit_sha="b",
            outcome=TestOutcome.FAILED,
            exit_code=1,
            passed=2,
            failed=1,
        ),
    ]
    bug = InvestigationCreateRequest(title="test", description="desc")
    
    evidence = extract_evidence(locs, tests, bug, [])
    
    summary = evidence.summary
    assert "2 code location" in summary
    assert "func1" in summary or "func2" in summary
    assert "PASSED" in summary
    assert "FAILED" in summary