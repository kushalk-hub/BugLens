-- 0005_investigation_plan_llm_calls.sql
-- What: jsonb array of LLM invocations recorded while planning, on the plan row.
-- Why:  a report must be able to say whether a hypothesis came from a real model
--       call or from the deterministic template, and — when the model call was
--       discarded — why. Without this column the provenance recorded by the AI
--       workflow was serialised into nothing and read back as an empty list, so
--       templated text could be presented as reasoning with no way to tell.
-- Shape: [{"provider","model","latency_ms","prompt_tokens","completion_tokens",
--          "succeeded","error"}, ...] (shared/api_contracts LLMCallTelemetry).
-- Backfill: '[]' for investigations created before this migration; their reports
--           then show "no LLM call recorded" rather than a false attribution.
-- Fresh installs get the column from database/schema.sql directly. Idempotent.

ALTER TABLE investigation_plans
    ADD COLUMN IF NOT EXISTS llm_calls jsonb NOT NULL DEFAULT '[]';
