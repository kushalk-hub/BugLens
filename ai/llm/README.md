# ai/llm

The single, provider-agnostic LLM access layer.

Suggested files:
- `client.py` — `call_llm(prompt, schema)`; picks the provider; retries once; validates JSON.
- `providers.py` — `OpenRouterProvider`, `OllamaProvider` behind a common interface.
- `fallback.py` — deterministic template plan used when the LLM is unavailable.

Rules:
- One provider is active, chosen by `LLM_PROVIDER` (openrouter | ollama).
- Never hard-code API limits; surface quota errors as `RATE_LIMITED` and fall back.
- Log tokens and latency; never log keys.
- Do not execute any command the model returns.

Owner: Member 2.
