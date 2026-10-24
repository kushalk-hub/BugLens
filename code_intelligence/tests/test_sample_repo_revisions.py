"""Test that sample_repo has two clean revisions for BL-001."""

import subprocess
from pathlib import Path


def test_sample_repo_has_two_clean_revisions():
    root = Path("sample_repo").resolve()
    log = subprocess.run(
        ["git", "-C", str(root), "log", "--oneline"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "buggy-baseline" in log
    assert "fix/bl-001" in log
    # Check only tracked files for modifications (ignore untracked like __pycache__)
    status = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain", "--untracked-files=no"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert status.strip() == ""
