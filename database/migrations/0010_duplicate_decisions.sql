-- 0010_duplicate_decisions.sql
-- Persist human duplicate-review decisions for audit/history.

CREATE TABLE IF NOT EXISTS duplicate_review_decisions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    investigation_id uuid REFERENCES investigations(id) ON DELETE SET NULL,
    candidate_record_id text NOT NULL,
    candidate_title text,
    decision text NOT NULL CHECK (decision IN ('CONFIRMED_DUPLICATE', 'RELATED', 'REJECTED')),
    reviewer text NOT NULL,
    notes text,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_duplicate_review_decisions_created
    ON duplicate_review_decisions(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_duplicate_review_decisions_investigation
    ON duplicate_review_decisions(investigation_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_duplicate_review_decisions_candidate
    ON duplicate_review_decisions(candidate_record_id, created_at DESC);
