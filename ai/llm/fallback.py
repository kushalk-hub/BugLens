"""Deterministic fallback plan.

When no LLM provider is configured, or the provider fails / returns unusable
output, the investigation still needs a plan. This module is the single,
documented entry point for that deterministic plan; it delegates to the
heuristic builder in :mod:`ai.workflows.investigation_graph` so there is exactly
one implementation of the offline template.
"""

from __future__ import annotations

from shared.api_contracts.models import InvestigationPlan


def fallback_plan(
    bug: object,
    history_matches: list | None = None,
    code_locations: list | None = None,
) -> InvestigationPlan:
    """Return the deterministic (``source="heuristic"``) investigation plan."""

    from ai.workflows.investigation_graph import heuristic_plan

    return heuristic_plan(bug, history_matches, code_locations)
