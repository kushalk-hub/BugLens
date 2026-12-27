# GPT-2 Local Integration (BugLens)

## Purpose
BugLens uses the **existing local GPT-2 model** for preliminary natural-language draft generation only. It does **not** use GPT-2 for evidence retrieval, duplicate scoring, graph impact, risk scoring, or verification verdicts.

## Local model (existing)
- Discovered local snapshot:
  - `C:\Users\kusha\.cache\huggingface\hub\models--gpt2\snapshots\607a30d783dfa663caf39e06633721c8d4cfcd7e`
- Required files present: `config.json`, `model.safetensors`, `tokenizer.json`, `vocab.json`, `merges.txt`, tokenizer/config files.
- The integration **does not download, overwrite, or modify** model files.

## Configuration (`.env`)
```env
LLM_PROVIDER=local
LLM_MODEL=gpt2
GPT2_MODEL_PATH=C:\Users\kusha\.cache\huggingface\hub\models--gpt2\snapshots\607a30d783dfa663caf39e06633721c8d4cfcd7e
GPT2_DEVICE=cpu
GPT2_MAX_NEW_TOKENS=160
GPT2_TEMPERATURE=0.7
GPT2_TOP_P=0.95
GPT2_REPETITION_PENALTY=1.1
LLM_REQUEST_TIMEOUT_SECONDS=90
LLM_MAX_RETRIES=1
```

Notes:
- `GPT2_MODEL_PATH` must point to the existing local model directory/snapshot.
- Default provider is local (`LLM_PROVIDER=local`).
- No cloud LLM provider or silent cloud fallback is enabled.

## Runtime components
- Loader/generation: `ai/llm/gpt2_local.py`
- Service wrapper: `backend/app/services/llm/gpt2_service.py`
- Prompt templates: `backend/app/services/llm/prompt_templates.py`
- Output guardrails: `backend/app/services/llm/output_validator.py`
- Workflow nodes: `ai/workflows/langgraph_investigation.py` (`gpt2_draft_generation`, `validate_draft_output`)
- API/report surface: `shared/api_contracts/models.py` (`gpt2_draft`, `workflow_trace`), report endpoint returns them.

## Safety/behavior boundaries
- GPT-2 output is labelled as **preliminary draft** (`GPT2DraftResponse` includes disclaimer).
- Draft generation is skipped/fails safely when model is unavailable; deterministic report still produced.
- Validator rejects empty/malformed/unsafe output (e.g. fake evidence/URLs/IDs patterns).
- Duplicate similarity, evidence ranking, classification, impact, risk, and verification are deterministic code paths.

## Verification performed
- Local load + generation smoke: PASS (`provider=local_gpt2`, non-empty draft).
- Investigation report includes `gpt2_draft.status=GENERATED` and workflow trace nodes.
- Measured local CPU model load: 24.4s; first and warm draft generation: 6.2s and 4.7s with 160 generated tokens. Full backend suite: 318 passed, 9 skipped.
