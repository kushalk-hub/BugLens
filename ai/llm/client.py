"""Provider-agnostic LLM client.

``call_llm`` runs a prompt through the configured provider with a single retry
and turns quota errors into ``RATE_LIMITED``. ``plan_with_llm`` is the
investigation-specific helper: it asks for JSON, validates it into an
``InvestigationPlan`` and returns ``None`` on *any* failure so the caller can fall
back to the deterministic planner. Keys are never logged.
"""

from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable
from typing import Any

from ai.llm.providers import LLMProvider, LLMResult, ProviderError, get_provider
from ai.prompts.planner_prompt import SYSTEM_PROMPT, build_user_prompt
from shared.api_contracts.models import InvestigationPlan, LLMCallTelemetry
from shared.errors import BugLensError, ErrorCode

logger = logging.getLogger("buglens.ai.llm")

Planner = Callable[[object, list, list], "InvestigationPlan | None"]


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

    prompt = build_user_prompt(bug, history_matches, code_locations)
    try:
        result = call_llm(prompt, provider=provider, system=SYSTEM_PROMPT, retries=0)
        data = _normalise_plan_payload(parse_json_object(result.text))
        data["source"] = "llm"
        plan = InvestigationPlan.model_validate(data)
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
        return plan
    except BugLensError as exc:
        logger.warning("llm planning unavailable (code=%s); using heuristic plan", exc.code)
        return None
    except (ValueError, TypeError) as exc:
        logger.warning("llm planning returned invalid output (%s); using heuristic plan", exc)
        return None


def get_planner(settings: Any = None) -> Planner | None:
    """Return a planner callable for the configured provider, or ``None``."""

    provider = get_provider(settings)
    if provider is None:
        return None

    def _planner(bug: object, history_matches: list, code_locations: list):
        return plan_with_llm(bug, history_matches, code_locations, provider=provider)

    return _planner
