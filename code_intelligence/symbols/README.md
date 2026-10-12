# code_intelligence/symbols

Symbol model, scoring, and code localisation.

Suggested files:
- `model.py` — the internal `Symbol` model (file, name, type, start/end lines).
- `scoring.py` — deterministic relevance scoring (keyword overlap, stack-trace boost,
  `affected_files` boost).
- `localize.py` — `localize(bug, history) -> list[CodeLocation]`.

Rules:
- Deterministic — no LLM here.
- The `reason` must explain *why* a location was chosen; never claim it is the root cause.
- Return `[]` below the confidence threshold (an honest result).

Owner: Member 4.
