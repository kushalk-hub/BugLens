"""Deterministic verdict function — pure logic, no LLM."""

from __future__ import annotations

from dataclasses import dataclass

from code_intelligence.verification.policy import VerdictPolicy
from shared.enums.status import VerificationStatus


@dataclass(frozen=True)
class VerificationFacts:
    """Validated facts fed to the verdict function."""
    baseline_outcome: str  # "PASSED", "FAILED", "INCONCLUSIVE"
    candidate_outcome: str  # "PASSED", "FAILED", "INCONCLUSIVE"
    target_passed: bool  # did the specific target test pass?
    integrity_all_true: bool  # all four integrity flags true
    same_command: bool  # same declared command used
    same_policy: bool  # same policy version used


def decide(facts: VerificationFacts, policy: VerdictPolicy) -> VerificationStatus:
    """
    Deterministic verdict from validated facts and policy snapshot.

    Decision table (strict):
    - VERIFIED: candidate PASSED ∧ target passed ∧ integrity all true ∧ same command ∧ same policy
    - NOT_VERIFIED: baseline FAILED ∧ candidate FAILED (fix did not work)
    - NEEDS_REVIEW: any integrity flag false, or command/policy mismatch, or target test did not pass
    - BLOCKED: run could not execute (timeout, repo missing, sandbox down) → INCONCLUSIVE outcome
    """
    # Blocked: run could not execute
    if facts.candidate_outcome == "INCONCLUSIVE":
        return VerificationStatus.BLOCKED

    # Not verified: fix did not work (candidate still fails)
    if facts.candidate_outcome == "FAILED":
        return VerificationStatus.NOT_VERIFIED

    # Candidate passed — now check integrity and policy
    # Tampering or missing target test → NEEDS_REVIEW (not NOT_VERIFIED)
    if not facts.integrity_all_true:
        return VerificationStatus.NEEDS_REVIEW

    # Target test must pass
    if not facts.target_passed:
        return VerificationStatus.NEEDS_REVIEW

    if policy.require_same_command and not facts.same_command:
        return VerificationStatus.NEEDS_REVIEW

    if policy.require_untampered_target and not facts.same_policy:
        return VerificationStatus.NEEDS_REVIEW

    # All checks pass
    return VerificationStatus.VERIFIED
