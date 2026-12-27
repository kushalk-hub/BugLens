"""Dedicated local GPT-2 investigation draft service.

GPT-2 is used only for draft natural-language generation from verified evidence.
It does not calculate similarity, risk, or verification status.
"""
from __future__ import annotations

import threading
from typing import Any

from ai.llm.gpt2_local import LocalGPT2Provider
from backend.app.core.config import get_settings
from backend.app.services.llm.prompt_templates import build_draft_prompt
from backend.app.services.llm.output_validator import validate_draft

_LOCK = threading.Lock()
_INSTANCE: LocalGPT2Provider | None = None


def get_gpt2_provider() -> LocalGPT2Provider | None:
    global _INSTANCE
    s = get_settings()
    model_path = (s.gpt2_model_path or "").strip()
    if not model_path:
        return None
    with _LOCK:
        if _INSTANCE is None or _INSTANCE.model_path != model_path:
            _INSTANCE = LocalGPT2Provider(
                model_path,
                device=s.gpt2_device,
                max_new_tokens=s.gpt2_max_new_tokens,
                temperature=s.gpt2_temperature,
                top_p=s.gpt2_top_p,
                repetition_penalty=s.gpt2_repetition_penalty,
                timeout=s.llm_timeout_seconds,
            )
    return _INSTANCE


def generate_investigation_draft(
    *,
    title: str,
    description: str,
    facts: list[str],
    duplicate_candidates: list[dict[str, Any]],
    hypotheses: list[dict[str, Any]],
    fix_recommendations: list[str],
) -> dict[str, Any]:
    """Generate a labelled, non-authoritative draft from verified evidence."""
    provider = get_gpt2_provider()
    if provider is None:
        return {
            "status": "UNAVAILABLE",
            "text": "",
            "model": None,
            "reason": "GPT2_MODEL_PATH is not configured.",
        }
    prompt = build_draft_prompt(
        title=title,
        description=description,
        facts=facts,
        duplicate_candidates=duplicate_candidates,
        hypotheses=hypotheses,
        fix_recommendations=fix_recommendations,
    )
    holder: dict[str, Any] = {}

    def worker():
        try:
            holder["result"] = provider.complete(prompt, temperature=provider.temperature)
        except BaseException as exc:  # noqa: BLE001
            holder["exc"] = exc

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    t.join(provider.timeout)
    if t.is_alive():
        return {"status": "TIMEOUT", "text": "", "model": provider.model_path, "reason": f"Exceeded {provider.timeout}s"}
    if "exc" in holder:
        return {"status": "ERROR", "text": "", "model": provider.model_path, "reason": str(holder["exc"])[:400]}
    result = holder["result"]
    ok, text, reason = validate_draft(result.text)
    return {
        "status": "GENERATED" if ok else "INVALID",
        "text": text if ok else "",
        "model": provider.model_path,
        "provider": provider.name,
        "latency_ms": round(result.latency_ms, 1),
        "prompt_tokens": result.prompt_tokens,
        "completion_tokens": result.completion_tokens,
        "reason": reason,
        "disclaimer": "GPT-2 draft text is preliminary and not verified evidence.",
    }
