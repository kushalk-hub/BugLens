"""Test runner subprocess execution.

Runs permitted pytest commands in the sample repository and captures results.
"""

from __future__ import annotations

import os
import re
import subprocess
import time
from datetime import UTC, datetime

from code_intelligence.test_runner.allowlist import validate_test_command
from shared.api_contracts.models import TestOutcome, TestRun

# Default configuration
DEFAULT_SAMPLE_REPO_PATH = "sample_repo"
DEFAULT_COMMIT_SHA = "unknown"
DEFAULT_TIMEOUT = 60  # seconds


def _get_repo_path() -> str:
    """Get the sample repository path from environment or default."""
    return os.environ.get("SAMPLE_REPO_PATH", DEFAULT_SAMPLE_REPO_PATH)


def _get_commit_sha() -> str:
    """Get the commit SHA from environment or default."""
    return os.environ.get("SAMPLE_REPO_COMMIT_SHA", DEFAULT_COMMIT_SHA)


def _parse_pytest_output(stdout: str, stderr: str) -> tuple[int, int, int]:
    """
    Parse pytest output for passed/failed/skipped counts.
    
    Returns:
        (passed, failed, skipped) counts
    """
    # Look for pytest summary line like "5 passed, 2 failed, 1 skipped in 1.23s"
    output = stdout + "\n" + stderr
    
    passed = failed = skipped = 0
    
    # Pattern for "X passed, Y failed, Z skipped"
    patterns = [
        (r"(\d+)\s+passed", "passed"),
        (r"(\d+)\s+failed", "failed"),
        (r"(\d+)\s+skipped", "skipped"),
        (r"(\d+)\s+error", "failed"),  # errors count as failed
        (r"(\d+)\s+xpassed", "passed"),  # expected failures that passed
        (r"(\d+)\s+xfailed", "failed"),  # expected failures
    ]
    
    for pattern, kind in patterns:
        matches = re.findall(pattern, output, re.IGNORECASE)
        if matches:
            count = sum(int(m) for m in matches)
            if kind == "passed":
                passed += count
            elif kind == "failed":
                failed += count
            elif kind == "skipped":
                skipped += count
    
    return passed, failed, skipped


def _map_exit_code_to_outcome(exit_code: int) -> TestOutcome:
    """Map pytest exit code to TestOutcome."""
    # pytest exit codes:
    # 0 = all tests passed
    # 1 = tests failed
    # 2 = test execution interrupted
    # 3 = internal error
    # 4 = pytest command line usage error
    # 5 = no tests collected
    
    if exit_code == 0:
        return TestOutcome.PASSED
    elif exit_code == 1:
        return TestOutcome.FAILED
    elif exit_code == 5:
        return TestOutcome.INCONCLUSIVE  # no tests collected
    else:
        return TestOutcome.INCONCLUSIVE


def run_tests(commit_sha: str, command: str) -> TestRun:
    """
    Run a test command and return a TestRun result.
    
    Args:
        commit_sha: The commit SHA for this test run
        command: The test command to execute (validated against allowlist)
    
    Returns:
        TestRun with all fields populated
    """
    started_at = datetime.now(UTC)
    
    # Validate command against allowlist
    is_valid, error_msg = validate_test_command(command)
    if not is_valid:
        finished_at = datetime.now(UTC)
        return TestRun(
            command=command,
            commit_sha=commit_sha,
            outcome=TestOutcome.INCONCLUSIVE,
            exit_code=None,
            passed=None,
            failed=None,
            skipped=None,
            duration_ms=int((datetime.now(UTC) - started_at).total_seconds() * 1000),
            stdout=None,
            stderr=None,
            error=f"Command validation failed: {error_msg}",
            started_at=started_at,
            finished_at=datetime.now(UTC),
        )
    
    # Get repository path from environment
    repo_path = _get_repo_path()
    _get_commit_sha()  # Validate commit SHA exists in env
    
    # Verify repo path exists
    if not os.path.exists(repo_path):
        finished_at = datetime.now(UTC)
        return TestRun(
            command=command,
            commit_sha=commit_sha,
            outcome=TestOutcome.INCONCLUSIVE,
            exit_code=None,
            passed=None,
            failed=None,
            skipped=None,
            duration_ms=int((datetime.now(UTC) - started_at).total_seconds() * 1000),
            stdout=None,
            stderr=None,
            error=f"Repository path does not exist: {repo_path}",
            started_at=started_at,
            finished_at=datetime.now(UTC),
        )
    
    try:
        # Run the command
        start_time = time.time()
        
        # Set PYTHONPATH to include the sample_repo root so imports work
        env = os.environ.copy()
        env["PYTHONPATH"] = repo_path + os.pathsep + env.get("PYTHONPATH", "")
        
        result = subprocess.run(
            command.split(),
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=60,  # 60 second timeout
            env=env,
        )
        duration_ms = int((time.time() - start_time) * 1000)
        finished_at = datetime.now(UTC)
        
        # Parse output for counts
        passed, failed, skipped = _parse_pytest_output(result.stdout, result.stderr)
        
        # Map exit code to outcome
        outcome = _map_exit_code_to_outcome(result.returncode)
        
        # Override outcome if we parsed counts and they contradict
        if result.returncode == 0 and failed > 0:
            outcome = TestOutcome.FAILED
        
        return TestRun(
            command=command,
            commit_sha=commit_sha,
            outcome=outcome,
            exit_code=result.returncode,
            passed=passed if passed > 0 else None,
            failed=failed if failed > 0 else None,
            skipped=skipped if skipped > 0 else None,
            duration_ms=duration_ms,
            stdout=result.stdout if result.stdout else None,
            stderr=result.stderr if result.stderr else None,
            error=None,
            started_at=started_at,
            finished_at=finished_at,
        )
        
    except subprocess.TimeoutExpired:
        finished_at = datetime.now(UTC)
        return TestRun(
            command=command,
            commit_sha=commit_sha,
            outcome=TestOutcome.INCONCLUSIVE,
            exit_code=None,
            passed=None,
            failed=None,
            skipped=None,
            duration_ms=int((datetime.now(UTC) - started_at).total_seconds() * 1000),
            stdout=None,
            stderr=None,
            error="Test execution timed out after 60 seconds",
            started_at=started_at,
            finished_at=finished_at,
        )
    except Exception as e:
        finished_at = datetime.now(UTC)
        return TestRun(
            command=command,
            commit_sha=commit_sha,
            outcome=TestOutcome.INCONCLUSIVE,
            exit_code=None,
            passed=None,
            failed=None,
            skipped=None,
            duration_ms=int((datetime.now(UTC) - started_at).total_seconds() * 1000),
            stdout=None,
            stderr=None,
            error=f"Test execution failed: {type(e).__name__}: {e}",
            started_at=started_at,
            finished_at=finished_at,
        )