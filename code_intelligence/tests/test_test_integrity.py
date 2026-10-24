"""Test the test-integrity guard (tamper detection)."""

from shared.api_contracts.models import TestRun, TestOutcome, TestOutcomeDetail


def _run(statuses: list[str]) -> TestRun:
    _total = len(statuses)
    passed = sum(1 for s in statuses if s == "passed")
    failed = sum(1 for s in statuses if s == "failed")
    skipped = sum(1 for s in statuses if s == "skipped")
    outcome = TestOutcome.PASSED if failed == 0 else TestOutcome.FAILED
    return TestRun(command="pytest", commit_sha="x", outcome=outcome, passed=passed,
                   failed=failed, skipped=skipped,
                   per_test=[TestOutcomeDetail(node_id=f"t::{i}", status=s) for i, s in enumerate(statuses)])


def test_integrity_detects_deleted_test():
    from code_intelligence.verification.test_integrity import compute_integrity
    base, cand = _run(["failed"]), _run([])
    r = compute_integrity(base, cand, ["t::0"], {"f.py": "h1"}, {"f.py": "h1"})
    assert r.test_executed is False
    assert "the target test did not execute" in r.reasons


def test_integrity_detects_skipped_test():
    from code_intelligence.verification.test_integrity import compute_integrity
    base, cand = _run(["failed"]), _run(["skipped"])
    r = compute_integrity(base, cand, ["t::0"], {"f.py": "h1"}, {"f.py": "h1"})
    assert r.test_not_skipped is False
    assert "the target test was skipped" in r.reasons


def test_integrity_detects_modified_test():
    from code_intelligence.verification.test_integrity import compute_integrity
    base, cand = _run(["failed"]), _run(["passed"])
    r = compute_integrity(base, cand, ["t::0"], {"f.py": "h1"}, {"f.py": "h2"})
    assert r.test_unmodified is False
    assert "modified" in " ".join(r.reasons)


def test_integrity_detects_shrunk_suite():
    from code_intelligence.verification.test_integrity import compute_integrity
    base, cand = _run(["failed", "failed"]), _run(["passed"])
    r = compute_integrity(base, cand, ["t::0"], {"f.py": "h1"}, {"f.py": "h1"})
    assert r.suite_not_shrunk is False


def test_integrity_passes_clean_case():
    from code_intelligence.verification.test_integrity import compute_integrity
    base, cand = _run(["failed"]), _run(["passed"])
    r = compute_integrity(base, cand, ["t::0"], {"f.py": "h1"}, {"f.py": "h1"})
    assert all([r.test_executed, r.test_not_skipped, r.test_unmodified, r.suite_not_shrunk])
    assert r.reasons == []


def test_integrity_multiple_target_tests():
    from code_intelligence.verification.test_integrity import compute_integrity
    base = _run(["failed", "failed"])
    cand = _run(["passed", "failed"])
    r = compute_integrity(base, cand, ["t::0", "t::1"], {"f.py": "h1"}, {"f.py": "h1"})
    assert r.test_executed is True  # both executed
    assert r.test_not_skipped is True
    assert r.test_unmodified is True
    assert r.suite_not_shrunk is True
    assert r.reasons == []
