"""Tests for test runner subprocess execution."""

import os
from unittest.mock import Mock

from code_intelligence.test_runner.runner import run_tests, _parse_pytest_summary
from shared.api_contracts.models import TestOutcome


def test_parse_pytest_summary_all_failed():
    out = "FF                                                     [100%]\n=== FAILURES ===\n2 failed, 1 warning in 0.42s\n"
    assert _parse_pytest_summary(out) == (0, 2, 0)


def test_parse_pytest_summary_mixed():
    out = "...F.s\n5 passed, 1 failed, 1 skipped in 0.10s\n"
    assert _parse_pytest_summary(out) == (5, 1, 1)


def test_parse_pytest_summary_no_summary_line():
    assert _parse_pytest_summary("nothing useful") == (None, None, None)


def test_runner_executes_pytest_and_returns_testrun():
    """Runner executes pytest and returns a proper TestRun."""
    repo = os.environ.get("SAMPLE_REPO_PATH", "sample_repo")

    result = run_tests(repo, "pytest tests/test_blueprints.py -v", "test-sha")

    assert result is not None
    assert result.command == "pytest tests/test_blueprints.py -v"
    assert result.commit_sha == "test-sha"
    assert result.outcome in (TestOutcome.PASSED, TestOutcome.FAILED)
    assert result.exit_code is not None
    assert result.started_at is not None
    assert result.finished_at is not None
    assert result.duration_ms is not None
    assert result.duration_ms >= 0


def test_runner_parses_counts_for_quiet_all_pass_runs():
    """Regression: pytest >=9 with -q omits the summary line on all-pass runs,
    so the runner must force a verbosity that keeps counts parseable."""
    repo = os.environ.get("SAMPLE_REPO_PATH", "sample_repo")

    result = run_tests(repo, "pytest tests/test_blueprints.py -q", "test-sha")

    assert result.outcome == TestOutcome.PASSED
    assert result.passed == 2
    assert result.failed == 0


def test_runner_rejects_invalid_command():
    """Runner rejects invalid commands via allowlist."""
    result = run_tests("sample_repo", "rm -rf /", "test-sha")

    assert result.outcome == TestOutcome.INCONCLUSIVE
    assert result.error is not None
    assert len(result.error) > 0


def test_runner_rejects_shell_metacharacters():
    """Regression: shell metacharacters must be caught by the allowlist."""
    result = run_tests("sample_repo", "pytest tests/; rm -rf ~", "test-sha")

    assert result.outcome == TestOutcome.INCONCLUSIVE
    assert "allowlist" in (result.error or "")


def test_runner_handles_fast_command():
    """Runner handles fast commands like --collect-only."""
    repo = os.environ.get("SAMPLE_REPO_PATH", "sample_repo")

    result = run_tests(repo, "pytest tests --collect-only", "test-sha")

    assert result.duration_ms is not None
    assert result.duration_ms >= 0
    assert result.outcome in (TestOutcome.PASSED, TestOutcome.FAILED, TestOutcome.INCONCLUSIVE)
    assert result.started_at is not None
    assert result.finished_at is not None


def test_runner_without_env_uses_defaults():
    """Runner works with default env vars if not set."""
    # Save original
    old_repo = os.environ.get("SAMPLE_REPO_PATH")

    try:
        if "SAMPLE_REPO_PATH" in os.environ:
            del os.environ["SAMPLE_REPO_PATH"]

        result = run_tests("sample_repo", "pytest tests/test_blueprints.py -v", "test-sha")

        # Should work with defaults
        assert result is not None
        assert result.command == "pytest tests/test_blueprints.py -v"
        assert result.commit_sha == "test-sha"
    finally:
        # Restore
        if old_repo:
            os.environ["SAMPLE_REPO_PATH"] = old_repo


def test_runner_passes_only_allowlisted_environment(monkeypatch):
    import subprocess
    from code_intelligence.test_runner import runner

    monkeypatch.setenv("GITHUB_TOKEN", "must-not-leak")
    monkeypatch.setenv("DATABASE_URL", "must-not-leak")
    monkeypatch.setenv("PATH", os.environ.get("PATH", ""))
    seen = {}

    def fake_run(*args, **kwargs):
        seen.update(kwargs["env"])
        return Mock(returncode=0, stdout="1 passed in 0.01s", stderr="")

    monkeypatch.setattr(runner.subprocess, "run", fake_run)
    result = runner.run_tests("sample_repo", "pytest tests/test_blueprints.py", "sha")
    assert result.outcome == TestOutcome.PASSED
    assert "GITHUB_TOKEN" not in seen
    assert "DATABASE_URL" not in seen
    assert seen["PYTEST_ADDOPTS"] == "-v -p no:cacheprovider"
