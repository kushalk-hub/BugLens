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


def test_get_planner_none_for_heuristic_and_callable_otherwise() -> None:
    assert llm_client.get_planner(_settings(llm_provider="heuristic")) is None
    planner = llm_client.get_planner(
        _settings(llm_provider="openrouter", openrouter_api_key="sk-test")
    )
    assert callable(planner)


# --------------------------------------------------------------------------- graph integration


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
