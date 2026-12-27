"""smolagents adapter for PatchAgent protocol.

Uses smolagents CodeAgent with file editing tools bound to workspace.
Produces diff via git diff in workspace.
"""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from code_intelligence.patch_agent.protocol import ContextPack, PatchAgent, PatchResult


def _safe_workspace_path(workspace: Path, relative_path: str) -> Path:
    """Resolve a tool path while rejecting absolute paths and symlink escapes."""
    root = workspace.resolve(strict=True)
    candidate = Path(relative_path)
    if candidate.is_absolute():
        raise ValueError("Absolute paths are not allowed")
    resolved = (root / candidate).resolve(strict=False)
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError("Path traversal is not allowed") from exc
    return resolved


class SmolagentsPatchAgent:
    """smolagents-based patch agent implementation."""

    def __init__(self, model_id: str | None = None):
        """
        Initialize the smolagents patch agent.

        Args:
            model_id: Model identifier for the LLM (e.g., "openrouter/free")
        """
        try:
            from smolagents import CodeAgent, LiteLLMModel
        except ImportError as e:
            raise RuntimeError(
                "smolagents not installed. Install with: pip install smolagents>=1.26"
            ) from e

        self.model_id = model_id or os.getenv("PATCH_AGENT_MODEL", "openrouter/free")

        # Initialize model
        model = LiteLLMModel(model_id=self.model_id)

        # Create agent with file editing tools (will be set per-workspace)
        self.agent = CodeAgent(
            tools=[],
            model=model,
            max_steps=20,
            verbosity_level=1,
        )

    def _setup_workspace_tools(self, workspace_path: str) -> list[Any]:
        """Create file editing tools bound to workspace."""
        try:
            from smolagents import Tool
        except ImportError:
            return []

        ws = Path(workspace_path).resolve()

        class ReadFile(Tool):
            name = "read_file"
            description = "Read a file from the workspace"
            inputs = {"path": {"type": "string", "description": "Relative path from workspace root"}}
            output_type = "string"

            def forward(self, path: str) -> str:
                try:
                    full = _safe_workspace_path(ws, path)
                except ValueError:
                    return "Error: Path traversal not allowed"
                if not full.exists() or not full.is_file():
                    return f"Error: File not found: {path}"
                try:
                    return full.read_text(encoding="utf-8")
                except Exception as e:
                    return f"Error reading file: {e}"

        class WriteFile(Tool):
            name = "write_file"
            description = "Write a file to the workspace"
            inputs = {
                "path": {"type": "string", "description": "Relative path from workspace root"},
                "content": {"type": "string", "description": "File content to write"},
            }
            output_type = "string"

            def forward(self, path: str, content: str) -> str:
                try:
                    full = _safe_workspace_path(ws, path)
                except ValueError:
                    return "Error: Path traversal not allowed"
                full.parent.mkdir(parents=True, exist_ok=True)
                try:
                    full.write_text(content, encoding="utf-8")
                    return f"Successfully wrote {path}"
                except Exception as e:
                    return f"Error writing file: {e}"

        class ListFiles(Tool):
            name = "list_files"
            description = "List files in a directory"
            inputs = {
                "path": {
                    "type": "string",
                    "description": "Relative path from workspace root (default: .)",
                    "nullable": True,
                }
            }
            output_type = "string"

            def forward(self, path: str = ".") -> str:
                try:
                    full = _safe_workspace_path(ws, path)
                except ValueError:
                    return "Error: Path traversal not allowed"
                if not full.exists() or not full.is_dir():
                    return f"Error: Directory not found: {path}"
                try:
                    files = []
                    for item in full.rglob("*"):
                        if item.is_file():
                            try:
                                files.append(str(item.resolve().relative_to(ws)))
                            except ValueError:
                                continue
                    return "\n".join(sorted(files))
                except Exception as e:
                    return f"Error listing files: {e}"

        class RunCommand(Tool):
            name = "run_command"
            description = "Run a shell command in the workspace"
            inputs = {
                "command": {"type": "string", "description": "Command to run"},
                "timeout": {
                    "type": "integer",
                    "description": "Timeout in seconds (default: 60)",
                    "nullable": True,
                },
            }
            output_type = "string"

            def forward(self, command: str, timeout: int = 60) -> str:
                # This tool deliberately exposes a small, read-only command
                # surface. Parse into argv and never invoke a shell.
                try:
                    argv = shlex.split(command, posix=os.name != "nt")
                except ValueError:
                    return "Error: Invalid command syntax"
                if not argv or len(argv) > 32:
                    return "Error: Command is empty or too long"
                executable = argv[0]
                if Path(executable).name != executable:
                    return "Error: Executable paths are not allowed"
                allowed_git = {"status", "diff", "log", "show", "ls-files"}
                if executable == "git":
                    if len(argv) < 2 or argv[1] not in allowed_git:
                        return "Error: Only read-only git commands are allowed"
                elif executable not in {"ls", "dir", "type", "cat"}:
                    return "Error: Executable is not allowed"
                resolved = shutil.which(executable)
                if not resolved or not Path(resolved).is_file():
                    return "Error: Executable is unavailable"
                try:
                    result = subprocess.run(
                        [resolved, *argv[1:]], shell=False, cwd=ws,
                        capture_output=True, text=True,
                        timeout=min(60, max(1, int(timeout))),
                        env={key: os.environ[key] for key in ("PATH", "SYSTEMROOT", "WINDIR") if key in os.environ},
                    )
                    return f"Exit code: {result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
                except subprocess.TimeoutExpired:
                    return "Error: Command timed out"
                except Exception as e:
                    return f"Error running command: {e}"

        return [ReadFile(), WriteFile(), ListFiles(), RunCommand()]

    def generate_patch(
        self,
        bug_statement: str,
        context_pack: ContextPack,
        workspace_path: str,
    ) -> PatchResult:
        """
        Generate a patch using smolagents.

        Creates a temporary git repo copy, runs agent, returns git diff.
        """
        ws = Path(workspace_path).resolve()
        if not ws.exists():
            raise ValueError(f"Workspace not found: {workspace_path}")

        # Create a temporary copy for the agent to work in
        with tempfile.TemporaryDirectory() as tmpdir:
            agent_ws = Path(tmpdir) / "workspace"
            # Copy workspace to temp dir
            import shutil
            shutil.copytree(ws, agent_ws)

            # Initialize git in temp workspace
            subprocess.run(["git", "init"], cwd=agent_ws, capture_output=True, check=True)
            subprocess.run(["git", "config", "user.email", "agent@buglens.local"], cwd=agent_ws, check=True)
            subprocess.run(["git", "config", "user.name", "BugLens Agent"], cwd=agent_ws, check=True)
            subprocess.run(["git", "add", "-A"], cwd=agent_ws, check=True)
            subprocess.run(["git", "commit", "-m", "baseline"], cwd=agent_ws, check=True)

            # Setup agent tools for this workspace
            tools = self._setup_workspace_tools(str(agent_ws))
            self.agent.tools = {t.name: t for t in tools}

            # Build prompt with context
            prompt = self._build_prompt(bug_statement, context_pack)

            # Run agent
            try:
                self.agent.run(prompt)
            except Exception as e:
                return PatchResult(
                    diff="",
                    files_changed=[],
                    agent_runtime="smolagents",
                    ran_tests=False,
                )

            # Get diff from git
            result = subprocess.run(
                ["git", "diff", "HEAD"],
                cwd=agent_ws,
                capture_output=True,
                text=True,
                check=False,
            )
            diff = result.stdout

            # Get list of changed files
            result = subprocess.run(
                ["git", "diff", "--name-only", "HEAD"],
                cwd=agent_ws,
                capture_output=True,
                text=True,
                check=False,
            )
            files_changed = [f.strip() for f in result.stdout.split("\n") if f.strip()]

            return PatchResult(
                diff=diff,
                files_changed=files_changed,
                agent_runtime="smolagents",
                ran_tests=False,
            )

    def _build_prompt(self, bug_statement: str, context_pack: ContextPack) -> str:
        """Build the prompt for the agent."""
        parts = [
            "You are a code repair agent. Your task is to fix a bug in the codebase.",
            "",
            f"BUG: {bug_statement}",
            "",
            "CONTEXT:",
            context_pack.get("summary", "No summary available"),
            "",
            "CODE LOCATIONS:",
        ]

        for loc in context_pack.get("code_locations", []):
            parts.append(f"  - {loc.get('file_path', '?')}: {loc.get('symbol', '?')} (lines {loc.get('start_line', '?')}-{loc.get('end_line', '?')}) - {loc.get('reason', '')}")

        parts.extend([
            "",
            "RELEVANT TESTS:",
        ])

        for tr in context_pack.get("test_runs", []):
            parts.append(f"  - {tr.get('command', '?')}: {tr.get('outcome', '?')} ({tr.get('passed', 0)} passed, {tr.get('failed', 0)} failed)")

        parts.extend([
            "",
            "INSTRUCTIONS:",
            "1. Analyze the bug and context",
            "2. Identify the files that need to be changed",
            "3. Make minimal changes to fix the bug",
            "4. Do NOT run tests - the orchestrator will handle that",
            "5. Your changes will be captured as a git diff",
            "",
            "Start by exploring the codebase to understand the structure.",
        ])

        return "\n".join(parts)
