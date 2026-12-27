"""Deterministic fallback plan.

When no LLM provider is configured, or the provider fails / returns unusable
output, the investigation still needs a plan. This module is the single,
documented entry point for that deterministic plan; it delegates to the
heuristic builder in :mod:`ai.workflows.investigation_graph` so there is exactly
one implementation of the offline template.

It also builds the planner the backend actually uses:
:func:`get_fallback_planner` prefers the model and, when the model call is
discarded, returns the deterministic plan **carrying the reason** in
``plan.llm_calls``. Templated text must never be indistinguishable from
reasoning in the report.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from shared.api_contracts.models import InvestigationPlan


def fallback_plan(
    bug: object,
    history_matches: list | None = None,
    code_locations: list | None = None,
) -> InvestigationPlan:
    """Return the deterministic (``source="heuristic"``) investigation plan."""

    from ai.workflows.investigation_graph import heuristic_plan

    return heuristic_plan(bug, history_matches, code_locations)


def get_fallback_planner(
    settings: Any = None, *, provider: Any = None
) -> Callable[..., InvestigationPlan] | None:
    """Return the planner the caller should pass to ``run_investigation``.

    ``None`` when no provider is configured (``LLM_PROVIDER=heuristic`` or a
    missing key), which leaves the deterministic path exactly as it was. When a
    provider exists, the returned callable asks the model first; if that call is
    unusable it returns the deterministic plan with ``source="heuristic"`` and a
    failed :class:`~shared.api_contracts.models.LLMCallTelemetry` entry recording
    why, so the report can say "no model plan: <reason>" rather than showing the
    template as if the model had written it.

    ``provider`` is injectable for tests; production passes ``settings`` only.
    """

    from ai.llm.client import plan_with_llm_detailed
    from ai.llm.providers import get_provider

    if settings is None and provider is None:
        from ai.config import get_settings as get_ai_settings

        settings = get_ai_settings()

    provider = provider if provider is not None else get_provider(settings)
    if provider is None:
        return None
    # Base GPT-2 is a small causal LM, not an instruction-following JSON planner.
    # Its output belongs in the dedicated, labelled draft-generation node; the
    # authoritative plan stays deterministic. Avoid burning CPU on strict JSON.
    if getattr(provider, "name", "") == "local_gpt2" and getattr(settings, "llm_provider", "") != "heuristic":
        return None

    retries = max(0, int(getattr(settings, "llm_max_retries", 0) or 0))

    def _planner(bug: object, history_matches: list, code_locations: list):
        from ai.workflows.investigation_graph import heuristic_plan

        plan, call = plan_with_llm_detailed(
            bug, history_matches, code_locations, provider=provider, retries=retries
        )
        if plan is not None:
            return plan

        deterministic = heuristic_plan(bug, history_matches, code_locations)
        deterministic.llm_calls = [call]
        return deterministic

    return _planner
