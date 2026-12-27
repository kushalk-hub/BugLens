"""Local GPT-2 provider interface and factory."""

from __future__ import annotations

from typing import Any


class ProviderError(RuntimeError):
    """Raised when a provider cannot fulfil a request."""

    def __init__(self, message: str, *, rate_limited: bool = False) -> None:
        super().__init__(message)
        self.rate_limited = rate_limited


class LLMResult:
    """A single completion plus lightweight telemetry."""

    __slots__ = (
        "text",
        "provider",
        "model",
        "latency_ms",
        "prompt_tokens",
        "completion_tokens",
    )

    def __init__(
        self,
        text: str,
        *,
        provider: str,
        model: str,
        latency_ms: float,
        prompt_tokens: int | None = None,
        completion_tokens: int | None = None,
    ) -> None:
        self.text = text
        self.provider = provider
        self.model = model
        self.latency_ms = latency_ms
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens

    def __repr__(self) -> str:
        return (
            f"LLMResult(provider={self.provider!r}, model={self.model!r}, "
            f"latency_ms={self.latency_ms:.1f})"
        )


class LLMProvider:
    """Common interface; subclasses implement :meth:`complete`."""

    name = "base"

    def complete(
        self, prompt: str, *, system: str | None = None, temperature: float = 0.0
    ) -> LLMResult:
        raise NotImplementedError


def get_provider(settings: Any = None) -> LLMProvider | None:
    """Build only the existing local GPT-2 provider, or ``None`` for deterministic planning."""

    if settings is None:
        from ai.config import get_settings

        settings = get_settings()

    provider = (getattr(settings, "llm_provider", "") or "").strip().lower()
    timeout = float(getattr(settings, "llm_timeout_seconds", 30.0) or 30.0)

    # BugLens intentionally supports only its mounted local GPT-2 model.
    # Heuristic planning is deterministic and is handled by the workflow, not
    # by an alternative model provider.
    if provider in {"local", "gpt2", "local_gpt2"}:
        model_path = (getattr(settings, "gpt2_model_path", "") or "").strip()
        if not model_path:
            return None
        from ai.llm.gpt2_local import LocalGPT2Provider
        return LocalGPT2Provider(
            model_path,
            device=(getattr(settings, "gpt2_device", "cpu") or "cpu"),
            max_new_tokens=int(getattr(settings, "gpt2_max_new_tokens", 160) or 160),
            temperature=float(getattr(settings, "gpt2_temperature", 0.7) or 0.7),
            top_p=float(getattr(settings, "gpt2_top_p", 0.95) or 0.95),
            repetition_penalty=float(getattr(settings, "gpt2_repetition_penalty", 1.1) or 1.1),
            timeout=timeout,
        )
    return None
