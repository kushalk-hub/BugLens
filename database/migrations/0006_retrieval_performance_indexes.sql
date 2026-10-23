-- ============================================================================
-- 0006_retrieval_performance_indexes.sql
--
-- Adds the indexes the hybrid search needs once the index holds more than a
-- few thousand documents.
--
-- Why:
--   * The fuzzy stage compares the query against `similarity(title, q)` and
--     `similarity(left(body, 2000), q)`. Written as one GREATEST(...) test the
--     predicate is not indexable, so PostgreSQL scored the trigrams of every
--     indexed document on every query. With 31k documents that was 3.7 s per
--     search, which dominated the latency of a hybrid query.
--   * `title` already had a trigram index; the body prefix did not. The fuzzy
--     stage reads the first 2,000 characters of the body, so the index has to
--     cover exactly that expression to be usable.
--
-- Note:
--   * The expression index is built on `left(body, 2000)` to match the query
--     verbatim. An index on the full body would not be used by that predicate.
--   * The fuzzy predicate itself is rewritten as
--     `similarity(title, q) >= floor OR similarity(left(body, 2000), q) >= floor`
--     (in retrieval/hybrid_search/fuzzy.py). GREATEST(a, b) >= floor is
--     equivalent but can never use an index, so the two forms score the same
--     rows while only the OR form can use a trigram index.
--   * Every statement is re-runnable: a partially applied run converges.
-- ============================================================================

-- ---------------------------------------------------------------------------
-- Trigram index over the body prefix used by the fuzzy stage.
-- ---------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_documents_body_prefix_trgm
    ON indexed_documents USING gin (left(body, 2000) gin_trgm_ops);

-- ---------------------------------------------------------------------------
-- The chunk table is searched by keyword and by heading, and the semantic
-- stage reads its vectors through the ivfflat index. A trigram index over the
-- chunk content keeps the chunk level fuzzy lookups off a sequential scan.
-- ---------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_chunks_content_trgm
    ON document_chunks USING gin (content gin_trgm_ops);
