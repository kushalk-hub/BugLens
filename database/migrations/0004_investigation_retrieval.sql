-- 0004_investigation_retrieval.sql
-- What: nullable jsonb column holding retrieval diagnostics on the plan row.
-- Why:  a report must be able to say *why* evidence is missing — which
--       retrievers ran, which source was unavailable, whether reranking was a
--       cross-encoder or a fallback — instead of showing an empty
--       history_matches list that looks like "nothing was found".
-- Backfill: NULL for investigations created before this migration; reports then
--           omit the retrieval block. Fresh installs get the column from
--           database/schema.sql directly. Idempotent.

ALTER TABLE investigation_plans
    ADD COLUMN IF NOT EXISTS retrieval jsonb;
