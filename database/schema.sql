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
                        CHECK (verification_status IS NULL OR verification_status IN ('VERIFIED','NOT_VERIFIED','NEEDS_REVIEW','BLOCKED')),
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
                     CHECK (source IN ('MANUAL','JIRA','GITHUB_ISSUE','GITHUB_PR','CONFLUENCE','RCA')),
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
                   CHECK (source_type IN ('MANUAL','JIRA','GITHUB_ISSUE','GITHUB_PR','CONFLUENCE','RCA')),
    external_id    text NOT NULL,
    title          text NOT NULL,
    body           text NOT NULL,
    source_url     text,
    affected_files text[] NOT NULL DEFAULT '{}',
    synthetic      boolean NOT NULL DEFAULT true,
    content_hash   text NOT NULL,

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
    created_at  timestamptz NOT NULL DEFAULT now(),
    UNIQUE (document_id, chunk_index)
);

CREATE INDEX IF NOT EXISTS idx_chunks_embedding
    ON document_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
CREATE INDEX IF NOT EXISTS idx_chunks_heading_trgm
    ON document_chunks USING gin (heading gin_trgm_ops);

-- ---------------------------------------------------------------------------
-- source_references (retrieved document -> investigation, with provenance)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS source_references (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    investigation_id uuid NOT NULL REFERENCES investigations (id) ON DELETE CASCADE,
    document_id      uuid REFERENCES indexed_documents (id) ON DELETE SET NULL,
    source_type      text NOT NULL
                     CHECK (source_type IN ('MANUAL','JIRA','GITHUB_ISSUE','GITHUB_PR','CONFLUENCE','RCA')),
    external_id      text,
    source_url       text,
    snippet          text NOT NULL,
    score            double precision NOT NULL DEFAULT 0,
    created_at       timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_source_refs_investigation ON source_references (investigation_id);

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
    retrieval        jsonb,
    llm_calls        jsonb NOT NULL DEFAULT '[]',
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
-- Additive columns (migration 0005). LLM call provenance for the report, so a
-- hypothesis can be attributed to a real model invocation (or to the
-- deterministic fallback, carrying the reason it was used).
-- ---------------------------------------------------------------------------
ALTER TABLE investigation_plans ADD COLUMN IF NOT EXISTS llm_calls jsonb NOT NULL DEFAULT '[]';

-- ============================================================================
-- End of schema
-- ============================================================================
