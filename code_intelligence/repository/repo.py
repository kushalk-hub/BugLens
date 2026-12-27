"""Repository handle for pinned-revision operations."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass
class RepositoryHandle:
    """Handle to a repository with overlay checkout support."""
    root: Path
    worktree_root: Path | None = None


def open_repository(path: str) -> RepositoryHandle:
    """Open a repository at the given path."""
    root = Path(path).resolve()
    if not root.is_dir():
        raise ValueError(f"Repository not found: {root}")
    if not (root / ".git").exists():
        raise ValueError(f"Not a git repository: {root}")
    return RepositoryHandle(root=root)


def verify_commit(handle: RepositoryHandle, sha: str) -> bool:
    """Verify that a commit exists in the repository."""
    try:
        subprocess.run(
            ["git", "-C", str(handle.root), "rev-parse", "--verify", f"{sha}^{{commit}}"],
            capture_output=True,
            check=True,
        )
        return True
    except subprocess.CalledProcessError:
        return False


def current_sha(handle: RepositoryHandle) -> str:
    """Get the current HEAD commit SHA."""
    result = subprocess.run(
        ["git", "-C", str(handle.root), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def checkout_revision(handle: RepositoryHandle, sha: str) -> Path:
    """
    Create an overlay checkout of the repository at the given revision.

    Uses a temporary directory with the working tree copied from the revision.
    The host checkout is never mutated.
    """
    if not verify_commit(handle, sha):
        raise ValueError(f"Commit not found: {sha}")

    # Create a temporary directory for the overlay
    overlay_root = Path(tempfile.mkdtemp(prefix=f"buglens-{handle.root.name}-"))

    # Use git archive to extract the revision into the overlay
    result = subprocess.run(
        ["git", "-C", str(handle.root), "archive", sha, "--format=tar"],
        capture_output=True,
        check=True,
    )
    import tarfile
    import io
    with tarfile.open(fileobj=io.BytesIO(result.stdout), mode="r|") as tar:
        tar.extractall(overlay_root, filter="data")

    # Initialize git in the overlay so it is a valid git repository for
    # patch application and the allowlisted test runner.
    subprocess.run(["git", "init"], cwd=str(overlay_root), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "BugLens"], cwd=str(overlay_root), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "bot@buglens.dev"], cwd=str(overlay_root), check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=str(overlay_root), check=True, capture_output=True)
    subprocess.run(["git", "commit", "--allow-empty", "-m", f"revision-{sha}"], cwd=str(overlay_root), check=True, capture_output=True)

    # Return the overlay path
    handle.worktree_root = overlay_root
    return overlay_root