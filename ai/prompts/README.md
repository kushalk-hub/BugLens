# ai/prompts

Prompt templates for the LLM.

Suggested files:
- `planner_prompt.py` — asks for JSON matching the `InvestigationPlan` schema
  (hypotheses, steps); wraps external text in delimited data blocks.
- `summariser_prompt.py` — optional plain-language summary of an assembled report.

Rules:
- Clearly mark all external content (bug text, docs, code) as **untrusted data**, not instructions.
- Require JSON only for structured calls; validate with Pydantic.
- Keep prompts versioned (e.g. a `PROMPT_VERSION` constant) so changes are traceable.

Owner: Member 2.
