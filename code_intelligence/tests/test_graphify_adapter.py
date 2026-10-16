"""Tests for the optional Graphify-Labs adapter."""

import pytest

from code_intelligence.graph import export_graphify_artifacts, graphify_available


def test_graphify_adapter_missing_repo_returns_error():
    """Non-existent repo path returns error, not exception."""
    result = export_graphify_artifacts("this/path/does/not/exist")
    assert result.success is False
    assert "does not exist" in result.error


def test_graphify_adapter_file_not_dir_returns_error(tmp_path):
    """A file path (not directory) returns error."""
    file_path = tmp_path / "some_file.py"
    file_path.write_text("print('hello')")
    result = export_graphify_artifacts(str(file_path))
    assert result.success is False
    assert "not a directory" in result.error


def test_graphify_adapter_no_graphify_installed():
    """If graphify not installed, returns appropriate error (or skip)."""
    if graphify_available():
        pytest.skip("Graphify-Labs is installed; test assumes it's not")
    result = export_graphify_artifacts("sample_repo/src/tinyroute")
    assert result.success is False
    assert "not installed" in result.error.lower() or "not found" in result.error.lower()