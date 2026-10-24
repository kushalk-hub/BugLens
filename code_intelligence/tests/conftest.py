"""Pytest configuration and fixtures for code_intelligence tests."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest


def _clean_sample_repo_pycache():
    """Remove __pycache__ directories from sample_repo to ensure clean test state."""
    sample_repo = Path("sample_repo")
    if sample_repo.exists():
        for pycache in sample_repo.rglob("__pycache__"):
            shutil.rmtree(pycache, ignore_errors=True)


# Clean at session start
_clean_sample_repo_pycache()


@pytest.fixture(autouse=True)
def clean_sample_repo():
    """Automatically clean sample_repo __pycache__ before each test."""
    _clean_sample_repo_pycache()
    yield
    _clean_sample_repo_pycache()
