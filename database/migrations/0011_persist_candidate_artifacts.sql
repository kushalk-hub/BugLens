-- Persist proposed diffs and impact reports across API workers/restarts.
CREATE TABLE IF NOT EXISTS candidate_patches (
    investigation_id uuid PRIMARY KEY REFERENCES investigations (id) ON DELETE CASCADE,
    diff             text NOT NULL,
    files_changed    jsonb NOT NULL DEFAULT '[]',
    agent_runtime    text NOT NULL,
    ran_tests        boolean NOT NULL DEFAULT false,
    created_at       timestamptz NOT NULL DEFAULT now(),
    updated_at       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS impact_analyses (
    investigation_id uuid PRIMARY KEY REFERENCES investigations (id) ON DELETE CASCADE,
    impact           jsonb NOT NULL,
    created_at       timestamptz NOT NULL DEFAULT now(),
    updated_at       timestamptz NOT NULL DEFAULT now()
);
