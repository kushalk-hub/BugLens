-- ============================================================================
-- Migration 0006: Code graph tables for repository intelligence (Plane B)
-- Member 4 (Code Intelligence) proposes; M3 merges
-- ============================================================================

-- code_nodes: repository symbols (file, function, class, test, commit, pr, release)
-- UNIQUE (repo, kind, key) prevents duplicate nodes
CREATE TABLE IF NOT EXISTS code_nodes (
    id        bigserial PRIMARY KEY,
    repo      text NOT NULL,
    kind      text NOT NULL,   -- file|function|class|test|commit|pr|release
    key       text NOT NULL,
    loc       jsonb,           -- {start_byte,end_byte,start_line,end_line}
    UNIQUE (repo, kind, key)
);

-- Indexes for common lookups
CREATE INDEX IF NOT EXISTS idx_code_nodes_repo_kind ON code_nodes (repo, kind);
CREATE INDEX IF NOT EXISTS idx_code_nodes_key ON code_nodes (repo, key);

-- code_edges: provenance-carrying relationships between code nodes
-- PRIMARY KEY (src_id, edge_type, dst_id) prevents duplicate edges
-- graph_version = git SHA makes staleness detectable
-- source ∈ {observed_git, derived_ts, coverage_run, observed_graphify}
CREATE TABLE IF NOT EXISTS code_edges (
    src_id        bigint NOT NULL REFERENCES code_nodes (id) ON DELETE CASCADE,
    edge_type     text NOT NULL,    -- modifies|def_use|covers|fixed_by|in_release|authored
    dst_id        bigint NOT NULL REFERENCES code_nodes (id) ON DELETE CASCADE,
    source        text NOT NULL,    -- observed_git|derived_ts|coverage_run|observed_graphify
    graph_version text NOT NULL,    -- git SHA of the indexed tree
    observed_at   timestamptz NOT NULL DEFAULT now(),
    confidence    real,             -- 0.0-1.0, NULL = not assessed
    evidence_id   text,             -- reference to supporting evidence (e.g., diff hunk, coverage line)
    PRIMARY KEY (src_id, edge_type, dst_id)
);

-- Indexes for traversal queries (reverse and forward)
CREATE INDEX IF NOT EXISTS idx_code_edges_dst ON code_edges (dst_id, edge_type);
CREATE INDEX IF NOT EXISTS idx_code_edges_graph_version ON code_edges (graph_version);
CREATE INDEX IF NOT EXISTS idx_code_edges_source ON code_edges (source);

-- ============================================================================
-- Note: This migration is proposed by Member 4 (Code Intelligence).
-- M3 (Retrieval/Database) must review and merge. Run this migration
-- via the standard migration runner or `psql -f 0006_code_graph.sql`.
-- ============================================================================