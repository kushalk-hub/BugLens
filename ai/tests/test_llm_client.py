"""Tests for the AI LLM layer: providers, client, planner fallback."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from ai.llm import client as llm_client
from ai.llm import fallback
from ai.llm.providers import (
    LLMProvider,
    LLMResult,
    OllamaProvider,
    OpenRouterProvider,
    ProviderError,
    get_provider,
)
from ai.workflows.investigation_graph import run_investigation
from shared.api_contracts.models import InvestigationCreateRequest
from shared.errors import BugLensError, ErrorCode


class FakeProvider(LLMProvider):
    name = "fake"

    def __init__(self, *, text: str = "{}", errors: list[Exception] | None = None) -> None:
        self.text = text
        self._errors = list(errors or [])
        self.calls = 0

    def complete(self, prompt, *, system=None, temperature=0.0):  # noqa: ANN001
        self.calls += 1
        if self._errors:
            raise self._errors.pop(0)
        return LLMResult(self.text, provider=self.name, model="fake-model", latency_ms=1.0)


def _bug() -> InvestigationCreateRequest:
    return InvestigationCreateRequest(title="Totals wrong", description="Coupon bug.")


def _settings(**overrides) -> SimpleNamespace:
    base = {
        "llm_provider": "heuristic",
        "openrouter_api_key": "",
        "openrouter_model": "openai/gpt-4o-mini",
        "openrouter_base_url": "https://openrouter.ai/api/v1",
        "ollama_base_url": "http://localhost:11434",
        "ollama_model": "llama3.1",
        "llm_timeout_seconds": 30.0,
    }
    base.update(overrides)
    return SimpleNamespace(**base)


VALID_PLAN_JSON = (
    '{"facts": ["f"], "hypotheses": [{"statement": "h"}],'
    ' "steps": [{"name": "s", "status": "pending"}], "unknowns": ["u"]}'
)


# --------------------------------------------------------------------------- providers


def test_get_provider_selects_by_name_and_guards_missing_key() -> None:
    assert get_provider(_settings(llm_provider="heuristic")) is None
    assert get_provider(_settings(llm_provider="openrouter")) is None
    assert get_provider(_settings(llm_provider="mystery")) is None

    openrouter = get_provider(
        _settings(llm_provider="openrouter", openrouter_api_key="sk-test")
    )
    assert isinstance(openrouter, OpenRouterProvider)

    ollama = get_provider(_settings(llm_provider="ollama"))
    assert isinstance(ollama, OllamaProvider)


def test_openrouter_requires_key() -> None:
    with pytest.raises(ValueError):
        OpenRouterProvider("", "model")


# --------------------------------------------------------------------------- client


def test_parse_json_object_tolerates_code_fences_and_prose() -> None:
    assert llm_client.parse_json_object('```json\n{"a": 1}\n```') == {"a": 1}
    assert llm_client.parse_json_object('Here you go: {"a": 1} thanks') == {"a": 1}
    with pytest.raises(ValueError):
        llm_client.parse_json_object("no json here")


def test_call_llm_retries_once_then_succeeds() -> None:
    provider = FakeProvider(errors=[ProviderError("boom")], text='{"ok": true}')
    result = llm_client.call_llm("prompt", provider=provider)
    assert result.text == '{"ok": true}'
    assert provider.calls == 2


def test_call_llm_rate_limit_is_surfaced() -> None:
    provider = FakeProvider(errors=[ProviderError("429", rate_limited=True)])
    with pytest.raises(BugLensError) as excinfo:
        llm_client.call_llm("prompt", provider=provider)
    assert excinfo.value.code is ErrorCode.RATE_LIMITED
    assert provider.calls == 1


def test_call_llm_exhausted_retries_raise_upstream_error() -> None:
    provider = FakeProvider(errors=[ProviderError("x"), ProviderError("y")])
    with pytest.raises(BugLensError) as excinfo:
        llm_client.call_llm("prompt", provider=provider)
    assert excinfo.value.code is ErrorCode.UPSTREAM_ERROR


def test_plan_with_llm_validates_and_falls_back() -> None:
    plan = llm_client.plan_with_llm(_bug(), [], [], provider=FakeProvider(text=VALID_PLAN_JSON))
    assert plan is not None
    assert plan.source == "llm"
    assert plan.hypotheses[0].statement == "h"

    assert llm_client.plan_with_llm(_bug(), [], [], provider=FakeProvider(text="junk")) is None
    assert (
        llm_client.plan_with_llm(
            _bug(), [], [], provider=FakeProvider(errors=[ProviderError("x"), ProviderError("y")])
        )
        is None
    )


def test_run_investigation_falls_back_when_planner_absent_raises_or_empty() -> None:
    heuristic = run_investigation(_bug())
    assert run_investigation(_bug(), planner=None).source == "heuristic"
    assert run_investigation(_bug(), planner=lambda *a: None).source == "heuristic"

    def boom(*_a, **_k):
        raise RuntimeError("planner exploded")

    assert run_investigation(_bug(), planner=boom).facts == heuristic.facts


def test_run_investigation_prefers_llm_plan() -> None:
    def planner(bug, history_matches, code_locations):
        return llm_client.plan_with_llm(
            bug, history_matches, code_locations, provider=FakeProvider(text=VALID_PLAN_JSON)
        )

    plan = run_investigation(_bug(), [], [], planner=planner)
    assert plan.source == "llm"
    assert plan.facts == ["f"]


def test_fallback_plan_is_the_heuristic_plan() -> None:
    assert fallback.fallback_plan(_bug(), [], []).source == "heuristic"


# --------------------------------------------------------------------------- provenance


def test_detailed_planner_reports_success_telemetry() -> None:
    plan, call = llm_client.plan_with_llm_detailed(
        _bug(), [], [], provider=FakeProvider(text=VALID_PLAN_JSON)
    )

    assert plan is not None
    assert plan.source == "llm"
    assert call.succeeded is True
    assert call.provider == "fake"
    assert call.model == "fake-model"
    assert call.latency_ms == 1.0
    assert call.error is None


def test_detailed_planner_names_the_reason_when_output_is_unusable() -> None:
    plan, call = llm_client.plan_with_llm_detailed(
        _bug(), [], [], provider=FakeProvider(text="I am afraid I cannot do that.")
    )

    assert plan is None
    assert call.succeeded is False
    assert call.provider == "fake"
    assert call.model == "fake-model"
    assert call.latency_ms >= 0.0
    assert call.error and "JSON" in call.error


def test_detailed_planner_names_the_reason_when_the_provider_fails() -> None:
    plan, call = llm_client.plan_with_llm_detailed(
        _bug(),
        [],
        [],
        provider=FakeProvider(errors=[ProviderError("x"), ProviderError("y")]),
    )

    assert plan is None
    assert call.succeeded is False
    assert call.error and "failed" in call.error.lower()


def test_detailed_planner_propagates_a_rate_limit_reason() -> None:
    plan, call = llm_client.plan_with_llm_detailed(
        _bug(), [], [], provider=FakeProvider(errors=[ProviderError("429", rate_limited=True)])
    )

    assert plan is None
    assert call.succeeded is False
    assert call.error and ErrorCode.RATE_LIMITED.value in call.error


def test_plan_with_llm_still_returns_only_the_plan() -> None:
    """The original signature is kept: callers that only want the plan are unaffected."""

    plan = llm_client.plan_with_llm(_bug(), [], [], provider=FakeProvider(text=VALID_PLAN_JSON))
    assert plan is not None and plan.source == "llm"
    assert llm_client.plan_with_llm(_bug(), [], [], provider=FakeProvider(text="junk")) is None


def test_fallback_planner_marks_heuristic_and_keeps_the_reason() -> None:
    """A discarded model call must never look like model reasoning."""

    planner = fallback.get_fallback_planner(None, provider=FakeProvider(text="not json"))
    assert planner is not None

    plan = planner(_bug(), [], [])

    assert plan.source == "heuristic"
    assert len(plan.llm_calls) == 1
    assert plan.llm_calls[0].succeeded is False
    assert plan.llm_calls[0].error


def test_fallback_planner_returns_the_llm_plan_when_the_call_works() -> None:
    planner = fallback.get_fallback_planner(None, provider=FakeProvider(text=VALID_PLAN_JSON))
    assert planner is not None

    plan = planner(_bug(), [], [])

    assert plan.source == "llm"
    assert plan.facts == ["f"]
    assert plan.llm_calls[0].succeeded is True


def test_fallback_planner_is_absent_when_no_provider_is_configured() -> None:
    assert fallback.get_fallback_planner(_settings(llm_provider="heuristic")) is None
    assert fallback.get_fallback_planner(_settings(llm_provider="openrouter")) is None


def test_run_investigation_keeps_the_fallback_reason_on_the_plan() -> None:
    """End to end: the report can tell a template apart from real model output."""

    planner = fallback.get_fallback_planner(None, provider=FakeProvider(text="not json"))
    plan = run_investigation(_bug(), [], [], planner=planner)

    assert plan.source == "heuristic"
    assert plan.llm_calls and plan.llm_calls[0].succeeded is False
