"""PatchAgent package — protocol and implementations."""

from code_intelligence.patch_agent.protocol import (
    PatchAgent,
    PatchResult,
    ContextPack,
    build_patch_agent,
)
from code_intelligence.patch_agent.smolagents_adapter import SmolagentsPatchAgent

# OpenHands adapter is imported lazily to avoid Python version issues
def get_openhands_adapter():
    from code_intelligence.patch_agent.openhands_adapter import OpenHandsPatchAgent
    return OpenHandsPatchAgent

__all__ = [
    "PatchAgent",
    "PatchResult",
    "ContextPack",
    "build_patch_agent",
    "SmolagentsPatchAgent",
    "get_openhands_adapter",
]
