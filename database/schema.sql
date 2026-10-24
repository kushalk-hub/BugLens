-- ============================================================================
-- BugLens database schema (PostgreSQL 16)
-- Reruns safe on a fresh DB: uses IF NOT EXISTS throughout.
-- Enum values mirror shared/enums/status.py. Keep both in sync.
-- Design doc: docs/database/DATABASE_DESIGN.md
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ---------------------------------------------------------------------------
-- updated_at helper
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ---------------------------------------------------------------------------
-- investigations
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS investigations (
    id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    status              text NOT NULL DEFAULT 'PENDING'
                        CHECK (status IN ('PENDING','RUNNING','COMPLETED','BLOCKED','FAILED','NEEDS_REVIEW')),
    verification_status text
                        CHECK (verification_status IS NULL OR verification_status IN ('VERIFIED','NOT_VERIFIED','NEEDS_REVIEW')),
    repo_url            text,
    commit_sha          text,
    run_error           text,
    created_at          timestamptz NOT NULL DEFAULT now(),
    updated_at          timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_investigations_status ON investigations (status);
CREATE INDEX IF NOT EXISTS idx_investigations_created_at ON investigations (created_at DESC);

DROP TRIGGER IF EXISTS trg_investigations_updated_at ON investigations;
CREATE TRIGGER trg_investigations_updated_at
    BEFORE UPDATE ON investigations
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- bug_reports (1:1 with investigations)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bug_reports (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    investigation_id uuid NOT NULL UNIQUE REFERENCES investigations (id) ON DELETE CASCADE,
    title            text NOT NULL CHECK (char_length(btrim(title)) BETWEEN 1 AND 200),
    description      text NOT NULL CHECK (char_length(description) <= 10000),
    repro_steps      text CHECK (repro_steps IS NULL OR char_length(repro_steps) <= 5000),
    stack_trace      text CHECK (stack_trace IS NULL OR char_length(stack_trace) <= 20000),
    source           text NOT NULL DEFAULT 'MANUAL'
                     CHECK (source IN ('MANUAL','JIRA','GITHUB_ISSUE','GITHUB_PR','CONFLUENCE','RCA','SYNTHETIC','BUGZILLA')),
    jira_key         text CHECK (jira_key IS NULL OR jira_key ~ '^[A-Z][A-Z0-9]+-[0-9]+$'),
    created_at       timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_bug_reports_jira_key ON bug_reports (jira_key);

-- ---------------------------------------------------------------------------
-- indexed_documents (historical knowledge: Jira / RCA / PR / commit)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS indexed_documents (
    id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    source_type    text NOT NULL
                   CHECK (source_type IN ('MANUAL','JIRA','GITHUB_ISSUE','GITHUB_PR','CONFLUENCE','RCA','SYNTHETIC','BUGZILLA')),
    external_id    text NOT NULL,
    title          text NOT NULL,
    body           text NOT NULL,
    source_url     text,
    affected_files text[] NOT NULL DEFAULT '{}',
    synthetic      boolean NOT NULL DEFAULT true,
    content_hash   text NOT NULL,

    -- Document taxonomy and provenance (migration 0005).
    -- document_type says WHAT the record is (BUG, COMMENT, LOG,
    -- RESOLUTION_REPORT, CONFLUENCE, RCA, ISSUE, PR, MANUAL); source_type says
    -- WHERE it came from. data_origin records 'synthetic' vs 'real'.
    document_type      text,
    data_origin        text NOT NULL DEFAULT 'real',
    verification_status text,
    related_bug_id     text,
    source_uri         text,
    ingest_batch       text,

    -- Source identity (source-aware retrieval) and structured metadata.
    source_system     text NOT NULL DEFAULT '',
    space_key         text,
    project_key       text,
    component         text,
    metadata          jsonb NOT NULL DEFAULT '{}',
    source_modified_at timestamptz,
    last_indexed_at   timestamptz NOT NULL DEFAULT now(),

    -- Indexing / embedding observability. Allowed values (enforced in Python,
    -- shared/api_contracts + retrieval.ingest):
    --   indexing_status : PENDING | INDEXED | FAILED | SKIPPED
    --   embedding_status: EMBEDDED | FAILED | STALE | SKIPPED | NOT_REQUESTED | UNKNOWN
    indexing_status   text NOT NULL DEFAULT 'INDEXED',
    embedding_status  text NOT NULL DEFAULT 'UNKNOWN',
    embedding_model   text,
    embedding_dim     integer,
    chunk_count       integer NOT NULL DEFAULT 0,

    embedding      vector(384),
    tsv            tsvector GENERATED ALWAYS AS (to_tsvector('english', title || ' ' || body)) STORED,
    created_at     timestamptz NOT NULL DEFAULT now(),
    UNIQUE (source_type, external_id)
);

CREATE INDEX IF NOT EXISTS idx_documents_tsv ON indexed_documents USING GIN (tsv);
CREATE INDEX IF NOT EXISTS idx_documents_title_trgm ON indexed_documents USING GIN (title gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_documents_source_type ON indexed_documents (source_type);
CREATE INDEX IF NOT EXISTS idx_documents_embedding_status ON indexed_documents (embedding_status);
CREATE INDEX IF NOT EXISTS idx_documents_source_modified ON indexed_documents (source_modified_at DESC);
-- Provenance / taxonomy indexes (migration 0005).
CREATE INDEX IF NOT EXISTS idx_documents_document_type  ON indexed_documents (document_type);
CREATE INDEX IF NOT EXISTS idx_documents_data_origin    ON indexed_documents (data_origin);
CREATE INDEX IF NOT EXISTS idx_documents_related_bug    ON indexed_documents (related_bug_id);
CREATE INDEX IF NOT EXISTS idx_documents_verification   ON indexed_documents (verification_status);
CREATE INDEX IF NOT EXISTS idx_documents_ingest_batch  ON indexed_documents (ingest_batch);
-- ivfflat needs rows to train; created here with a modest list count. Tune later.
CREATE INDEX IF NOT EXISTS idx_documents_embedding
    ON indexed_documents USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- ---------------------------------------------------------------------------
-- document_chunks (optional section-level retrieval)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS document_chunks (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id uuid NOT NULL REFERENCES indexed_documents (id) ON DELETE CASCADE,
    chunk_index integer NOT NULL CHECK (chunk_index >= 0),
    content     text NOT NULL,
    heading     text,
    embedding   vector(384),
    -- Same value set as indexed_documents.embedding_status.
    embedding_status text NOT NULL DEFAULT 'UNKNOWN',
    embedding_model  text,
    -- Parent identity + provenance (migration 0005): a chunk is only usable as
    -- evidence if you can still say which document it came from.
    content_hash       text,
    document_type      text,
    parent_external_id text,
    data_origin        text,
    created_at  timestamptz NOT NULL DEFAULT now(),
    UNIQUE (document_id, chunk_index)
);

CREATE INDEX IF NOT EXISTS idx_chunks_embedding
    ON document_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
CREATE INDEX IF NOT EXISTS idx_chunks_heading_trgm
    ON document_chunks USING gin (heading gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_chunks_content_hash  ON document_chunks (content_hash);
CREATE INDEX IF NOT EXISTS idx_chunks_document_type ON document_chunks (document_type);

-- ---------------------------------------------------------------------------
-- Canonical synthetic bundle tables (migration 0005)
--
-- These hold the STRUCTURE of the relational synthetic bundle (a bug and its
-- comments, logs, resolutions, investigations). They are not retrieval
-- documents: the searchable corpus is the denormalised set in
-- indexed_documents. Primary keys are the bundle's own stable ids, so
-- re-ingestion upserts and can never duplicate a record.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS synthetic_bugs (
    bug_id               text PRIMARY KEY,
    issue_key            text,
    project              text,
    issue_type           text,
    title                text NOT NULL,
    description          text NOT NULL DEFAULT '',
    priority             text,
    assignee             text,
    reporter             text,
    labels               text[] NOT NULL DEFAULT '{}',
    component            text,
    environment          text,
    error_message        text,
    stack_trace          text,
    status               text,
    category             text,
    source_uri           text,
    source_url           text,
    data_origin          text NOT NULL DEFAULT 'synthetic',
    synthetic            boolean NOT NULL DEFAULT true,
    created_at           timestamptz,
    updated_at           timestamptz,
    resolution_timestamp timestamptz,
    ingested_at          timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS synthetic_bug_comments (
    comment_id  text PRIMARY KEY,
    bug_id      text NOT NULL REFERENCES synthetic_bugs (bug_id) ON DELETE CASCADE,
    author      text,
    body        text NOT NULL DEFAULT '',
    created_at  timestamptz,
    source_uri  text,
    data_origin text NOT NULL DEFAULT 'synthetic',
    ingested_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS synthetic_bug_logs (
    log_id      text PRIMARY KEY,
    bug_id      text NOT NULL REFERENCES synthetic_bugs (bug_id) ON DELETE CASCADE,
    occurred_at timestamptz,
    severity    text,
    service     text,
    message     text NOT NULL DEFAULT '',
    stack_trace text,
    request_id  text,
    environment text,
    source_uri  text,
    data_origin text NOT NULL DEFAULT 'synthetic',
    ingested_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS synthetic_bug_resolutions (
    resolution_id         text PRIMARY KEY,
    bug_id                text NOT NULL REFERENCES synthetic_bugs (bug_id) ON DELETE CASCADE,
    root_cause            text,
    resolution_description text,
    affected_component    text,
    verification_tests    text,
    verification_result   text,
    developer_approved    boolean,
    resolution_status     text,
    created_at            timestamptz,
    source_uri            text,
    data_origin           text NOT NULL DEFAULT 'synthetic',
    ingested_at           timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS synthetic_bug_investigations (
    investigation_id      text PRIMARY KEY,
    bug_id                text NOT NULL REFERENCES synthetic_bugs (bug_id) ON DELETE CASCADE,
    summary               text,
    candidate_root_cause  text,
    proposed_fix          text,
    evidence_document_ids text[] NOT NULL DEFAULT '{}',
    status                text,
    created_at            timestamptz,
    source_uri            text,
    data_origin           text NOT NULL DEFAULT 'synthetic',
    ingested_at           timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_synthetic_bugs_component        ON synthetic_bugs (component);
CREATE INDEX IF NOT EXISTS idx_synthetic_bugs_category         ON synthetic_bugs (category);
CREATE INDEX IF NOT EXISTS idx_synthetic_bugs_status           ON synthetic_bugs (status);
CREATE INDEX IF NOT EXISTS idx_synthetic_comments_bug          ON synthetic_bug_comments (bug_id);
CREATE INDEX IF NOT EXISTS idx_synthetic_logs_bug              ON synthetic_bug_logs (bug_id);
CREATE INDEX IF NOT EXISTS idx_synthetic_resolutions_bug       ON synthetic_bug_resolutions (bug_id);
CREATE INDEX IF NOT EXISTS idx_synthetic_investigations_bug    ON synthetic_bug_investigations (bug_id);

-- ---------------------------------------------------------------------------
-- source_references (retrieved document -> investigation, with provenance)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS source_references (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    investigation_id uuid NOT NULL REFERENCES investigations (id) ON DELETE CASCADE,
    document_id      uuid REFERENCES indexed_documents (id) ON DELETE SET NULL,
    source_type      text NOT NULL
                     CHECK (source_type IN ('MANUAL','JIRA','GITHUB_ISSUE','GITHUB_PR','CONFLUENCE','RCA','SYNTHETIC','BUGZILLA')),
    external_id      text,
    source_url       text,
    snippet          text NOT NULL,
    score            double precision NOT NULL DEFAULT 0,
    created_at       timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_source_refs_investigation ON source_references (investigation_id);

-- ---------------------------------------------------------------------------
-- investigation_history_matches (retrieved evidence snapshot with full metadata)
-- ---------------------------------------------------------------------------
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

-- ---------------------------------------------------------------------------
-- Candidate artifacts must survive requests handled by different API workers.
-- ---------------------------------------------------------------------------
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

-- ---------------------------------------------------------------------------
-- code_evidence (candidate locations)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS code_evidence (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    investigation_id uuid NOT NULL REFERENCES investigations (id) ON DELETE CASCADE,
    file_path        text NOT NULL,
    symbol           text,
    start_line       integer CHECK (start_line IS NULL OR start_line >= 1),
    end_line         integer CHECK (end_line IS NULL OR end_line >= 1),
    reason           text NOT NULL DEFAULT '',
    commit_sha       text NOT NULL,
    created_at       timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_code_evidence_investigation ON code_evidence (investigation_id);

-- ---------------------------------------------------------------------------
-- investigation_hypotheses
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS investigation_hypotheses (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    investigation_id uuid NOT NULL REFERENCES investigations (id) ON DELETE CASCADE,
    statement        text NOT NULL,
    status           text NOT NULL DEFAULT 'PROPOSED'
                     CHECK (status IN ('PROPOSED','SUPPORTED','CONTRADICTED','UNKNOWN')),
    confidence       double precision CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1)),
    created_at       timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_hypotheses_investigation ON investigation_hypotheses (investigation_id);

-- ---------------------------------------------------------------------------
-- investigation_plans (facts / hypotheses / steps / unknowns snapshot)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS investigation_plans (
    investigation_id uuid PRIMARY KEY REFERENCES investigations (id) ON DELETE CASCADE,
    facts            jsonb NOT NULL DEFAULT '[]',
    hypotheses       jsonb NOT NULL DEFAULT '[]',
    steps            jsonb NOT NULL DEFAULT '[]',
    unknowns         jsonb NOT NULL DEFAULT '[]',
    source           text NOT NULL DEFAULT 'heuristic'
                     CHECK (source IN ('heuristic','llm','fallback')),
    llm_calls        jsonb NOT NULL DEFAULT '[]',
    retrieval        jsonb,
    created_at       timestamptz NOT NULL DEFAULT now(),
    updated_at       timestamptz NOT NULL DEFAULT now()
);

DROP TRIGGER IF EXISTS trg_investigation_plans_updated_at ON investigation_plans;
CREATE TRIGGER trg_investigation_plans_updated_at
    BEFORE UPDATE ON investigation_plans
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- test_runs
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS test_runs (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    investigation_id uuid NOT NULL REFERENCES investigations (id) ON DELETE CASCADE,
    command          text NOT NULL,
    commit_sha       text NOT NULL,
    outcome          text NOT NULL DEFAULT 'NOT_RUN'
                     CHECK (outcome IN ('PASSED','FAILED','NOT_RUN','INCONCLUSIVE')),
    exit_code        integer,
    passed           integer CHECK (passed IS NULL OR passed >= 0),
    failed           integer CHECK (failed IS NULL OR failed >= 0),
    skipped          integer CHECK (skipped IS NULL OR skipped >= 0),
    duration_ms      integer CHECK (duration_ms IS NULL OR duration_ms >= 0),
    stdout           text,
    stderr           text,
    error            text,
    started_at       timestamptz,
    finished_at      timestamptz
);

CREATE INDEX IF NOT EXISTS idx_test_runs_investigation ON test_runs (investigation_id);

-- ---------------------------------------------------------------------------
-- webhook_events (untrusted, deduped)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS webhook_events (
    id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    provider          text NOT NULL CHECK (provider IN ('JIRA','GITHUB')),
    external_event_id text NOT NULL,
    event_type        text,
    payload           jsonb NOT NULL,
    signature_valid   boolean NOT NULL DEFAULT false,
    processed         boolean NOT NULL DEFAULT false,
    received_at       timestamptz NOT NULL DEFAULT now(),
    UNIQUE (provider, external_event_id)
);

CREATE INDEX IF NOT EXISTS idx_webhook_processed ON webhook_events (processed);

-- ---------------------------------------------------------------------------
-- review_decisions (append-only human decisions)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS review_decisions (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    investigation_id uuid NOT NULL REFERENCES investigations (id) ON DELETE CASCADE,
    decision         text NOT NULL
                     CHECK (decision IN ('PENDING','APPROVED','REJECTED','CHANGES_REQUESTED')),
    reviewer         text NOT NULL,
    comment          text,
    created_at       timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_review_decisions_investigation
    ON review_decisions (investigation_id, created_at DESC);

-- ---------------------------------------------------------------------------
-- embedding_runs (one row per re-embedding / ingestion batch)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS embedding_runs (
    id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    model              text NOT NULL,
    dim                integer NOT NULL,
    status             text NOT NULL DEFAULT 'RUNNING'
                       CHECK (status IN ('RUNNING','COMPLETED','FAILED')),
    documents_seen     integer NOT NULL DEFAULT 0,
    documents_embedded integer NOT NULL DEFAULT 0,
    documents_failed   integer NOT NULL DEFAULT 0,
    error              text,
    started_at         timestamptz NOT NULL DEFAULT now(),
    finished_at        timestamptz
);

-- ---------------------------------------------------------------------------
-- Additive columns (migration 0003). CREATE TABLE IF NOT EXISTS above is a
-- no-op on databases created before these columns existed, so re-running this
-- file brings an existing schema up to date. Idempotent.
-- ---------------------------------------------------------------------------
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS source_system      text NOT NULL DEFAULT '';
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS space_key          text;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS project_key        text;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS component          text;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS metadata           jsonb NOT NULL DEFAULT '{}';
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS source_modified_at timestamptz;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS last_indexed_at    timestamptz NOT NULL DEFAULT now();
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS indexing_status    text NOT NULL DEFAULT 'INDEXED';
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS embedding_status   text NOT NULL DEFAULT 'UNKNOWN';
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS embedding_model    text;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS embedding_dim      integer;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS chunk_count        integer NOT NULL DEFAULT 0;

ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS heading          text;
ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS embedding_model  text;
ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS embedding_status text NOT NULL DEFAULT 'UNKNOWN';

-- ---------------------------------------------------------------------------
-- Additive columns (migration 0004). Retrieval diagnostics for the report.
-- ---------------------------------------------------------------------------
ALTER TABLE investigation_plans ADD COLUMN IF NOT EXISTS retrieval jsonb;

-- ---------------------------------------------------------------------------
-- Additive columns (migration 0005). Document taxonomy + provenance.
-- Mirrors database/migrations/0005_synthetic_provenance.sql so re-running
-- this file converges a pre-0005 database. Idempotent.
-- ---------------------------------------------------------------------------
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS document_type      text;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS data_origin        text;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS verification_status text;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS related_bug_id      text;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS source_uri          text;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS ingest_batch        text;

ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS content_hash       text;
ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS document_type      text;
ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS parent_external_id text;
ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS data_origin        text;

-- Backfill provenance from the only signal the old schema had. Guarded by
-- IS NULL so a re-run never overwrites a value corrected by
-- scripts/repair_provenance.py.
UPDATE indexed_documents
   SET data_origin = CASE WHEN synthetic THEN 'synthetic' ELSE 'real' END
 WHERE data_origin IS NULL;

UPDATE indexed_documents SET document_type = 'ISSUE'
 WHERE document_type IS NULL AND source_type IN ('JIRA','GITHUB_ISSUE','BUGZILLA');
UPDATE indexed_documents SET document_type = 'PR'
 WHERE document_type IS NULL AND source_type = 'GITHUB_PR';
UPDATE indexed_documents SET document_type = 'CONFLUENCE'
 WHERE document_type IS NULL AND source_type = 'CONFLUENCE';
UPDATE indexed_documents SET document_type = 'RCA'
 WHERE document_type IS NULL AND source_type = 'RCA';
UPDATE indexed_documents SET document_type = 'MANUAL'
 WHERE document_type IS NULL AND source_type = 'MANUAL';

ALTER TABLE indexed_documents ALTER COLUMN data_origin SET NOT NULL;
ALTER TABLE indexed_documents ALTER COLUMN data_origin SET DEFAULT 'real';

-- Widen the source_type CHECKs to include the new enum members.
ALTER TABLE indexed_documents DROP CONSTRAINT IF EXISTS indexed_documents_source_type_check;
ALTER TABLE indexed_documents ADD CONSTRAINT indexed_documents_source_type_check
    CHECK (source_type IN ('MANUAL','JIRA','GITHUB_ISSUE','GITHUB_PR','CONFLUENCE','RCA','SYNTHETIC','BUGZILLA'));

ALTER TABLE source_references DROP CONSTRAINT IF EXISTS source_references_source_type_check;
ALTER TABLE source_references ADD CONSTRAINT source_references_source_type_check
    CHECK (source_type IN ('MANUAL','JIRA','GITHUB_ISSUE','GITHUB_PR','CONFLUENCE','RCA','SYNTHETIC','BUGZILLA'));

ALTER TABLE bug_reports DROP CONSTRAINT IF EXISTS bug_reports_source_check;
ALTER TABLE bug_reports ADD CONSTRAINT bug_reports_source_check
    CHECK (source IN ('MANUAL','JIRA','GITHUB_ISSUE','GITHUB_PR','CONFLUENCE','RCA','SYNTHETIC','BUGZILLA'));

-- ============================================================================
-- End of schema
-- ============================================================================

-- ---------------------------------------------------------------------------
-- Additive migration 0008: authentication, projects, and project scoping.
-- Keep in sync with database/migrations/0008_auth_projects.sql.
-- ---------------------------------------------------------------------------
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

-- Additive migration 0009: persisted versioned investigation context packs.
ALTER TABLE investigations ADD COLUMN IF NOT EXISTS context_pack jsonb;

-- Additive migration 0012: Stage 1 platform tables and richer bug intake.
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
CREATE INDEX IF NOT EXISTS idx_repositories_project_created ON repositories(project_id, created_at DESC);
CREATE TABLE IF NOT EXISTS documentation_pages (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id       uuid NOT NULL DEFAULT '00000000-0000-0000-0000-000000000001'
                     REFERENCES projects(id) ON DELETE CASCADE,
    investigation_id uuid REFERENCES investigations(id) ON DELETE SET NULL,
    title            text NOT NULL,
    slug             text NOT NULL,
    body_markdown    text NOT NULL,
    status           text NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','PUBLISHED')),
    generated_from   jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at       timestamptz NOT NULL DEFAULT now(),
    updated_at       timestamptz NOT NULL DEFAULT now(),
    published_at     timestamptz,
    UNIQUE (project_id, slug)
);
CREATE INDEX IF NOT EXISTS idx_documentation_pages_project_created ON documentation_pages(project_id, created_at DESC);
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
CREATE INDEX IF NOT EXISTS idx_risk_analyses_project_created ON risk_analyses(project_id, created_at DESC);
