"""Test command allowlist validator.

Validates that test commands are safe pytest invocations within the sample repository.
"""

from __future__ import annotations

import os
import re

# Allowed pytest flags (explicit allowlist)
_ALLOWED_FLAGS = {
    "-v", "--verbose",
    "-q", "--quiet",
    "-x", "--exitfirst",
    "--tb", "--tb=short", "--tb=long", "--tb=line", "--tb=native", "--tb=auto",
    "-k", "--keyword",
    "--collect-only",
    "--maxfail", "--maxfail=",
    "--strict", "--strict-markers",
    "-r", "--report",
    "--durations", "--durations=",
    "--no-header", "--no-summary",
}

# Dangerous flags that must be rejected
_DANGEROUS_FLAGS = {
    "--import", "--exec", "--setup-plan", "--pythonw",
    "--import=", "--exec=", "--setup-plan=", "--pythonw=",
}

# Shell metacharacters that must not appear
_SHELL_METACHARS = re.compile(r"[;&|`$><`]")

# Path traversal patterns
_PATH_TRAVERSAL = re.compile(r"\.\.([/\\]|$)")

# Absolute path patterns (Windows + Unix)
_ABSOLUTE_PATH = re.compile(r"^(/|[A-Za-z]:[\\/])")


def _is_allowed_flag(token: str) -> bool:
    """Check if a token is an allowed pytest flag."""
    # Exact match
    if token in _ALLOWED_FLAGS:
        return True
    # Flag with value (e.g., --tb=short, -k pattern, --maxfail=5)
    for flag in _ALLOWED_FLAGS:
        if flag.endswith("=") and token.startswith(flag):
            return True
    return False


def _contains_shell_metachars(cmd: str) -> bool:
    """Check for shell metacharacters that could enable injection."""
    return bool(_SHELL_METACHARS.search(cmd))


def _contains_path_traversal(path: str) -> bool:
    """Check for path traversal attempts."""
    return bool(_PATH_TRAVERSAL.search(path))


def _is_absolute_path(path: str) -> bool:
    """Check if path is absolute (Unix or Windows)."""
    return bool(_ABSOLUTE_PATH.match(path))


def _validate_path(path: str) -> tuple[bool, str]:
    """Validate that a path is within sample_repo and safe."""
    if _is_absolute_path(path):
        return False, f"Absolute paths not allowed: {path}"
    if _contains_path_traversal(path):
        return False, f"Path traversal detected: {path}"
    # Home directory expansion
    if path.startswith("~") or "~" in path.split(os.sep):
        return False, f"Home directory expansion not allowed: {path}"
    # Allow paths relative to sample_repo root (no sample_repo/ prefix
    # needed when running from within)
    # Also allow explicit sample_repo/ prefix
    if path.startswith("sample_repo/") or path.startswith("sample_repo\\"):
        return True, ""
    # Allow relative paths without traversal (e.g., tests/test_file.py)
    # These are relative to the sample_repo root when cwd is sample_repo
    return True, ""


def validate_test_command(command: str) -> tuple[bool, str]:
    """
    Validate a test command against the allowlist.
    
    Returns:
        (is_valid, error_message): True with empty string if valid,
        False with error message if invalid.
    """
    if not command or not command.strip():
        return False, "Empty command"
    
    cmd = command.strip()
    
    # Check for shell metacharacters
    if _contains_shell_metachars(cmd):
        return False, "Shell metacharacters not allowed"
    
    # Split into tokens
    tokens = cmd.split()
    if not tokens:
        return False, "Empty command after split"
    
    # Must start with pytest
    if tokens[0] != "pytest":
        return False, "Command must start with 'pytest'"
    
    # Check for dangerous flags
    for token in tokens[1:]:
        if token.startswith("--"):
            flag = token.split("=")[0]
            if flag in _DANGEROUS_FLAGS:
                return False, f"Dangerous flag not allowed: {flag}"
    
    # Validate each token
    i = 1
    while i < len(tokens):
        token = tokens[i]
        
        if token.startswith("-"):
            # Flag
            if not _is_allowed_flag(token):
                return False, f"Flag not in allowlist: {token}"
            
            # Check if flag takes a value (next token is value if not flag)
            if token in {"-k", "--keyword", "--tb", "--maxfail", "-r", "--report", "--durations"}:
                if i + 1 < len(tokens) and not tokens[i + 1].startswith("-"):
                    i += 1  # Skip the value
        else:
            # Path argument
            valid, error = _validate_path(token)
            if not valid:
                return False, error
        
        i += 1
    
    return True, ""
