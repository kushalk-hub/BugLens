"""Local GPT-2 provider.

Loads a GPT-2 model/tokenizer from a local path (no download at runtime).
The model is loaded once per process and reused.
"""
from __future__ import annotations

import threading
import time
from typing import Any

from ai.llm.providers import LLMProvider, LLMResult, ProviderError

_lock = threading.Lock()
_cached: dict[tuple[str, str], tuple[Any, Any]] = {}


def _load(model_path: str, device: str):
    key = (model_path, device)
    with _lock:
        if key in _cached:
            return _cached[key]
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer  # type: ignore
            import torch  # type: ignore
        except Exception as exc:
            raise ProviderError(f"Local GPT-2 dependencies unavailable: {exc}") from exc
        try:
            tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
            model = AutoModelForCausalLM.from_pretrained(model_path, local_files_only=True)
            model.to(device)
            model.eval()
            if tokenizer.pad_token is None and tokenizer.eos_token is not None:
                tokenizer.pad_token = tokenizer.eos_token
        except Exception as exc:
            raise ProviderError(f"Failed to load local GPT-2 model from '{model_path}': {exc}") from exc
        _cached[key] = (tokenizer, model)
        return _cached[key]


class LocalGPT2Provider(LLMProvider):
    name = "local_gpt2"

    def __init__(
        self,
        model_path: str,
        *,
        device: str = "cpu",
        max_new_tokens: int = 160,
        temperature: float = 0.7,
        top_p: float = 0.95,
        repetition_penalty: float = 1.1,
        timeout: float = 60.0,
    ) -> None:
        self.model_path = model_path
        self.model = model_path
        self.device = device
        self.max_new_tokens = max_new_tokens
        self.temperature = temperature
        self.top_p = top_p
        self.repetition_penalty = repetition_penalty
        self.timeout = timeout

    def complete(self, prompt: str, *, system: str | None = None, temperature: float = 0.0) -> LLMResult:
        tokenizer, model = _load(self.model_path, self.device)
        text_prompt = prompt if not system else f"{system}\n\n{prompt}"
        # Keep prompt bounded for small GPT-2 context window.
        inputs = tokenizer(text_prompt, return_tensors="pt", truncation=True, max_length=768)
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        import torch  # type: ignore
        do_sample = (temperature if temperature is not None else self.temperature) > 0
        gen_temp = temperature if temperature and temperature > 0 else self.temperature
        started = time.perf_counter()
        try:
            with torch.no_grad():
                out = model.generate(
                    **inputs,
                    max_new_tokens=self.max_new_tokens,
                    do_sample=do_sample,
                    temperature=gen_temp if do_sample else None,
                    top_p=self.top_p if do_sample else None,
                    repetition_penalty=self.repetition_penalty,
                    pad_token_id=tokenizer.pad_token_id,
                    eos_token_id=tokenizer.eos_token_id,
                )
        except Exception as exc:
            raise ProviderError(f"Local GPT-2 generation failed: {exc}") from exc
        latency_ms = (time.perf_counter() - started) * 1000
        # Decode only generated continuation.
        input_len = inputs["input_ids"].shape[1]
        generated = out[0][input_len:]
        text = tokenizer.decode(generated, skip_special_tokens=True).strip()
        prompt_tokens = int(input_len)
        completion_tokens = int(generated.shape[0])
        return LLMResult(
            text=text,
            provider=self.name,
            model=self.model_path,
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )
