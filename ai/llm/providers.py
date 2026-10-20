"""Concrete LLM providers behind one small interface.

A provider turns a prompt into text. Two real providers are implemented —
OpenRouter (hosted, OpenAI-compatible) and Ollama (local) — plus a provider
factory that maps the ``LLM_PROVIDER`` setting onto one of them. Both HTTP
providers accept an injected ``httpx``-like client so tests never touch the
network.

Rules: never log or store API keys, surface quota errors as retryable/rate
limited, and never execute a command the model returns.
"""

from __future__ import annotations

import time
from typing import Any

import httpx

DEFAULT_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_TIMEOUT_SECONDS = 60.0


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


def _messages(prompt: str, system: str | None) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    return messages


class _HttpProvider(LLMProvider):
    """Shared httpx plumbing: lazy client creation and error translation."""

    def __init__(self, *, timeout: float, client: Any = None) -> None:
        self.timeout = timeout
        self._client = client

    def _http(self) -> Any:
        if self._client is None:
            self._client = httpx.Client(timeout=self.timeout)
        return self._client

    def _post(self, url: str, payload: dict, headers: dict[str, str] | None = None) -> Any:
        start = time.perf_counter()
        try:
            response = self._http().post(url, json=payload, headers=headers)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            raise ProviderError(
                f"{self.name} returned HTTP {status}.", rate_limited=status in (402, 403, 429)
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderError(f"{self.name} request failed: {exc}") from exc
        return response, (time.perf_counter() - start) * 1000


class OpenRouterProvider(_HttpProvider):
    """OpenRouter chat-completions provider (OpenAI-compatible)."""

    name = "openrouter"

    def __init__(
        self,
        api_key: str,
        model: str,
        *,
        base_url: str = "https://openrouter.ai/api/v1",
        timeout: float = 30.0,
        client: Any = None,
    ) -> None:
        super().__init__(timeout=timeout, client=client)
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY is required for the openrouter provider.")
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    def complete(
        self, prompt: str, *, system: str | None = None, temperature: float = 0.0
    ) -> LLMResult:
        payload = {
            "model": self.model,
            "messages": _messages(prompt, system),
            "temperature": temperature,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        response, latency_ms = self._post(
            f"{self.base_url}/chat/completions", payload, headers
        )
        data = response.json()
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ValueError(f"Unexpected OpenRouter response shape: {exc}") from exc
        usage = data.get("usage") or {}
        return LLMResult(
            text=text or "",
            provider=self.name,
            model=data.get("model", self.model),
            latency_ms=latency_ms,
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
        )


class OllamaProvider(_HttpProvider):
    """Local Ollama chat provider."""

    name = "ollama"

    def __init__(
        self,
        model: str,
        *,
        base_url: str = "http://localhost:11434",
        timeout: float = 30.0,
        client: Any = None,
    ) -> None:
        super().__init__(timeout=timeout, client=client)
        self.model = model
        self.base_url = base_url.rstrip("/")

    def complete(
        self, prompt: str, *, system: str | None = None, temperature: float = 0.0
    ) -> LLMResult:
        payload = {
            "model": self.model,
            "messages": _messages(prompt, system),
            "stream": False,
            "options": {"temperature": temperature},
        }
        response, latency_ms = self._post(f"{self.base_url}/api/chat", payload)
        data = response.json()
        try:
            text = data["message"]["content"]
        except (KeyError, TypeError) as exc:
            raise ValueError(f"Unexpected Ollama response shape: {exc}") from exc
        return LLMResult(
            text=text or "",
            provider=self.name,
            model=self.model,
            latency_ms=latency_ms,
        )


def get_provider(settings: Any = None) -> LLMProvider | None:
    """Build the configured provider, or ``None`` for the heuristic planner.

    Accepts any settings-like object exposing ``llm_provider`` and the relevant
    provider fields (both ``backend.app.core.config.Settings`` and
    ``ai.config.Settings`` qualify). ``heuristic`` or an incomplete configuration
    yields ``None`` so the caller falls back to the deterministic plan.
    """

    if settings is None:
        from ai.config import get_settings

        settings = get_settings()

    provider = (getattr(settings, "llm_provider", "") or "").strip().lower()
    timeout = float(getattr(settings, "llm_timeout_seconds", 30.0) or 30.0)

    if provider == "openrouter":
        api_key = getattr(settings, "openrouter_api_key", "") or ""
        if not api_key:
            return None
        model = getattr(settings, "openrouter_model", "") or "openai/gpt-4o-mini"
        base_url = (
            getattr(settings, "openrouter_base_url", "") or "https://openrouter.ai/api/v1"
        )
        return OpenRouterProvider(api_key, model, base_url=base_url, timeout=timeout)
    if provider == "ollama":
        model = getattr(settings, "ollama_model", "") or "llama3.1"
        base_url = getattr(settings, "ollama_base_url", "") or "http://localhost:11434"
        return OllamaProvider(model, base_url=base_url, timeout=timeout)
    return None
