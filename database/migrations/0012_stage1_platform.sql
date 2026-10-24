-- 0012_stage1_platform.sql
-- Additive schema for the Bug Investigation, Developer Confluence and
-- Proactive Risk Analysis sections plus the repository registry.

-- Richer bug report intake fields (all optional, existing rows stay valid).
ALTER TABLE bug_reports ADD COLUMN IF NOT EXISTS severity text;
ALTER TABLE bug_reports ADD COLUMN IF NOT EXISTS expected_behavior text;
ALTER TABLE bug_reports ADD COLUMN IF NOT EXISTS actual_behavior text;
ALTER TABLE bug_reports ADD COLUMN IF NOT EXISTS affected_service text;
ALTER TABLE bug_reports ADD COLUMN IF NOT EXISTS environment text;
ALTER TABLE bug_reports ADD COLUMN IF NOT EXISTS time_range_start timestamptz;
ALTER TABLE bug_reports ADD COLUMN IF NOT EXISTS time_range_end timestamptz;

DO $$ BEGIN
    ALTER TABLE bug_reports ADD CONSTRAINT bug_reports_severity_check
        CHECK (severity IS NULL OR severity IN ('CRITICAL','HIGH','MEDIUM','LOW','INFO'));
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- Registered GitHub repositories and their local clone/index status.
CREATE TABLE IF NOT EXISTS repositories (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      uuid NOT NULL DEFAULT '00000000-0000-0000-0000-000000000001'
                    REFERENCES projects(id) ON DELETE CASCADE,
    name            text NOT NULL,
    url             text NOT NULL,
    branch          text NOT NULL DEFAULT 'main',
    status          text NOT NULL DEFAULT 'REGISTERED'
                    CHECK (status IN ('REGISTERED','CLONING','INDEXING','READY','FAILED')),
    workspace_path  text,
    commit_sha      text,
    files_indexed   integer NOT NULL DEFAULT 0,
    symbols_indexed integer NOT NULL DEFAULT 0,
    edges_indexed   integer NOT NULL DEFAULT 0,
    last_error      text,
    indexed_at      timestamptz,
    created_at      timestamptz NOT NULL DEFAULT now(),
    updated_at      timestamptz NOT NULL DEFAULT now(),
    UNIQUE (project_id, url, branch)
);
CREATE INDEX IF NOT EXISTS idx_repositories_project_created
    ON repositories(project_id, created_at DESC);

-- Developer Confluence pages generated from investigation evidence.
CREATE TABLE IF NOT EXISTS documentation_pages (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id       uuid NOT NULL DEFAULT '00000000-0000-0000-0000-000000000001'
                     REFERENCES projects(id) ON DELETE CASCADE,
    investigation_id uuid REFERENCES investigations(id) ON DELETE SET NULL,
    title            text NOT NULL,
    slug             text NOT NULL,
    body_markdown    text NOT NULL,
    status           text NOT NULL DEFAULT 'DRAFT'
                     CHECK (status IN ('DRAFT','PUBLISHED')),
    generated_from   jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at       timestamptz NOT NULL DEFAULT now(),
    updated_at       timestamptz NOT NULL DEFAULT now(),
    published_at     timestamptz,
    UNIQUE (project_id, slug)
);
CREATE INDEX IF NOT EXISTS idx_documentation_pages_project_created
    ON documentation_pages(project_id, created_at DESC);

-- Persisted proactive release-risk analyses.
CREATE TABLE IF NOT EXISTS risk_analyses (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      uuid NOT NULL DEFAULT '00000000-0000-0000-0000-000000000001'
                    REFERENCES projects(id) ON DELETE CASCADE,
    repository_id   uuid REFERENCES repositories(id) ON DELETE SET NULL,
    scope           text NOT NULL DEFAULT 'project',
    score           integer NOT NULL CHECK (score BETWEEN 0 AND 100),
    level           text NOT NULL CHECK (level IN ('LOW','MEDIUM','HIGH','CRITICAL')),
    modules         jsonb NOT NULL DEFAULT '[]'::jsonb,
    evidence        jsonb NOT NULL DEFAULT '[]'::jsonb,
    recommendations jsonb NOT NULL DEFAULT '[]'::jsonb,
    inputs          jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_risk_analyses_project_created
    ON risk_analyses(project_id, created_at DESC);
