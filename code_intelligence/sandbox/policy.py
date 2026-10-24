"""Sandbox policy — hardened Docker flags and credential-safe environment."""

from __future__ import annotations

import os
from typing import Dict, List


# Non-negotiable hardened Docker flags per MASTER.md §20.3.7
HARDENED_FLAGS: List[str] = [
    "--read-only",
    "--cap-drop=ALL",
    "--security-opt=no-new-privileges:true",
    "--security-opt=seccomp=builtin",
    "--pids-limit=512",
    "--memory=4g",
    "--memory-swap=4g",
    "--cpus=2",
    "--cgroupns=private",
    "--init",
    "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=1g",
    "--network=none",  # internal network; egress controlled at proxy level
    "--user=65534:65534",  # nobody:nogroup
    "--rm",  # auto-remove on exit
]

# Explicitly forbidden flags
FORBIDDEN_FLAGS = {
    "--privileged",
    "--cap-add=SYS_ADMIN",
    "--security-opt=seccomp=unconfined",
    "--oom-kill-disable",
    "--pid=host",
    "--net=host",
    "--ipc=host",
    "--cgroupns=host",
}


def required_flags() -> List[str]:
    """Return the complete list of non-negotiable hardened Docker flags."""
    return HARDENED_FLAGS.copy()


def is_flag_forbidden(flag: str) -> bool:
    """Check if a flag is explicitly forbidden."""
    return flag in FORBIDDEN_FLAGS


# Credential keys that must NEVER enter the sandbox
CREDENTIAL_KEYS = frozenset({
    "OPENROUTER_API_KEY",
    "GITHUB_TOKEN",
    "GITHUB_API_TOKEN",
    "JIRA_API_TOKEN",
    "JIRA_PASSWORD",
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AZURE_CLIENT_ID",
    "AZURE_CLIENT_SECRET",
    "AZURE_TENANT_ID",
    "GOOGLE_APPLICATION_CREDENTIALS",
    "DATABASE_URL",
    "REDIS_URL",
    "SECRET_KEY",
    "JWT_SECRET",
})


# Allowed environment variables for the sandbox
ALLOWED_ENV_KEYS = frozenset({
    "PYTHONHASHSEED",
    "PYTEST_ADDOPTS",
    "PYTEST_TIMEOUT_SECONDS",
    "TERM",
    "LANG",
    "LC_ALL",
})


def sandbox_env() -> Dict[str, str]:
    """
    Build a credential-safe environment for the sandbox.

    Only explicitly allowed keys are included. All credential-bearing
    variables are stripped. Values from the host environment are copied
    only for allowed keys. PATH and HOME are set to safe Linux defaults.
    """
    env: Dict[str, str] = {}

    # Safe Linux defaults
    env["PATH"] = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
    env["HOME"] = "/tmp"

    for key in ALLOWED_ENV_KEYS:
        if key in os.environ:
            env[key] = os.environ[key]

    # Ensure PYTHONHASHSEED for reproducible hashing
    if "PYTHONHASHSEED" not in env:
        env["PYTHONHASHSEED"] = "0"

    return env


def assert_no_credentials(env: Dict[str, str]) -> None:
    """Assert that no credential keys are present in the environment."""
    for key in CREDENTIAL_KEYS:
        assert key not in env, f"Credential key {key} must not be in sandbox env"
    # Also check values don't contain known secret patterns
    for key, value in env.items():
        assert "sk-" not in value.lower(), f"Value for {key} appears to contain a secret"
        assert "ghp_" not in value.lower(), f"Value for {key} appears to contain a GitHub token"
        assert "gho_" not in value.lower(), f"Value for {key} appears to contain a GitHub token"
