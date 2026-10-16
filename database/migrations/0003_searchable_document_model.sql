-- 0003_searchable_document_model.sql
-- What: additive columns on indexed_documents / document_chunks so a search hit
--       can carry source identity, RCA/Confluence metadata and embedding status.
-- Why:  (a) retrieval must be source-aware (filter by CONFLUENCE / RCA / ...),
--       (b) embedding generation must be observable (never silently "indexed"
--           when the embedding actually failed or was never generated),
--       (c) re-embedding when the model changes needs to know which model and
--           dimension produced the stored vectors.
-- Backfill: new columns are defaulted/nullable, so existing rows stay valid.
--           Rows indexed before this migration report embedding_status
--           'UNKNOWN' until the next re-embedding run.
-- Fresh installs get these columns from database/schema.sql directly; this file
-- keeps existing databases in sync. Both are idempotent.

-- ---------------------------------------------------------------------------
-- indexed_documents: source identity + provenance
-- ---------------------------------------------------------------------------
ALTER TABLE indexed_documents
    ADD COLUMN IF NOT EXISTS source_system     text NOT NULL DEFAULT '';

ALTER TABLE indexed_documents
    ADD COLUMN IF NOT EXISTS space_key         text;

ALTER TABLE indexed_documents
    ADD COLUMN IF NOT EXISTS project_key       text;

ALTER TABLE indexed_documents
    ADD COLUMN IF NOT EXISTS component         text;

ALTER TABLE indexed_documents
    ADD COLUMN IF NOT EXISTS metadata          jsonb NOT NULL DEFAULT '{}';

ALTER TABLE indexed_documents
    ADD COLUMN IF NOT EXISTS source_modified_at timestamptz;

ALTER TABLE indexed_documents
    ADD COLUMN IF NOT EXISTS last_indexed_at   timestamptz NOT NULL DEFAULT now();

-- indexing_status: PENDING | INDEXED | FAILED | SKIPPED
ALTER TABLE indexed_documents
    ADD COLUMN IF NOT EXISTS indexing_status   text NOT NULL DEFAULT 'INDEXED';

-- embedding_status: EMBEDDED | FAILED | STALE | SKIPPED | NOT_REQUESTED | UNKNOWN
ALTER TABLE indexed_documents
    ADD COLUMN IF NOT EXISTS embedding_status  text NOT NULL DEFAULT 'UNKNOWN';

ALTER TABLE indexed_documents
    ADD COLUMN IF NOT EXISTS embedding_model   text;

ALTER TABLE indexed_documents
    ADD COLUMN IF NOT EXISTS embedding_dim     integer;

ALTER TABLE indexed_documents
    ADD COLUMN IF NOT EXISTS chunk_count       integer NOT NULL DEFAULT 0;

-- ---------------------------------------------------------------------------
-- document_chunks: section provenance + embedding status
-- ---------------------------------------------------------------------------
ALTER TABLE document_chunks
    ADD COLUMN IF NOT EXISTS heading           text;

ALTER TABLE document_chunks
    ADD COLUMN IF NOT EXISTS embedding_model   text;

-- Same value set as indexed_documents.embedding_status.
ALTER TABLE document_chunks
    ADD COLUMN IF NOT EXISTS embedding_status  text NOT NULL DEFAULT 'UNKNOWN';

-- ---------------------------------------------------------------------------
-- Indexes supporting source-aware retrieval
-- ---------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_documents_source_type
    ON indexed_documents (source_type);

CREATE INDEX IF NOT EXISTS idx_documents_embedding_status
    ON indexed_documents (embedding_status);

CREATE INDEX IF NOT EXISTS idx_documents_source_modified
    ON indexed_documents (source_modified_at DESC);

CREATE INDEX IF NOT EXISTS idx_chunks_heading_trgm
    ON document_chunks USING gin (heading gin_trgm_ops);

-- ---------------------------------------------------------------------------
-- Re-embedding ledger: which model each document was last embedded with.
-- (A document whose stored model != configured model is STALE and should be
--  re-embedded by the ingest/re-embed command.)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS embedding_runs (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    model            text NOT NULL,
    dim              integer NOT NULL,
    status           text NOT NULL DEFAULT 'RUNNING'
                     CHECK (status IN ('RUNNING','COMPLETED','FAILED')),
    documents_seen   integer NOT NULL DEFAULT 0,
    documents_embedded integer NOT NULL DEFAULT 0,
    documents_failed integer NOT NULL DEFAULT 0,
    error            text,
    started_at       timestamptz NOT NULL DEFAULT now(),
    finished_at      timestamptz
);
