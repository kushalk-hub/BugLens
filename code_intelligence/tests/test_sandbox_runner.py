"""Test sandbox runner integration."""

import tempfile
import subprocess


def test_runner_executes_in_docker():
    from code_intelligence.sandbox.runner import run_in_sandbox
    
    # Create a temp workspace with a simple Python script
    with tempfile.TemporaryDirectory() as tmpdir:
        # Write a simple script with explicit UTF-8 encoding
        script_file = f"{tmpdir}/hello.py"
        with open(script_file, "w", encoding="utf-8") as f:
            f.write("print('Hello from sandbox')\n")
        
        # Run python script in sandbox
        result = run_in_sandbox(
            workspace_path=tmpdir,
            command=["python", "hello.py"],
            image="python:3.11-slim",
            timeout_s=30,
        )
        
        assert result.exit_code == 0
        assert result.timed_out is False
        assert result.container_id is not None
        assert "Hello from sandbox" in result.stdout_tail


def test_runner_handles_timeout():
    from code_intelligence.sandbox.runner import run_in_sandbox
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Write a script that hangs with explicit UTF-8 encoding
        script_file = f"{tmpdir}/hang.py"
        with open(script_file, "w", encoding="utf-8") as f:
            f.write("""
import time
time.sleep(100)
""")
        
        result = run_in_sandbox(
            workspace_path=tmpdir,
            command=["python", "hang.py"],
            image="python:3.11-slim",
            timeout_s=3,  # short timeout
        )
        
        assert result.timed_out is True
        assert result.exit_code is None or result.exit_code != 0


def test_runner_handles_missing_image():
    from code_intelligence.sandbox.runner import run_in_sandbox
    
    with tempfile.TemporaryDirectory() as tmpdir:
        result = run_in_sandbox(
            workspace_path=tmpdir,
            command=["echo", "hello"],
            image="nonexistent-image:latest",
            timeout_s=30,
        )
        
        assert result.exit_code is not None
        assert result.timed_out is False
        assert "image" in result.stderr_tail.lower() or "pull" in result.stderr_tail.lower() or "not found" in result.stderr_tail.lower()