"""Verification package — deterministic verdict and integrity checks."""

from code_intelligence.verification.test_integrity import (
    compute_integrity,
    hash_test_files,
    IntegrityResult,
)

__all__ = ["compute_integrity", "hash_test_files", "IntegrityResult"]
