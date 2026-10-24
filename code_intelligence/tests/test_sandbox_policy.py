"""Test hardened Docker sandbox policy."""

import subprocess


def test_required_flags_complete_and_without_forbidden():
    from code_intelligence.sandbox.policy import required_flags
    flags = required_flags()
    required = [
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
    ]
    for f in required:
        assert f in flags
    assert "--privileged" not in flags
    assert not any("docker.sock" in f for f in flags)


def test_sandbox_env_never_contains_credentials(monkeypatch):
    from code_intelligence.sandbox.policy import sandbox_env
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-secret")
    monkeypatch.setenv("GITHUB_TOKEN", "gh-secret")
    monkeypatch.setenv("JIRA_API_TOKEN", "jira-secret")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "aws-key")
    monkeypatch.setenv("AZURE_CLIENT_SECRET", "azure-secret")
    env = sandbox_env()
    # Check that none of the secret values or key names appear in the sandbox env
    env_str = str(env)
    assert "sk-secret" not in env_str
    assert "gh-secret" not in env_str
    assert "jira-secret" not in env_str
    assert "aws-key" not in env_str
    assert "azure-secret" not in env_str
    assert "OPENROUTER_API_KEY" not in env
    assert "GITHUB_TOKEN" not in env
    assert "JIRA_API_TOKEN" not in env
    assert "AWS_ACCESS_KEY_ID" not in env
    assert "AZURE_CLIENT_SECRET" not in env


def test_sandbox_env_includes_required():
    from code_intelligence.sandbox.policy import sandbox_env
    env = sandbox_env()
    # Required env vars should be present
    assert "PATH" in env
    assert "HOME" in env
    assert env["HOME"] == "/tmp"
    assert "PYTHONHASHSEED" in env
    # PYTEST_ADDOPTS may be added by the runner, not the base env


def test_docker_daemon_available():
    """Verify Docker daemon is running and accessible."""
    result = subprocess.run(["docker", "version", "--format", "{{.Server.Version}}"], capture_output=True, text=True, check=True)
    assert result.stdout.strip()


def test_docker_can_run_container():
    """Verify Docker can run a basic container."""
    result = subprocess.run(["docker", "run", "--rm", "alpine:latest", "echo", "hello"], capture_output=True, text=True, check=True)
    assert "hello" in result.stdout
