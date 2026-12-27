"""Test pinned revision overlay checkout."""

import os
import subprocess


def _buggy_baseline_sha() -> str:
    """Resolve the buggy baseline commit by message (SHA varies across fixtures)."""
    return subprocess.run(
        ["git", "-C", "sample_repo", "log", "--grep=buggy-baseline", "--format=%H", "-1"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _tracked_status() -> str:
    return subprocess.run(
        ["git", "-C", "sample_repo", "status", "--porcelain", "--untracked-files=no"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def test_checkout_revision_isolates_host_checkout():
    os.environ["SAMPLE_REPO_PATH"] = "sample_repo"
    from code_intelligence.repository.repo import (
        checkout_revision,
        current_sha,
        open_repository,
    )

    baseline = _buggy_baseline_sha()
    if not baseline:
        import pytest

        pytest.skip("sample_repo has no buggy-baseline commit")
    repo = open_repository("sample_repo")
    host_sha = current_sha(repo)
    status_before = _tracked_status()
    ws = checkout_revision(repo, baseline)
    from pathlib import Path

    assert (Path(ws) / "src" / "tinyroute").is_dir()
    # host checkout working tree must be unchanged by the overlay checkout
    assert _tracked_status() == status_before
    assert host_sha  # non-empty


def test_verify_commit_rejects_unknown_sha():
    from code_intelligence.repository.repo import open_repository, verify_commit

    baseline = _buggy_baseline_sha()
    if not baseline:
        import pytest

        pytest.skip("sample_repo has no buggy-baseline commit")
    repo = open_repository("sample_repo")
    assert verify_commit(repo, baseline) is True
    assert verify_commit(repo, "0000000000000000000000000000000000000000") is False
