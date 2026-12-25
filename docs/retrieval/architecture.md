# Retrieval architecture

BugLens retrieval answers "have we seen this before?" over three corpora:

| Corpus | `source_type` | `data_origin` | What it is |
| --- | --- | --- | --- |
| Synthetic bundle | `SYNTHETIC` | `synthetic` | Generated training history (bugs, comments, logs, resolutions, Confluence pages, RCAs) |
| Mozilla archive | `JIRA`, `GITHUB_ISSUE` | `real` | Recorded Mozilla bug history from `data/processed/issues_repaired.csv` |
| Bugzilla sample | `BUGZILLA` | `real` | Seeded sample of real Bugzilla bugs from `train.csv` |

All three live in one PostgreSQL table (`indexed_documents`) with one chunk table
(`document_chunks`), so a single query can mix them and every hit can say which
corpus it came from.

## Pipeline

```
query
  ├── semantic   pgvector cosine over document vectors + chunk vectors
  ├── keyword    PostgreSQL FTS (tsv @@ plainto_tsquery), ts_rank
  └── fuzzy      pg_trgm similarity over title and a 2,000-char body prefix
        │
        ├── per-stage failure isolation (one broken stage never sinks a search)
        ├── reciprocal rank fusion, weights resolved by method
        ├── min-score filter
        ├── evidence hydration (document + best chunk section)
        ├── explanation builder (deterministic, not generative)
        └── optional reranker (disabled by default)
```

### Stage contracts

* **Semantic** (`retrieval/hybrid_search/semantic.py`) — embeds the query with
  the same model used at index time (`all-MiniLM-L6-v2`, 384 dimensions,
  normalised), then reads the document vectors and the chunk vectors through
  the ivfflat indexes. Chunk hits are folded back to their parent document and
  the best matching chunk supplies the `section` heading/caption.
* **Keyword** (`retrieval/hybrid_search/keyword.py`) — `tsv @@
  plainto_tsquery('english', …)`, ranked by `ts_rank` and normalised so the top
  hit scores `1.0`.
* **Fuzzy** (`retrieval/hybrid_search/fuzzy.py`) — trigram similarity over the
  title and the first 2,000 characters of the body, gated by
  `RETRIEVAL_MIN_FUZZY_SIMILARITY` (default `0.28`). The gate is written as an
  OR of two indexable predicates so the trigram indexes answer it instead of a
  sequential scan. The threshold is a SQL literal because a bind parameter
  cannot be an index condition.

### Fusion

Reciprocal rank fusion (`retrieval/hybrid_search/rrf.py`) combines the stage
rankings. Weights are resolved **by method**, never by position, so a stage
that fails or returns nothing cannot shift its weight onto another stage's
list. `RETRIEVAL_WEIGHT_VECTOR`, `RETRIEVAL_WEIGHT_KEYWORD` and
`RETRIEVAL_WEIGHT_FUZZY` are all `1.0` by default; `RRF_K` controls the
smoothing constant.

The fused score is normalised into `[0, 1]` and filtered by
`RETRIEVAL_MIN_SCORE`. The raw cosine `similarity_score` is reported separately
and is never overwritten by the fused score or by the reranker.

### Filters

`retrieval/hybrid_search/filters.py` builds one SQL fragment per filter
dimension (`source_type`, `document_type`, `data_origin`,
`verification_status`, `related_bug_id`, `component`). The fragment is
parameterised and aliased (`d.` inside the chunk join) because
`document_type`/`data_origin` exist on both tables. Filtering happens in the
database so an empty result is meaningful rather than an artefact of
post-filtering.

### Evidence and explanations

`search_history_detailed` returns a `HistoryMatch` per hit containing the
document fields, the matching section, the retrieval methods that surfaced it,
the cosine similarity, and a deterministic explanation built from those facts
(`retrieval/explanations.py`). Explanations are template-based: retrieval never
invents a cause or a resolution.

## Failure isolation

Every stage reports a `StageReport` with `OK`/`FAILED` and an error string.
`RetrievalOutcome.failures` surfaces warnings (for example "embeddings enabled
but no stored vectors") without failing the request. A stage failure is visible
in the API response instead of being silently swallowed.

## Performance

Measured on the 31,278-document corpus (121,367 chunks):

| Operation | Cost |
| --- | --- |
| keyword (FTS) | ~10 ms |
| fuzzy (trigram, indexed) | ~3.8 s worst case on a long query; ~0.1 s when the title index is selective |
| semantic (documents + chunks) | ~0.1 s once the query is embedded |
| query embedding (warm) | ~15 ms |
| full hybrid search (warm) | ~4 s, dominated by the fuzzy stage |

Migration `0006_retrieval_performance_indexes.sql` adds the trigram index over
`left(body, 2000)` and a trigram index over chunk content. The chunk-level
semantic query takes its candidates from the ivfflat index first and groups
only those; grouping the whole chunk table cost ~16 s per query.

The fuzzy stage is intentionally O(corpus) for long queries: pg_trgm's index is
lossy, so a long query shares trigrams with most documents and the recheck is
proportional to the candidate count. It is the price of catching near-duplicate
bug text that neither FTS nor the document-level vector finds.

## Related documents

* [Ingestion and indexing](ingestion_and_indexing.md)
* [Evaluation](evaluation.md)
* [Embedding decision (ADR-0007)](../decisions/0007-embeddings-pgvector.md)
