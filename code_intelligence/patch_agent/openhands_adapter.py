"""OpenHands SDK adapter for PatchAgent protocol (flag-gated, Python >= 3.12)."""

from __future__ import annotations

import os
import sys
import tempfile
import shutil
import subprocess
from pathlib import Path
from typing import Any

from code_intelligence.patch_agent.protocol import ContextPack, PatchResult


class OpenHandsPatchAgent:
    """OpenHands SDK-based patch agent implementation.

    Requires Python >= 3.12 and openhands-sdk installed.
    """

    def __init__(self, model_id: str | None = None, api_key: str | None = None):
        """
        Initialize the OpenHands patch agent.

        Args:
            model_id: Model identifier (e.g., "openrouter/free")
            api_key: API key for the LLM provider
        """
        if sys.version_info < (3, 12):
            raise RuntimeError(
                "OpenHands SDK requires Python >= 3.12. "
                f"Current: {sys.version_info.major}.{sys.version_info.minor}"
            )

        try:
            from openhands.sdk import (
                Conversation,
                DockerWorkspace,
                LLM,
                get_default_agent,
            )
        except ImportError as e:
            raise RuntimeError(
                "openhands-sdk not installed. Install with: pip install openhands-sdk>=1.57"
            ) from e

        self.model_id = model_id or os.getenv("PATCH_AGENT_MODEL", "openrouter/free")
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")

        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY must be set for OpenHands adapter")

        self._workspace_class = DockerWorkspace
        self._conversation_class = Conversation
        self._llm_class = LLM
        self._get_default_agent = get_default_agent

    def generate_patch(
        self,
        bug_statement: str,
        context_pack: ContextPack,
        workspace_path: str,
    ) -> PatchResult:
        """
        Generate a patch using OpenHands SDK in a Docker workspace.

        This creates a DockerWorkspace, runs the agent, and returns the git diff.
        """
        ws = Path(workspace_path).resolve()
        if not ws.exists():
            raise ValueError(f"Workspace not found: {workspace_path}")

        with tempfile.TemporaryDirectory() as tmpdir:
            agent_ws = Path(tmpdir) / "workspace"
            shutil.copytree(ws, agent_ws)

            # Initialize git
            subprocess.run(["git", "init"], cwd=agent_ws, capture_output=True, check=True)
            subprocess.run(["git", "config", "user.email", "agent@buglens.local"], cwd=agent_ws, check=True)
            subprocess.run(["git", "config", "user.name", "BugLens Agent"], cwd=agent_ws, check=True)
            subprocess.run(["git", "add", "-A"], cwd=agent_ws, check=True)
            subprocess.run(["git", "commit", "-m", "baseline"], cwd=agent_ws, check=True)

            # Create OpenHands workspace and conversation
            workspace = self._workspace_class(
                server_image="docker.io/openhands/runtime:latest",
                # Mount the agent workspace
                mounts={str(agent_ws): "/workspace"},
            )

            llm = self._llm_class(
                model=self.model_id,
                api_key=self.api_key,
                base_url="https://openrouter.ai/api/v1",
            )

            agent = self._get_default_agent(llm=llm)

            conversation = self._conversation_class(
                agent=agent,
                workspace=workspace,
            )

            # Build prompt
            prompt = self._build_prompt(bug_statement, context_pack)

            try:
                with workspace:
                    conversation.send_message(prompt)
                    conversation.run()
            except Exception as e:
                return PatchResult(
                    diff="",
                    files_changed=[],
                    agent_runtime="openhands",
                    ran_tests=False,
                )

            # Get diff from workspace
            result = subprocess.run(
                ["git", "diff", "HEAD"],
                cwd=agent_ws,
                capture_output=True,
                text=True,
                check=False,
            )
            diff = result.stdout

            # Get changed files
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
                agent_runtime="openhands",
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