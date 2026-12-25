-- 0008_auth_projects.sql
-- Add users, sessions, project membership, and tenant keys for investigations/documents.
-- Existing rows are assigned to the deterministic legacy project for safe upgrade.

CREATE TABLE IF NOT EXISTS users (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email text NOT NULL UNIQUE,
    display_name text NOT NULL,
    password_hash text NOT NULL,
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS projects (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name text NOT NULL,
    slug text NOT NULL UNIQUE,
    archived_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS project_members (
    project_id uuid NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role text NOT NULL CHECK (role IN ('ADMIN','PROJECT_MANAGER','DEVELOPER','QA_ENGINEER','VIEWER')),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (project_id,user_id)
);
CREATE INDEX IF NOT EXISTS idx_project_members_user ON project_members(user_id,project_id);

CREATE TABLE IF NOT EXISTS auth_sessions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash text NOT NULL UNIQUE,
    csrf_hash text NOT NULL,
    expires_at timestamptz NOT NULL,
    revoked_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_auth_sessions_user_expiry ON auth_sessions(user_id,expires_at);

INSERT INTO projects (id,name,slug)
VALUES ('00000000-0000-0000-0000-000000000001','Legacy BugLens Project','legacy')
ON CONFLICT (id) DO NOTHING;

ALTER TABLE investigations ADD COLUMN IF NOT EXISTS project_id uuid;
UPDATE investigations SET project_id='00000000-0000-0000-0000-000000000001' WHERE project_id IS NULL;
ALTER TABLE investigations ALTER COLUMN project_id SET DEFAULT '00000000-0000-0000-0000-000000000001';
ALTER TABLE investigations ALTER COLUMN project_id SET NOT NULL;
CREATE INDEX IF NOT EXISTS idx_investigations_project_created ON investigations(project_id,created_at DESC);
DO $$ BEGIN
    ALTER TABLE investigations ADD CONSTRAINT investigations_project_id_fkey
        FOREIGN KEY (project_id) REFERENCES projects(id);
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS project_id uuid;
UPDATE indexed_documents SET project_id='00000000-0000-0000-0000-000000000001' WHERE project_id IS NULL;
ALTER TABLE indexed_documents ALTER COLUMN project_id SET DEFAULT '00000000-0000-0000-0000-000000000001';
ALTER TABLE indexed_documents ALTER COLUMN project_id SET NOT NULL;
CREATE INDEX IF NOT EXISTS idx_indexed_documents_project ON indexed_documents(project_id);
DO $$ BEGIN
    ALTER TABLE indexed_documents ADD CONSTRAINT indexed_documents_project_id_fkey
        FOREIGN KEY (project_id) REFERENCES projects(id);
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

ALTER TABLE review_decisions ADD COLUMN IF NOT EXISTS reviewer_user_id uuid;
DO $$ BEGIN
    ALTER TABLE review_decisions ADD CONSTRAINT review_decisions_reviewer_user_id_fkey
        FOREIGN KEY (reviewer_user_id) REFERENCES users(id) ON DELETE SET NULL;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;
