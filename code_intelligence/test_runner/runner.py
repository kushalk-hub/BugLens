"""Bounded runner for the fixed sample-repository test command."""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from code_intelligence.test_runner.allowlist import validate_test_command
from shared.api_contracts.models import TestRun
from shared.enums.status import TestOutcome


def run_tests(repo_root: str | Path, command: str, commit_sha: str = "") -> TestRun:
    started = datetime.now(UTC)
    timer = time.monotonic()
    valid, error = validate_test_command(command)
    if not valid:
        return TestRun(command=command, commit_sha=commit_sha, outcome=TestOutcome.INCONCLUSIVE,
            duration_ms=int((time.monotonic() - timer) * 1000), error=error,
            started_at=started, finished_at=datetime.now(UTC))
    tokens = command.split()
    root = Path(repo_root).resolve()
    if not root.is_dir() or not (root / "tests" / "test_blueprints.py").is_file():
        raise ValueError("Configured sample repository is unavailable")
    try:
        result = subprocess.run(
            [sys.executable, "-m", *tokens],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=min(60, max(1, int(os.getenv("TEST_TIMEOUT_SECONDS", "60")))),
            check=False,
        )
        out = result.stdout[-20000:]
        err = result.stderr[-20000:]
        counts = re.search(r"(\d+) passed(?:, (\d+) failed)?(?:, (\d+) skipped)?", out)
        outcome = TestOutcome.PASSED if result.returncode == 0 else TestOutcome.FAILED
        return TestRun(
            command=command,
            commit_sha=commit_sha,
            outcome=outcome,
            exit_code=result.returncode,
            passed=int(counts.group(1)) if counts else None,
            failed=int(counts.group(2) or 0) if counts else None,
            skipped=int(counts.group(3) or 0) if counts else None,
            duration_ms=int((time.monotonic() - timer) * 1000),
            stdout=out,
            stderr=err,
            started_at=started,
            finished_at=datetime.now(UTC),
        )
    except subprocess.TimeoutExpired as exc:
        return TestRun(
            command=command,
            commit_sha=commit_sha,
            outcome=TestOutcome.INCONCLUSIVE,
            duration_ms=int((time.monotonic() - timer) * 1000),
            stdout=str(exc.stdout or "")[-20000:],
            stderr=str(exc.stderr or "")[-20000:],
            error="Test command timed out.",
            started_at=started,
            finished_at=datetime.now(UTC),
        )
