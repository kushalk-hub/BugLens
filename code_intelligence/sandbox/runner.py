"""Hardened Docker sandbox runner — executes commands in isolated containers."""

from __future__ import annotations

import subprocess
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from code_intelligence.sandbox.policy import required_flags, sandbox_env, assert_no_credentials


@dataclass
class SandboxResult:
    """Result of a sandbox execution."""
    exit_code: Optional[int]
    stdout_tail: str
    stderr_tail: str
    timed_out: bool
    container_id: str
    image: str
    elapsed_s: float = 0.0


def _to_docker_path(path: Path) -> str:
    """Convert a Windows path to a Docker-compatible path (e.g., C:\foo -> /c/foo)."""
    s = str(path)
    if len(s) >= 2 and s[1] == ":":
        # Windows drive letter path: C:\foo -> /c/foo
        drive = s[0].lower()
        rest = s[2:].replace(chr(92), "/")
        return f"/{drive}{rest}"
    return s.replace(chr(92), "/")


def run_in_sandbox(
    workspace_path: str,
    command: List[str],
    image: str,
    timeout_s: int = 300,
) -> SandboxResult:
    """
    Run a command in a hardened Docker container.

    The workspace is mounted as a read-only volume with an overlay upperdir
    for writes. The container has no network, no credentials, and strict
    resource limits.
    """
    ws = Path(workspace_path).resolve()
    if not ws.exists():
        raise ValueError(f"Workspace not found: {ws}")

    # Build Docker command with hardened flags
    flags = required_flags()
    container_name = f"buglens-sandbox-{uuid.uuid4().hex[:12]}"

    # Prepare volumes: workspace mounted at /workspace
    # Convert Windows path to Docker-compatible format
    docker_ws_path = _to_docker_path(ws)
    volumes = [f"{docker_ws_path}:/workspace:ro"]

    # Build environment
    env = sandbox_env()
    assert_no_credentials(env)

    # Assemble docker run command
    docker_cmd = [
        "docker", "run",
        "--name", container_name,
        *flags,
        *sum([["-v", v] for v in volumes], []),
        "-w", "/workspace",
        *sum([["-e", f"{k}={v}"] for k, v in env.items()], []),
        image,
        *command,
    ]

    # Execute with host-side timeout enforcement
    start_time = time.monotonic()
    timed_out = False
    exit_code = None
    stdout = ""
    stderr = ""
    container_id = ""

    try:
        # Get container ID first
        cid_result = subprocess.run(
            ["docker", "ps", "-q", "-f", f"name={container_name}"],
            capture_output=True, text=True
        )
        # Container doesn't exist yet, will be created by docker run

        result = subprocess.run(
            docker_cmd,
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
        exit_code = result.returncode
        stdout = result.stdout
        stderr = result.stderr
        timed_out = False

        # Get container ID after run (for audit logging)
        try:
            cid_result = subprocess.run(
                ["docker", "ps", "-a", "-q", "-f", f"name={container_name}"],
                capture_output=True, text=True, check=True
            )
            container_id = cid_result.stdout.strip()[:12]
        except subprocess.CalledProcessError:
            container_id = "unknown"

    except subprocess.TimeoutExpired as e:
        timed_out = True
        exit_code = None
        stdout = e.stdout or ""
        stderr = e.stderr or ""
        # Try to kill and remove the container
        try:
            subprocess.run(["docker", "kill", container_name], capture_output=True, check=False)
        except Exception:
            pass
    except Exception as e:
        stderr = str(e)
        exit_code = None
        timed_out = False

    elapsed_s = time.monotonic() - start_time

    # Clean up container if it still exists
    try:
        subprocess.run(
            ["docker", "rm", "-f", container_name],
            capture_output=True, check=False
        )
    except Exception:
        pass

    return SandboxResult(
        exit_code=exit_code,
        stdout_tail=stdout[-5000:] if stdout else "",
        stderr_tail=stderr[-5000:] if stderr else "",
        timed_out=timed_out,
        container_id=container_id,
        image=image,
        elapsed_s=elapsed_s,
    )
