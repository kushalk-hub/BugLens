"""Tests for test runner subprocess execution."""

import os

from code_intelligence.test_runner.runner import run_tests
from shared.api_contracts.models import TestOutcome


def test_runner_executes_pytest_and_returns_testrun():
    """Runner executes pytest and returns a proper TestRun."""
    os.environ["SAMPLE_REPO_PATH"] = "sample_repo"
    os.environ["SAMPLE_REPO_COMMIT_SHA"] = "test-sha"
    
    # Path relative to sample_repo root
    result = run_tests(
        os.environ["SAMPLE_REPO_PATH"], "pytest tests/test_blueprints.py -v", "test-sha"
    )
    
    assert result is not None
    assert result.command == "pytest tests/test_blueprints.py -v"
    assert result.commit_sha == "test-sha"
    assert result.outcome in (TestOutcome.PASSED, TestOutcome.FAILED)
    assert result.exit_code is not None
    assert result.started_at is not None
    assert result.finished_at is not None
    assert result.duration_ms is not None
    assert result.duration_ms >= 0


def test_runner_rejects_invalid_command():
    """Runner rejects invalid commands via allowlist."""
    os.environ["SAMPLE_REPO_PATH"] = "sample_repo"
    os.environ["SAMPLE_REPO_COMMIT_SHA"] = "test-sha"
    
    result = run_tests(os.environ["SAMPLE_REPO_PATH"], "rm -rf /", "test-sha")
    
    assert result.outcome == TestOutcome.INCONCLUSIVE
    assert result.error is not None
    assert len(result.error) > 0


def test_runner_handles_fast_command():
    """Runner handles fast commands like --collect-only."""
    os.environ["SAMPLE_REPO_PATH"] = "sample_repo"
    os.environ["SAMPLE_REPO_COMMIT_SHA"] = "test-sha"
    
    result = run_tests(os.environ["SAMPLE_REPO_PATH"], "pytest tests --collect-only", "test-sha")
    
    assert result.duration_ms is not None
    assert result.duration_ms >= 0
    assert result.outcome in (TestOutcome.PASSED, TestOutcome.FAILED, TestOutcome.INCONCLUSIVE)
    assert result.started_at is not None
    assert result.finished_at is not None


def test_runner_without_env_uses_defaults():
    """Runner works with default env vars if not set."""
    # Save original
    old_repo = os.environ.get("SAMPLE_REPO_PATH")
    old_sha = os.environ.get("SAMPLE_REPO_COMMIT_SHA")
    
    try:
        if "SAMPLE_REPO_PATH" in os.environ:
            del os.environ["SAMPLE_REPO_PATH"]
        if "SAMPLE_REPO_COMMIT_SHA" in os.environ:
            del os.environ["SAMPLE_REPO_COMMIT_SHA"]
        
        result = run_tests("sample_repo", "pytest tests/test_blueprints.py -v", "test-sha")

        # Should work with defaults
        assert result is not None
        assert result.command == "pytest tests/test_blueprints.py -v"
    finally:
        # Restore
        if old_repo:
            os.environ["SAMPLE_REPO_PATH"] = old_repo
        if old_sha:
            os.environ["SAMPLE_REPO_COMMIT_SHA"] = old_sha