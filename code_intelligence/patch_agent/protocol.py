"""PatchAgent protocol — interface for delegated patch generation.

The patch agent NEVER runs tests. It receives a workspace, bug statement,
and context pack, and returns a unified diff.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, TypedDict


class ContextPack(TypedDict):
    """Cited context pack from the investigation."""
    bug_statement: str
    code_locations: list[dict]
    test_runs: list[dict]
    history_matches: list[dict]
    summary: str


@dataclass(frozen=True)
class PatchResult:
    """Result of patch generation."""
    diff: str                    # unified diff output
    files_changed: list[str]     # list of file paths modified
    agent_runtime: str           # "smolagents" | "openhands" | "heuristic-fallback" | "local"
    ran_tests: bool = False      # MUST always be False - agent never runs tests


class PatchAgent(Protocol):
    """Protocol for patch generation agents."""

    def generate_patch(
        self,
        bug_statement: str,
        context_pack: ContextPack,
        workspace_path: str,
    ) -> PatchResult:
        """
        Generate a candidate patch for the given bug.

        Args:
            bug_statement: Human-readable description of the bug
            context_pack: Cited evidence pack (locations, history, test runs)
            workspace_path: Path to the repository workspace (read-only for agent)

        Returns:
            PatchResult with unified diff and metadata

        Invariants (MUST be preserved by all implementations):
        - Agent NEVER runs tests (orchestrator does)
        - Agent NEVER touches Jira/external services
        - Agent NEVER commits, pushes, creates branches, or merges
        - Agent MUST NOT receive orchestrator credentials
        - Returns a diff only, nothing else
        """
        ...


def build_patch_agent(provider: str | None = None) -> PatchAgent:
    """
    Factory to build a PatchAgent implementation.

    Args:
        provider: "llm" | "smolagents" | "openhands" | "heuristic" | None
            Defaults to env PATCH_AGENT_PROVIDER or "heuristic".
            Use "heuristic" for offline / CI environments without an LLM API key.

    Returns:
        PatchAgent implementation

    Raises:
        RuntimeError: If OpenHands requested but Python < 3.12
    """
    import os
    import sys

    provider = provider or os.getenv("PATCH_AGENT_PROVIDER", "heuristic").lower()

    if provider == "llm":
        from code_intelligence.patch_agent.llm_adapter import LlmPatchAgent
        return LlmPatchAgent()

    if provider == "openhands":
        if sys.version_info < (3, 12):
            raise RuntimeError(
                "OpenHands SDK requires Python >= 3.12. "
                "Current: {}.{} Use PATCH_AGENT_PROVIDER=smolagents or upgrade Python."
                .format(sys.version_info.major, sys.version_info.minor)
            )
        from code_intelligence.patch_agent.openhands_adapter import OpenHandsPatchAgent
        return OpenHandsPatchAgent()

    elif provider == "smolagents":
        from code_intelligence.patch_agent.smolagents_adapter import SmolagentsPatchAgent
        return SmolagentsPatchAgent()

    elif provider == "heuristic":
        from code_intelligence.patch_agent.heuristic_adapter import HeuristicPatchAgent
        return HeuristicPatchAgent()

    else:
        raise ValueError(f"Unknown patch agent provider: {provider!r}")
