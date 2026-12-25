-- ============================================================================
-- 0005_synthetic_provenance.sql
--
-- Adds explicit provenance + document taxonomy to the retrieval index, and
-- canonical tables for the relational synthetic bundle.
--
-- Why:
--   * indexed_documents could not say what KIND of document a row was (bug,
--     comment, log, RCA, ...). Only source_type existed, which conflates
--     "where it came from" with "what it is".
--   * There was no way to distinguish "synthetic training data" from "real
--     history" beyond a single boolean, and no way to link a document back to
--     the bug it belongs to.
--   * The relational synthetic bundle (comments, logs, resolutions,
--     investigations) had nowhere to live: the loader requires title/body on a
--     single row, so all 3,778 child records were dropped.
--
-- Backfill note:
--   data_origin is backfilled from the existing `synthetic` flag, which is the
--   only provenance signal the schema had. Rows whose flag was wrong (empty
--   CSV cell -> defaulted to true) are corrected by
--   `scripts/repair_provenance.py`, which updates `synthetic` and `data_origin`
--   together. The backfill below is guarded by `data_origin IS NULL` so a
--   re-run never overwrites a repaired value.
--
-- Every statement is re-runnable: a partially applied run converges.
-- ============================================================================

-- ---------------------------------------------------------------------------
-- 1. Widen the source_type CHECK on every table that mirrors the enum.
--    The inline CHECKs are auto-named <table>_<column>_check.
-- ---------------------------------------------------------------------------
ALTER TABLE indexed_documents DROP CONSTRAINT IF EXISTS indexed_documents_source_type_check;
ALTER TABLE indexed_documents ADD CONSTRAINT indexed_documents_source_type_check
    CHECK (source_type IN ('MANUAL','JIRA','GITHUB_ISSUE','GITHUB_PR','CONFLUENCE','RCA','SYNTHETIC','BUGZILLA'));

ALTER TABLE source_references DROP CONSTRAINT IF EXISTS source_references_source_type_check;
ALTER TABLE source_references ADD CONSTRAINT source_references_source_type_check
    CHECK (source_type IN ('MANUAL','JIRA','GITHUB_ISSUE','GITHUB_PR','CONFLUENCE','RCA','SYNTHETIC','BUGZILLA'));

ALTER TABLE bug_reports DROP CONSTRAINT IF EXISTS bug_reports_source_check;
ALTER TABLE bug_reports ADD CONSTRAINT bug_reports_source_check
    CHECK (source IN ('MANUAL','JIRA','GITHUB_ISSUE','GITHUB_PR','CONFLUENCE','RCA','SYNTHETIC','BUGZILLA'));

-- ---------------------------------------------------------------------------
-- 2. indexed_documents: document taxonomy + provenance + links.
-- ---------------------------------------------------------------------------
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS document_type     text;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS data_origin       text;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS verification_status text;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS related_bug_id     text;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS source_uri         text;
ALTER TABLE indexed_documents ADD COLUMN IF NOT EXISTS ingest_batch       text;

-- Backfill: 'synthetic' <-> 'real'. Guarded so re-runs never overwrite.
UPDATE indexed_documents
   SET data_origin = CASE WHEN synthetic THEN 'synthetic' ELSE 'real' END
 WHERE data_origin IS NULL;

-- Pre-existing rows get a document type from their source type. New rows set
-- it explicitly at ingest time.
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

CREATE INDEX IF NOT EXISTS idx_documents_document_type ON indexed_documents (document_type);
CREATE INDEX IF NOT EXISTS idx_documents_data_origin   ON indexed_documents (data_origin);
CREATE INDEX IF NOT EXISTS idx_documents_related_bug   ON indexed_documents (related_bug_id);
CREATE INDEX IF NOT EXISTS idx_documents_verification   ON indexed_documents (verification_status);
CREATE INDEX IF NOT EXISTS idx_documents_ingest_batch  ON indexed_documents (ingest_batch);

-- ---------------------------------------------------------------------------
-- 3. document_chunks: keep the parent identity + provenance on the chunk.
--    A chunk is only useful as evidence if you can still say which document
--    (and which kind of document) it came from.
-- ---------------------------------------------------------------------------
ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS content_hash        text;
ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS document_type       text;
ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS parent_external_id  text;
ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS data_origin         text;

CREATE INDEX IF NOT EXISTS idx_chunks_content_hash ON document_chunks (content_hash);
CREATE INDEX IF NOT EXISTS idx_chunks_document_type ON document_chunks (document_type);

-- ---------------------------------------------------------------------------
-- 4. Canonical tables for the relational synthetic bundle.
--
--    These hold the STRUCTURE of the bundle (a bug and its comments, logs,
--    resolutions, investigations). They are not retrieval documents: the
--    searchable corpus is the denormalised set in indexed_documents.
--
--    Primary keys are the bundle's own stable ids, so re-ingestion is an
--    upsert and can never duplicate a record.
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
    resolution_id        text PRIMARY KEY,
    bug_id               text NOT NULL REFERENCES synthetic_bugs (bug_id) ON DELETE CASCADE,
    root_cause           text,
    resolution_description text,
    affected_component   text,
    verification_tests   text,
    verification_result  text,
    developer_approved   boolean,
    resolution_status    text,
    created_at           timestamptz,
    source_uri           text,
    data_origin          text NOT NULL DEFAULT 'synthetic',
    ingested_at          timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS synthetic_bug_investigations (
    investigation_id     text PRIMARY KEY,
    bug_id               text NOT NULL REFERENCES synthetic_bugs (bug_id) ON DELETE CASCADE,
    summary              text,
    candidate_root_cause text,
    proposed_fix         text,
    evidence_document_ids text[] NOT NULL DEFAULT '{}',
    status               text,
    created_at           timestamptz,
    source_uri           text,
    data_origin          text NOT NULL DEFAULT 'synthetic',
    ingested_at          timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_synthetic_bugs_component ON synthetic_bugs (component);
CREATE INDEX IF NOT EXISTS idx_synthetic_bugs_category  ON synthetic_bugs (category);
CREATE INDEX IF NOT EXISTS idx_synthetic_bugs_status    ON synthetic_bugs (status);
CREATE INDEX IF NOT EXISTS idx_synthetic_comments_bug    ON synthetic_bug_comments (bug_id);
CREATE INDEX IF NOT EXISTS idx_synthetic_logs_bug        ON synthetic_bug_logs (bug_id);
CREATE INDEX IF NOT EXISTS idx_synthetic_resolutions_bug ON synthetic_bug_resolutions (bug_id);
CREATE INDEX IF NOT EXISTS idx_synthetic_investigations_bug ON synthetic_bug_investigations (bug_id);
