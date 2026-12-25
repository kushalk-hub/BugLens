"""Provider-agnostic LLM client.

``call_llm`` runs a prompt through the configured provider with retries and turns
quota errors into ``RATE_LIMITED``. ``plan_with_llm_detailed`` is the
investigation-specific helper: it asks for JSON, validates it into an
``InvestigationPlan`` and returns ``(plan, telemetry)`` — the telemetry always
records what happened, including *why* a plan could not be produced, so a caller
that falls back to the deterministic planner can say so instead of presenting
templated text as reasoning. Keys are never logged.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from typing import Any

from ai.llm.providers import LLMProvider, LLMResult, ProviderError
from ai.prompts.planner_prompt import SYSTEM_PROMPT, build_user_prompt
from shared.api_contracts.models import InvestigationPlan, LLMCallTelemetry
from shared.errors import BugLensError, ErrorCode

logger = logging.getLogger("buglens.ai.llm")


def _complete_with_timeout(provider, prompt, system, temperature, timeout):
    """Run provider.complete in a worker thread with a hard wall-clock timeout.

    httpx's read timeout resets on every chunk, so a slow-streaming model can
    run for minutes without tripping it. This enforces a true total deadline.
    """
    holder: dict = {}

    def worker():
        try:
            holder["result"] = provider.complete(prompt, system=system, temperature=temperature)
        except BaseException as exc:  # noqa: BLE001 - propagate any failure
            holder["exc"] = exc

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    thread.join(timeout)
    if thread.is_alive():
        raise TimeoutError(f"LLM call exceeded {timeout}s wall-clock limit")
    if "exc" in holder:
        raise holder["exc"]
    return holder["result"]


def parse_json_object(text: str) -> dict[str, Any]:
    """Extract the first JSON object from a model reply (tolerates code fences)."""

    content = (text or "").strip()
    if content.startswith("```"):
        first_newline = content.find("\n")
        content = content[first_newline + 1 :] if first_newline != -1 else ""
        fence_end = content.rfind("```")
        if fence_end != -1:
            content = content[:fence_end]
    start = content.find("{")
    end = content.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("No JSON object found in the LLM response.")
    return json.loads(content[start : end + 1])


def call_llm(
    prompt: str,
    *,
    provider: LLMProvider,
    schema: Any = None,
    system: str | None = None,
    retries: int = 1,
    temperature: float = 0.0,
) -> LLMResult:
    """Call ``provider`` once (plus ``retries`` retries) and return the result.

    Raises ``BugLensError(RATE_LIMITED)`` on quota errors and
    ``BugLensError(UPSTREAM_ERROR)`` if every attempt fails. When ``schema`` is a
    Pydantic model, the reply must contain JSON valid against it.
    """

    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            timeout = provider.timeout if hasattr(provider, "timeout") else 15.0
            result = _complete_with_timeout(provider, prompt, system, temperature, timeout)
        except ProviderError as exc:
            if exc.rate_limited:
                logger.warning("llm rate limited provider=%s", provider.name)
                raise BugLensError(ErrorCode.RATE_LIMITED, str(exc)) from exc
            last_error = exc
        except Exception as exc:  # noqa: BLE001 - retry then surface upstream error
            last_error = exc
        else:
            if schema is not None:
                schema.model_validate(parse_json_object(result.text))
            logger.info(
                "llm call provider=%s model=%s latency_ms=%.0f tokens=%s/%s",
                result.provider,
                result.model,
                result.latency_ms,
                result.prompt_tokens,
                result.completion_tokens,
            )
            return result
        logger.warning(
            "llm attempt %d/%d failed provider=%s", attempt + 1, retries + 1, provider.name
        )
    raise BugLensError(
        ErrorCode.UPSTREAM_ERROR, f"LLM provider '{provider.name}' failed: {last_error}"
    ) from last_error


def _normalise_status(value: Any) -> Any:
    return value.strip().upper() if isinstance(value, str) else value


def _normalise_plan_payload(data: Any) -> Any:
    """Upper-case status fields so lower-case model output still validates."""

    if not isinstance(data, dict):
        return data
    for step in data.get("steps") or []:
        if isinstance(step, dict) and "status" in step:
            step["status"] = _normalise_status(step["status"])
    for hypothesis in data.get("hypotheses") or []:
        if isinstance(hypothesis, dict) and "status" in hypothesis:
            hypothesis["status"] = _normalise_status(hypothesis["status"])
    return data


def plan_with_llm(
    bug: object,
    history_matches: list | None,
    code_locations: list | None,
    *,
    provider: LLMProvider,
) -> InvestigationPlan | None:
    """Return an LLM-produced plan, or ``None`` when the LLM is unusable."""

    return plan_with_llm_detailed(
        bug, history_matches, code_locations, provider=provider
    )[0]


def _model_of(provider: LLMProvider) -> str:
    return getattr(provider, "model", "") or "unknown"


def plan_with_llm_detailed(
    bug: object,
    history_matches: list | None,
    code_locations: list | None,
    *,
    provider: LLMProvider,
    retries: int = 0,
) -> tuple[InvestigationPlan | None, LLMCallTelemetry]:
    """Return ``(plan, telemetry)``; the telemetry is always populated.

    On success the plan is an ``InvestigationPlan`` with ``source="llm"`` and the
    telemetry records the real model, latency and token counts. On *any* failure
    the plan is ``None`` and the telemetry has ``succeeded=False`` plus a
    human-readable ``error`` naming what went wrong — so a caller that falls back
    to the deterministic plan can say why instead of presenting templated text as
    reasoning. Never raises.

    ``retries`` is extra attempts per call (``LLM_MAX_RETRIES``). Malformed model
    output is retried too, because a free model router may route one attempt to a
    model that answers in prose.
    """

    prompt = build_user_prompt(bug, history_matches, code_locations)
    started = time.perf_counter()
    result: LLMResult | None = None

    def failed(error: str) -> tuple[None, LLMCallTelemetry]:
        return (
            None,
            LLMCallTelemetry(
                provider=result.provider if result is not None else provider.name,
                model=result.model if result is not None else _model_of(provider),
                latency_ms=(
                    result.latency_ms
                    if result is not None
                    else (time.perf_counter() - started) * 1000.0
                ),
                succeeded=False,
                error=error[:300],
            ),
        )

    attempts = max(0, retries) + 1
    last_failure = ""
    for attempt in range(attempts):
        result = None
        try:
            result = call_llm(prompt, provider=provider, system=SYSTEM_PROMPT, retries=0)
            data = _normalise_plan_payload(parse_json_object(result.text))
            data["source"] = "llm"
            plan = InvestigationPlan.model_validate(data)
        except BugLensError as exc:
            # A rate limit or upstream failure is not retried here: ``call_llm``
            # already exhausted its own attempts, and retrying a quota error only
            # burns quota.
            logger.warning(
                "llm planning unavailable (code=%s); falling back to the heuristic plan",
                exc.code.value,
            )
            return failed(f"{exc.code.value}: {exc.message}")
        except (ValueError, TypeError) as exc:
            last_failure = f"{type(exc).__name__}: {exc}"
            logger.warning(
                "llm planning returned unusable output on attempt %d/%d (%s)",
                attempt + 1,
                attempts,
                type(exc).__name__,
            )
            continue

        plan.llm_calls.append(
            LLMCallTelemetry(
                provider=result.provider,
                model=result.model,
                latency_ms=result.latency_ms,
                prompt_tokens=result.prompt_tokens,
                completion_tokens=result.completion_tokens,
                succeeded=True,
            )
        )
        return plan, plan.llm_calls[-1]

    logger.warning("llm planning unusable after %d attempt(s); using the heuristic plan", attempts)
    return failed(last_failure)
