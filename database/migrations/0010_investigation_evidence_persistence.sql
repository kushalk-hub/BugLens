-- Persist the investigation evidence shape used by the current repository.
-- Safe for existing volumes and fresh schema.sql installations.
ALTER TABLE investigation_plans
    ADD COLUMN IF NOT EXISTS llm_calls jsonb NOT NULL DEFAULT '[]';

CREATE TABLE IF NOT EXISTS investigation_history_matches (
    id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    investigation_id    uuid NOT NULL REFERENCES investigations (id) ON DELETE CASCADE,
    record_id           text NOT NULL,
    title               text NOT NULL,
    source_url          text,
    source_type         text NOT NULL CHECK (source_type IN
                        ('MANUAL','JIRA','GITHUB_ISSUE','GITHUB_PR','CONFLUENCE','RCA','SYNTHETIC','BUGZILLA')),
    score               double precision NOT NULL DEFAULT 0,
    snippet             text NOT NULL DEFAULT '',
    affected_files      jsonb NOT NULL DEFAULT '[]',
    synthetic           boolean NOT NULL DEFAULT false,
    external_id         text,
    space               text,
    component           text,
    section             text,
    root_cause          text,
    resolution          text,
    source_modified_at  timestamptz,
    rerank_score        double precision,
    created_at          timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_investigation_history_matches
    ON investigation_history_matches (investigation_id, id);
