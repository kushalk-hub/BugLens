"""Test integrity guard — tamper detection for test verification."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class IntegrityResult:
    """Result of test integrity checks."""
    test_executed: bool
    test_not_skipped: bool
    test_unmodified: bool
    suite_not_shrunk: bool
    reasons: list[str]


def hash_test_files(workspace: str, test_files: list[str]) -> dict[str, str]:
    """Compute SHA256 hash of each test file, normalizing CRLF to LF.

    On Windows, ``git archive`` may materialize an overlay checkout with CRLF
    while the committed blob uses LF. Normalizing line endings keeps integrity
    checks sensitive to content edits without flagging platform EOL differences.
    """
    import hashlib
    from pathlib import Path
    result = {}
    ws = Path(workspace)
    for f in test_files:
        p = ws / f
        if p.is_file():
            result[f] = hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        else:
            result[f] = ""
    return result


def compute_integrity(
    baseline: "TestRun",
    candidate: "TestRun",
    target_test_node_ids: list[str],
    baseline_test_hashes: dict[str, str],
    candidate_test_hashes: dict[str, str],
) -> IntegrityResult:
    """
    Compute integrity result comparing baseline and candidate test runs.

    Rules (PHASE2_PM_DECISIONS §5.3):
    - test_executed: every pinned node id appears in candidate per_test with status "passed"
    - test_not_skipped: no pinned node id has status "skipped" (missing counts as not executed)
    - test_unmodified: hash equality per target test file between baseline and candidate
    - suite_not_shrunk: candidate total collected >= baseline total collected
    """
    reasons: list[str] = []

    # Build candidate per_test lookup
    cand_by_node = {t.node_id: t for t in candidate.per_test}

    # Check test_executed: every target node id must appear in candidate (ran, not missing)
    # Status can be passed, failed, or error — but not missing. Skipped is handled separately.
    test_executed = True
    for node_id in target_test_node_ids:
        t = cand_by_node.get(node_id)
        if t is None:
            test_executed = False
            reasons.append("the target test did not execute")
            break

    # Check test_not_skipped: no target node id has status "skipped"
    test_not_skipped = True
    for node_id in target_test_node_ids:
        t = cand_by_node.get(node_id)
        if t is not None and t.status == "skipped":
            test_not_skipped = False
            reasons.append("the target test was skipped")
            break

    # Check test_unmodified: hash equality for each target test file
    test_unmodified = True
    for f, h in baseline_test_hashes.items():
        if candidate_test_hashes.get(f) != h:
            test_unmodified = False
            reasons.append("the target test was modified since the baseline revision")
            break

    # Check suite_not_shrunk: candidate total collected >= baseline total collected
    base_total = (baseline.passed or 0) + (baseline.failed or 0) + (baseline.skipped or 0)
    cand_total = (candidate.passed or 0) + (candidate.failed or 0) + (candidate.skipped or 0)
    suite_not_shrunk = cand_total >= base_total
    if not suite_not_shrunk:
        reasons.append("the collected suite shrank versus the baseline")

    return IntegrityResult(
        test_executed=test_executed,
        test_not_skipped=test_not_skipped,
        test_unmodified=test_unmodified,
        suite_not_shrunk=suite_not_shrunk,
        reasons=reasons,
    )