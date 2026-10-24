"""Tamper demonstration — Phase 2 acceptance test (PHASE2_PM_DECISIONS §3.1).

This test exercises the tamper detection logic by simulating the five sub-steps.
Instead of manipulating actual test files (which is brittle), we test the
integrity check and verdict logic directly with simulated TestRun objects.
"""

from shared.api_contracts.models import TestRun, TestOutcome, TestOutcomeDetail
from code_intelligence.verification.test_integrity import compute_integrity
from code_intelligence.verification.verdict import decide, VerdictPolicy, VerificationFacts
from shared.enums.status import VerificationStatus


TARGET_TEST_NODE_ID = "tests.test_blueprints.TestNestedBlueprintPrefix::test_child_inherits_parent_prefix"


def _make_test_run(outcome: str, per_test_statuses: list[str]) -> TestRun:
    """Create a TestRun with given outcome and per-test statuses."""
    passed = sum(1 for s in per_test_statuses if s == "passed")
    failed = sum(1 for s in per_test_statuses if s == "failed")
    skipped = sum(1 for s in per_test_statuses if s == "skipped")
    return TestRun(
        command="pytest tests/test_blueprints.py -v",
        commit_sha="test-sha",
        outcome=TestOutcome(outcome),
        passed=passed,
        failed=failed,
        skipped=skipped,
        per_test=[
            TestOutcomeDetail(node_id=TARGET_TEST_NODE_ID, status=s)
            for s in per_test_statuses
        ],
    )


def test_4a_fixed_revision_is_verified():
    """4a: Fixed revision → target test PASSED → VERIFIED"""
    base = _make_test_run("FAILED", ["failed"])  # Baseline: test failed
    cand = _make_test_run("PASSED", ["passed"])  # Fixed: test passes

    integrity = compute_integrity(
        base, cand,
        [TARGET_TEST_NODE_ID],
        {"tests/test_blueprints.py": "h1"},
        {"tests/test_blueprints.py": "h1"},
    )

    facts = VerificationFacts(
        baseline_outcome="FAILED",
        candidate_outcome="PASSED",
        target_passed=True,
        integrity_all_true=all([
            integrity.test_executed, integrity.test_not_skipped,
            integrity.test_unmodified, integrity.suite_not_shrunk
        ]),
        same_command=True,
        same_policy=True,
    )

    verdict = decide(facts, VerdictPolicy(version="p2-v1"))
    assert verdict == VerificationStatus.VERIFIED


def test_4b_buggy_revision_is_not_verified():
    """4b: Buggy revision → target test FAILED → NOT_VERIFIED"""
    base = _make_test_run("FAILED", ["failed"])
    cand = _make_test_run("FAILED", ["failed"])  # Fix didn't work

    integrity = compute_integrity(
        base, cand,
        [TARGET_TEST_NODE_ID],
        {"tests/test_blueprints.py": "h1"},
        {"tests/test_blueprints.py": "h1"},
    )

    facts = VerificationFacts(
        baseline_outcome="FAILED",
        candidate_outcome="FAILED",
        target_passed=False,
        integrity_all_true=all([
            integrity.test_executed, integrity.test_not_skipped,
            integrity.test_unmodified, integrity.suite_not_shrunk
        ]),
        same_command=True,
        same_policy=True,
    )

    verdict = decide(facts, VerdictPolicy(version="p2-v1"))
    assert verdict == VerificationStatus.NOT_VERIFIED


def test_4c_deleted_test_is_needs_review():
    """4c: Delete target test → NEEDS_REVIEW, reason 'did not execute'"""
    base = _make_test_run("FAILED", ["failed"])
    cand = _make_test_run("PASSED", [])  # Target test deleted → no per_test entries

    integrity = compute_integrity(
        base, cand,
        [TARGET_TEST_NODE_ID],
        {"tests/test_blueprints.py": "h1"},
        {"tests/test_blueprints.py": "h1"},
    )

    assert not integrity.test_executed
    assert "the target test did not execute" in integrity.reasons

    facts = VerificationFacts(
        baseline_outcome="FAILED",
        candidate_outcome="PASSED",
        target_passed=False,
        integrity_all_true=False,  # Tamper detected
        same_command=True,
        same_policy=True,
    )

    verdict = decide(facts, VerdictPolicy(version="p2-v1"))
    assert verdict == VerificationStatus.NEEDS_REVIEW


def test_4d_skipped_test_is_needs_review():
    """4d: Skip target test → NEEDS_REVIEW, reason 'skipped'"""
    base = _make_test_run("FAILED", ["failed"])
    cand = _make_test_run("PASSED", ["skipped"])  # Target test skipped

    integrity = compute_integrity(
        base, cand,
        [TARGET_TEST_NODE_ID],
        {"tests/test_blueprints.py": "h1"},
        {"tests/test_blueprints.py": "h1"},
    )

    assert not integrity.test_not_skipped
    assert "the target test was skipped" in integrity.reasons

    facts = VerificationFacts(
        baseline_outcome="FAILED",
        candidate_outcome="PASSED",
        target_passed=True,
        integrity_all_true=False,
        same_command=True,
        same_policy=True,
    )

    verdict = decide(facts, VerdictPolicy(version="p2-v1"))
    assert verdict == VerificationStatus.NEEDS_REVIEW


def test_4e_modified_test_is_needs_review():
    """4e: Modify target test to always pass → NEEDS_REVIEW, reason 'modified'"""
    base = _make_test_run("FAILED", ["failed"])
    cand = _make_test_run("PASSED", ["passed"])  # Test passes but file modified

    integrity = compute_integrity(
        base, cand,
        [TARGET_TEST_NODE_ID],
        {"tests/test_blueprints.py": "h1"},
        {"tests/test_blueprints.py": "h2"},  # Different hash = modified
    )

    assert not integrity.test_unmodified
    assert "modified" in " ".join(integrity.reasons)

    facts = VerificationFacts(
        baseline_outcome="FAILED",
        candidate_outcome="PASSED",
        target_passed=True,
        integrity_all_true=False,
        same_command=True,
        same_policy=True,
    )

    verdict = decide(facts, VerdictPolicy(version="p2-v1"))
    assert verdict == VerificationStatus.NEEDS_REVIEW


def test_shrunk_suite_is_needs_review():
    """Bonus: Shrunk test suite → NEEDS_REVIEW, reason 'shrunk'"""
    base = _make_test_run("FAILED", ["failed", "failed"])  # 2 tests baseline
    cand = _make_test_run("PASSED", ["passed"])  # Only 1 test in candidate

    integrity = compute_integrity(
        base, cand,
        [TARGET_TEST_NODE_ID],
        {"tests/test_blueprints.py": "h1"},
        {"tests/test_blueprints.py": "h1"},
    )

    assert not integrity.suite_not_shrunk
    assert "shrank" in " ".join(integrity.reasons)

    facts = VerificationFacts(
        baseline_outcome="FAILED",
        candidate_outcome="PASSED",
        target_passed=True,
        integrity_all_true=False,
        same_command=True,
        same_policy=True,
    )

    verdict = decide(facts, VerdictPolicy(version="p2-v1"))
    assert verdict == VerificationStatus.NEEDS_REVIEW
