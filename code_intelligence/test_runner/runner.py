"""Bounded runner for the fixed sample-repository test command."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from code_intelligence.test_runner.allowlist import validate_test_command
from code_intelligence.test_runner.junit_parser import parse_junit_xml
from shared.api_contracts.models import TestRun, TestOutcomeDetail
from shared.enums.status import TestOutcome


def _parse_pytest_summary(stdout: str) -> tuple[int | None, int | None, int | None]:
    """Extract ``(passed, failed, skipped)`` counts from a pytest summary line.

    pytest writes ``5 passed, 1 failed, 1 skipped in 0.10s`` — but an all-fail
    run writes ``2 failed`` with no ``passed`` token at all, so each count is
    searched independently. A missing summary line yields ``(None, None, None)``.
    """

    summary = re.search(r"\d+(?: failed| passed)[^\n]*in [\d.]+s", stdout)
    if not summary:
        return (None, None, None)
    line = summary.group(0)
    passed = re.search(r"(\d+) passed", line)
    failed = re.search(r"(\d+) failed", line)
    skipped = re.search(r"(\d+) skipped", line)
    # pytest omits zero-valued counts from the summary line entirely
    # ("2 failed, 1 warning" has no passed/skipped token), so a summary that
    # matched but lacks a token means that count is zero.
    p = int(passed.group(1)) if passed else 0
    f = int(failed.group(1)) if failed else 0
    s = int(skipped.group(1)) if skipped else 0
    return (p, f, s)


def run_tests(repo_root: str | Path, command: str, commit_sha: str = "") -> TestRun:
    allowed, reason = validate_test_command(command)
    if not allowed:
        return TestRun(command=command, commit_sha=commit_sha, outcome=TestOutcome.INCONCLUSIVE,
            error=f"Command not allowed by allowlist: {reason}",
            started_at=datetime.now(UTC), finished_at=datetime.now(UTC))
    tokens = command.split()
    root = Path(repo_root).resolve()
    if not root.is_dir():
        raise ValueError(f"Repository not found or not a directory: {repo_root}")
    # Verify it's a git repository (has .git)
    if not (root / ".git").exists():
        raise ValueError(f"Not a git repository: {repo_root}")
    started = datetime.now(UTC)
    timer = time.monotonic()
    junit_path = None
    try:
        # Test code is untrusted. Pass only the minimum runtime environment,
        # never inherited credentials or application configuration.
        approved_env = ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "LANG", "LC_ALL")
        env = {key: os.environ[key] for key in approved_env if key in os.environ}
        # pytest >=9 with -q suppresses the final summary line on all-pass
        # runs ("2 passed in 0.01s" never printed), leaving counts unparsable.
        # PYTEST_ADDOPTS is processed before CLI args, so one -v here nets the
        # -q out to default verbosity, which always prints the summary.
        env["PYTEST_ADDOPTS"] = "-v -p no:cacheprovider"

        # Create temp file for JUnit XML output
        with tempfile.NamedTemporaryFile(suffix=".xml", delete=False) as tmp:
            junit_path = tmp.name

        # Append --junitxml to the command tokens
        test_tokens = [sys.executable, "-m", *tokens, f"--junitxml={junit_path}"]
        result = subprocess.run(test_tokens, cwd=root, capture_output=True, text=True,
            timeout=min(60, max(1, int(os.getenv("TEST_TIMEOUT_SECONDS", "60")))), check=False, env=env)
        out = result.stdout[-20000:]
        err = result.stderr[-20000:]
        parsed, failed_n, skipped_n = _parse_pytest_summary(out)

        # Parse JUnit XML for per-test outcomes
        per_test = []
        if junit_path and Path(junit_path).exists():
            try:
                per_test = parse_junit_xml(junit_path)
            except Exception:
                per_test = []
            finally:
                Path(junit_path).unlink(missing_ok=True)

        return TestRun(command=command, commit_sha=commit_sha, outcome=TestOutcome.PASSED if result.returncode == 0 else TestOutcome.FAILED,
            exit_code=result.returncode, passed=parsed,
            failed=failed_n, skipped=skipped_n,
            duration_ms=int((time.monotonic()-timer)*1000), stdout=out, stderr=err, started_at=started, finished_at=datetime.now(UTC), per_test=per_test)
    except subprocess.TimeoutExpired as exc:
        if junit_path:
            Path(junit_path).unlink(missing_ok=True)
        return TestRun(command=command, commit_sha=commit_sha, outcome=TestOutcome.INCONCLUSIVE,
            duration_ms=int((time.monotonic()-timer)*1000), stdout=str(exc.stdout or "")[-20000:], stderr=str(exc.stderr or "")[-20000:],
            error="Test command timed out.", started_at=started, finished_at=datetime.now(UTC))
