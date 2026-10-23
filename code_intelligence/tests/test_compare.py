"""Test baseline vs candidate comparison."""

from shared.api_contracts.models import TestRun, TestOutcome, TestOutcomeDetail
from code_intelligence.verification.policy import VerdictPolicy
from code_intelligence.verification.verdict import VerificationFacts, decide
from code_intelligence.verification.test_integrity import compute_integrity, hash_test_files
from code_intelligence.verification.compare import compare_runs
from shared.enums.status import VerificationStatus


def _run(statuses: list[str]) -> TestRun:
    total = len(statuses)
    passed = sum(1 for s in statuses if s == "passed")
    failed = sum(1 for s in statuses if s == "failed")
    skipped = sum(1 for s in statuses if s == "skipped")
    outcome = TestOutcome.PASSED if failed == 0 else TestOutcome.FAILED
    return TestRun(command="pytest", commit_sha="x", outcome=outcome, passed=passed,
                   failed=failed, skipped=skipped,
                   per_test=[TestOutcomeDetail(node_id=f"t::{i}", status=s) for i, s in enumerate(statuses)])


def test_compare_produces_verified_from_clean_pair():
    target_test_node_ids = ["t::0"]
    baseline_test_hashes = {"tests/test_blueprints.py": "h"}
    candidate_test_hashes = {"tests/test_blueprints.py": "h"}
    
    base = _run(["failed"])
    cand = _run(["passed"])
    
    result = compare_runs(
        baseline=base, candidate=cand,
        policy=VerdictPolicy(version="p2-v1"),
        target_test_node_ids=target_test_node_ids,
        baseline_test_hashes=baseline_test_hashes,
        candidate_test_hashes=candidate_test_hashes,
        same_command=True, same_policy=True
    )
    assert result.verdict == VerificationStatus.VERIFIED
    assert result.policy_version == "p2-v1"
    assert result.integrity.test_executed is True
    assert result.integrity.test_not_skipped is True
    assert result.integrity.test_unmodified is True
    assert result.integrity.suite_not_shrunk is True


def test_compare_detects_tamper_as_needs_review():
    target_test_node_ids = ["t::0"]
    baseline_test_hashes = {"tests/test_blueprints.py": "h1"}
    candidate_test_hashes = {"tests/test_blueprints.py": "h2"}
    
    base = _run(["failed"])
    cand = _run(["passed"])
    
    result = compare_runs(
        baseline=base, candidate=cand,
        policy=VerdictPolicy(version="p2-v1"),
        target_test_node_ids=target_test_node_ids,
        baseline_test_hashes=baseline_test_hashes,
        candidate_test_hashes=candidate_test_hashes,
        same_command=True, same_policy=True
    )
    assert result.verdict == VerificationStatus.NEEDS_REVIEW
    assert "modified" in " ".join(result.reasons)


def test_compare_detects_shrunk_suite():
    target_test_node_ids = ["t::0"]
    baseline_test_hashes = {"tests/test_blueprints.py": "h"}
    candidate_test_hashes = {"tests/test_blueprints.py": "h"}
    
    base = _run(["failed", "failed"])
    cand = _run(["passed"])
    
    result = compare_runs(
        baseline=base, candidate=cand,
        policy=VerdictPolicy(version="p2-v1"),
        target_test_node_ids=target_test_node_ids,
        baseline_test_hashes=baseline_test_hashes,
        candidate_test_hashes=candidate_test_hashes,
        same_command=True, same_policy=True
    )
    assert result.verdict == VerificationStatus.NEEDS_REVIEW
    assert "shrank" in " ".join(result.reasons).lower()


def test_compare_blocked_on_inconclusive():
    target_test_node_ids = ["tests/test_blueprints.py::TestNestedBlueprintPrefix::test_child_inherits_parent_prefix"]
    baseline_test_hashes = {"tests/test_blueprints.py": "h"}
    candidate_test_hashes = {"tests/test_blueprints.py": "h"}
    
    base = _run(["failed"])
    from shared.api_contracts.models import TestRun, TestOutcome, TestOutcomeDetail
    cand = TestRun(
        command="pytest", commit_sha="x", outcome=TestOutcome.INCONCLUSIVE,
        passed=0, failed=0, skipped=0,
        per_test=[]
    )
    
    result = compare_runs(
        baseline=base, candidate=cand,
        policy=VerdictPolicy(version="p2-v1"),
        target_test_node_ids=target_test_node_ids,
        baseline_test_hashes=baseline_test_hashes,
        candidate_test_hashes=candidate_test_hashes,
        same_command=True, same_policy=True
    )
    assert result.verdict == VerificationStatus.BLOCKED