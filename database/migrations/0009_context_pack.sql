-- 0009_context_pack.sql
-- Persist the validated, versioned evidence bundle returned with investigation reports.
ALTER TABLE investigations ADD COLUMN IF NOT EXISTS context_pack jsonb;
