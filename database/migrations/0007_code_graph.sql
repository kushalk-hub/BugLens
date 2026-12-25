-- ============================================================================
-- Migration 0007: persisted code graph (code_nodes, code_edges, coverage_map,
-- sandbox_runs) — closes defect D7 in docs/MASTER.md §8.2.
-- The code graph is two ordinary PostgreSQL tables with provenance columns.
-- No graph database, no separate store. Reruns are idempotent.
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ---------------------------------------------------------------------------
-- code_nodes — repository symbols (file|function|class|test|commit|pr|release)
-- UNIQUE(repo, kind, key) is the duplicate-node guard.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS code_nodes (
    id        bigserial PRIMARY KEY,
    repo      text NOT NULL,
    kind      text NOT NULL,   -- file|function|class|test|commit|pr|release
    key       text NOT NULL,
    loc       jsonb,           -- {start_byte,end_byte,start_line,end_line}
    UNIQUE (repo, kind, key)
);

CREATE INDEX IF NOT EXISTS idx_code_nodes_repo_kind ON code_nodes (repo, kind);
CREATE INDEX IF NOT EXISTS idx_code_nodes_repo ON code_nodes (repo);
CREATE INDEX IF NOT EXISTS idx_code_nodes_kind ON code_nodes (kind);

-- ---------------------------------------------------------------------------
-- code_edges — provenance-carrying relationships between code_nodes.
-- graph_version = git SHA makes staleness detectable rather than silent.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS code_edges (
    id            bigserial PRIMARY KEY,
    src_id        bigint REFERENCES code_nodes (id) ON DELETE CASCADE,
    edge_type     text NOT NULL,    -- modifies|def_use|covers|fixed_by|in_release|authored|imports|calls|defines
    dst_id        bigint REFERENCES code_nodes (id) ON DELETE CASCADE,
    source        text NOT NULL,    -- observed_git|derived_ts|coverage_run|observed_graphify
    graph_version text NOT NULL,    -- git SHA of the indexed tree
    confidence    real NOT NULL DEFAULT 1.0,
    evidence_id   text,
    UNIQUE (src_id, edge_type, dst_id, graph_version)
);

CREATE INDEX IF NOT EXISTS idx_code_edges_version ON code_edges (graph_version);
CREATE INDEX IF NOT EXISTS idx_code_edges_src ON code_edges (src_id);
CREATE INDEX IF NOT EXISTS idx_code_edges_dst ON code_edges (dst_id);
CREATE INDEX IF NOT EXISTS idx_code_edges_type ON code_edges (edge_type);

-- ---------------------------------------------------------------------------
-- coverage_map — test→line coverage edges, keyed by run_id so coverage
-- history accumulates rather than being overwritten.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS coverage_map (
    test_node_id bigint REFERENCES code_nodes (id) ON DELETE CASCADE,
    run_id       text NOT NULL,
    start_line   int NOT NULL,
    end_line     int NOT NULL,
    hits         int NOT NULL DEFAULT 0,
    PRIMARY KEY (test_node_id, run_id, start_line, end_line)
);

CREATE INDEX IF NOT EXISTS idx_coverage_map_run ON coverage_map (run_id);

-- ---------------------------------------------------------------------------
-- sandbox_runs — the audit trail proving what actually executed.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sandbox_runs (
    run_id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id        text NOT NULL,
    repo           text NOT NULL,
    repo_sha       text NOT NULL,
    image          text NOT NULL,
    cmd            text NOT NULL,
    exit_code      int,
    timed_out      bool NOT NULL DEFAULT false,
    stdout_tail    text,
    coverage_delta jsonb,
    started_at     timestamptz NOT NULL DEFAULT now(),
    finished_at    timestamptz
);

CREATE INDEX IF NOT EXISTS idx_sandbox_runs_repo_sha ON sandbox_runs (repo, repo_sha);
CREATE INDEX IF NOT EXISTS idx_sandbox_runs_started ON sandbox_runs (started_at DESC);