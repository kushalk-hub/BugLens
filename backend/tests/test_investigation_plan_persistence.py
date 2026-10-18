"""Plan provenance (``llm_calls``) must round-trip through every repository.

A report may only claim that a hypothesis was reasoned by a model if that
claim survives storage. ``PostgresInvestigationRepository`` is covered by
``database/tests/test_schema.py`` (the column) and the compose smoke run; the
assertions here pin the contract both repositories must satisfy.
"""

from backend.app.repositories.investigation_repository import InMemoryInvestigationRepository
from shared.api_contracts.models import (
    Hypothesis,
    InvestigationPlan,
    LLMCallTelemetry,
)

INVESTIGATION_ID = "11111111-1111-1111-1111-111111111111"


def _plan_with_calls() -> InvestigationPlan:
    return InvestigationPlan(
        facts=["Checkout computes the coupon before the item discount."],
        hypotheses=[Hypothesis(statement="apply_coupon() runs before apply_discount().")],
        source="llm",
        llm_calls=[
            LLMCallTelemetry(
                provider="openrouter",
                model="nvidia/nemotron-3.5-super-vl:free",
                latency_ms=23904.9,
                prompt_tokens=508,
                completion_tokens=1447,
                succeeded=True,
            )
        ],
    )


def test_in_memory_repository_round_trips_llm_calls():
    repository = InMemoryInvestigationRepository()
    repository.save_plan(INVESTIGATION_ID, _plan_with_calls())

    loaded = repository.get_plan(INVESTIGATION_ID)

    assert loaded is not None
    assert loaded.source == "llm"
    assert len(loaded.llm_calls) == 1
    assert loaded.llm_calls[0].model == "nvidia/nemotron-3.5-super-vl:free"
    assert loaded.llm_calls[0].latency_ms == 23904.9
    assert loaded.llm_calls[0].succeeded is True


def test_failed_call_keeps_its_reason():
    """A discarded LLM call is recorded, not swallowed."""

    repository = InMemoryInvestigationRepository()
    plan = InvestigationPlan(
        source="heuristic",
        llm_calls=[
            LLMCallTelemetry(
                provider="openrouter",
                model="openrouter/free",
                latency_ms=812.0,
                succeeded=False,
                error="TimeoutError: LLM call exceeded 90.0s wall-clock limit",
            )
        ],
    )
    repository.save_plan(INVESTIGATION_ID, plan)

    loaded = repository.get_plan(INVESTIGATION_ID)

    assert loaded is not None
    assert loaded.source == "heuristic"
    assert loaded.llm_calls[0].succeeded is False
    assert "TimeoutError" in (loaded.llm_calls[0].error or "")


def test_plan_without_telemetry_reads_back_as_empty_list_not_null():
    """``null`` means "not yet available"; an absent call list is ``[]``."""

    repository = InMemoryInvestigationRepository()
    repository.save_plan(INVESTIGATION_ID, InvestigationPlan())

    loaded = repository.get_plan(INVESTIGATION_ID)

    assert loaded is not None
    assert loaded.llm_calls == []


def test_report_says_why_a_model_plan_was_not_used(client, monkeypatch):
    """End to end: a discarded model call is visible in the report API.

    This is the regression test for templated hypotheses being presented with no
    indication that no model produced them.
    """

    from ai.workflows.investigation_graph import heuristic_plan
    from backend.app.services import investigation_service

    def stub_planner(bug, history_matches, code_locations):
        plan = heuristic_plan(bug, history_matches, code_locations)
        plan.llm_calls = [
            LLMCallTelemetry(
                provider="openrouter",
                model="openrouter/free",
                latency_ms=812.0,
                succeeded=False,
                error="TimeoutError: LLM call exceeded 60.0s wall-clock limit",
            )
        ]
        return plan

    monkeypatch.setattr(
        investigation_service, "get_fallback_planner", lambda *_a, **_k: stub_planner
    )

    created = client.post(
        "/api/v1/investigations",
        json={"title": "Totals wrong", "description": "The coupon is applied twice."},
    )
    assert created.status_code == 201

    report = client.get(f"/api/v1/investigations/{created.json()['id']}/report").json()

    assert report["facts"], "the deterministic plan must still be produced"
    assert len(report["llm_calls"]) == 1
    assert report["llm_calls"][0]["succeeded"] is False
    assert report["llm_calls"][0]["model"] == "openrouter/free"
    assert "TimeoutError" in report["llm_calls"][0]["error"]


def test_report_is_silent_about_models_when_no_provider_is_configured(client, monkeypatch):
    """``LLM_PROVIDER=heuristic`` must not invent telemetry it does not have."""

    from backend.app.services import investigation_service

    monkeypatch.setattr(investigation_service, "get_fallback_planner", lambda *_a, **_k: None)

    created = client.post(
        "/api/v1/investigations",
        json={"title": "Totals wrong", "description": "The coupon is applied twice."},
    )

    report = client.get(f"/api/v1/investigations/{created.json()['id']}/report").json()

    assert report["llm_calls"] == []
