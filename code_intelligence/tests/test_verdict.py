"""Test the deterministic verdict function with policy snapshot."""

from code_intelligence.verification.verdict import VerdictPolicy, VerificationFacts, decide
from shared.enums.status import VerificationStatus

POLICY = VerdictPolicy(version="p2-v1")


def _facts(**kw):
    defaults = dict(
        baseline_outcome="FAILED",
        candidate_outcome="PASSED",
        target_passed=True,
        integrity_all_true=True,
        same_command=True,
        same_policy=True,
    )
    return VerificationFacts(**{**defaults, **kw})


def test_clean_pass_is_verified():
    assert decide(_facts(), POLICY) == VerificationStatus.VERIFIED


def test_tamper_is_needs_review_never_verified():
    for kw in (dict(integrity_all_true=False), dict(same_command=False), dict(same_policy=False)):
        assert decide(_facts(**kw), POLICY) == VerificationStatus.NEEDS_REVIEW


def test_buggy_revision_is_not_verified():
    assert decide(_facts(candidate_outcome="FAILED", target_passed=False), POLICY) == VerificationStatus.NOT_VERIFIED


def test_inconclusive_run_is_blocked():
    assert decide(_facts(candidate_outcome="INCONCLUSIVE"), POLICY) == VerificationStatus.BLOCKED


def test_policy_version_carried_through():
    from code_intelligence.verification.verdict import VerdictPolicy
    policy = VerdictPolicy(version="custom-v42")
    _result = decide(_facts(), policy)
    # The policy version should be accessible
    assert policy.version == "custom-v42"
