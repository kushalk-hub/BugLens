-- 0002_investigation_plans.sql
-- What: add investigation_plans, storing the deterministic planner output
--       (facts / hypotheses / steps / unknowns) for an investigation.
-- Why: the backend must reconstruct the report from persisted state instead of
--      an in-memory dictionary, so reports survive restarts and multiple workers.
-- Backfill: none needed; plans are written on investigation creation.

CREATE TABLE IF NOT EXISTS investigation_plans (
    investigation_id uuid PRIMARY KEY REFERENCES investigations (id) ON DELETE CASCADE,
    facts            jsonb NOT NULL DEFAULT '[]',
    hypotheses       jsonb NOT NULL DEFAULT '[]',
    steps            jsonb NOT NULL DEFAULT '[]',
    unknowns         jsonb NOT NULL DEFAULT '[]',
    source           text NOT NULL DEFAULT 'heuristic'
                     CHECK (source IN ('heuristic','llm','fallback')),
    created_at       timestamptz NOT NULL DEFAULT now(),
    updated_at       timestamptz NOT NULL DEFAULT now()
);

DROP TRIGGER IF EXISTS trg_investigation_plans_updated_at ON investigation_plans;
CREATE TRIGGER trg_investigation_plans_updated_at
    BEFORE UPDATE ON investigation_plans
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
