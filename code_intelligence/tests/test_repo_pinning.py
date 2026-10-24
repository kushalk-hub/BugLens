"""Test pinned revision overlay checkout."""

import subprocess
from pathlib import Path


def test_checkout_revision_isolates_host_checkout():
    import os
    os.environ["SAMPLE_REPO_PATH"] = "sample_repo"
    from code_intelligence.repository.repo import (
        open_repository, checkout_revision, current_sha,
    )
    repo = open_repository("sample_repo")
    host_sha = current_sha(repo)
    ws = checkout_revision(repo, "0531668")  # buggy-baseline commit
    assert (Path(ws) / "src" / "tinyroute").is_dir()
    # host checkout working tree must be unchanged (ignore untracked like __pycache__)
    assert subprocess.run(["git", "-C", "sample_repo", "status", "--porcelain", "--untracked-files=no"],
                          capture_output=True, text=True).stdout.strip() == ""
    assert host_sha  # non-empty


def test_verify_commit_rejects_unknown_sha():
    from code_intelligence.repository.repo import open_repository, verify_commit
    repo = open_repository("sample_repo")
    assert verify_commit(repo, "0531668") is True
    assert verify_commit(repo, "0000000000000000000000000000000000000000") is False
