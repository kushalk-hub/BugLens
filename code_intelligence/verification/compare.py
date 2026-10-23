"""Baseline vs candidate comparison — composes integrity + verdict."""

from __future__ import annotations

from code_intelligence.verification.test_integrity import compute_integrity, IntegrityResult
from code_intelligence.verification.verdict import VerificationFacts, decide, VerdictPolicy
from code_intelligence.verification.policy import VerdictPolicy
from shared.enums.status import VerificationStatus
from shared.api_contracts.models import TestRun


def compare_runs(
    baseline: TestRun,
    candidate: TestRun,
    policy: VerdictPolicy,
    target_test_node_ids: list[str],
    baseline_test_hashes: dict[str, str],
    candidate_test_hashes: dict[str, str],
    *,
    same_command: bool,
    same_policy: bool,
) -> "ComparisonResult":
    """
    Compare baseline and candidate test runs to produce a verdict.

    This is the main entry point for verification: it computes integrity,
    builds VerificationFacts, and applies the deterministic verdict policy.
    """
    # Compute integrity
    integrity = compute_integrity(
        baseline, candidate,
        target_test_node_ids,
        baseline_test_hashes,
        candidate_test_hashes,
    )
    
    # Determine if target test passed in candidate
    target_passed = False
    if candidate.per_test:
        cand_by_node = {t.node_id: t for t in candidate.per_test}
        for node_id in target_test_node_ids:
            t = cand_by_node.get(node_id)
            if t is not None and t.status == "passed":
                target_passed = True
                break
    
    # Build facts for verdict
    facts = VerificationFacts(
        baseline_outcome=baseline.outcome.value,
        candidate_outcome=candidate.outcome.value,
        target_passed=target_passed,
        integrity_all_true=all([
            integrity.test_executed,
            integrity.test_not_skipped,
            integrity.test_unmodified,
            integrity.suite_not_shrunk,
        ]),
        same_command=same_command,
        same_policy=same_policy,
    )
    
    verdict = decide(facts, policy)
    
    return ComparisonResult(
        verdict=verdict,
        integrity=integrity,
        policy_version=policy.version,
        reasons=integrity.reasons,
    )


class ComparisonResult:
    """Result of baseline vs candidate comparison."""
    def __init__(
        self,
        verdict: VerificationStatus,
        integrity: IntegrityResult,
        policy_version: str,
        reasons: list[str],
    ):
        self.verdict = verdict
        self.integrity = integrity
        self.policy_version = policy_version
        self.reasons = reasons