# Retrieval Plane & Data/Corpus Layer — Read-Only Code Audit

**Repository:** `D:\BugLens` (branch head `69fcf66`)
**Scope:** `retrieval/**`, `scripts/**`, `database/**`, `data/**`, `buglens_bug_corpus/**`, `backend/app/core/**`, `backend/app/services/{evidence,search,webhook}_service.py`, compose files, ADRs, `docs/database/DATABASE_DESIGN.md`.
**Method:** static read + read-only shell commands. No file was modified except this report. No server started, no pytest run, no DB connection, no external API call.
**Method note on `UNVERIFIED`:** anything requiring a live database (e.g. "how many rows are actually embedded in the running Postgres") could not be checked and is marked `UNVERIFIED`.

---

## 1. RUNTIME DATABASE — what the code actually does

### 1.1 Backend-supported backends

| Layer | Backend(s) | Evidence |
|---|---|---|
| `retrieval/` | **PostgreSQL only.** No SQLite branch exists. | `retrieval/db.py:16-18` — `import psycopg`, `from pgvector.psycopg import register_vector`, `from psycopg.types.json import Jsonb` (module-level, hard dependency). `retrieval/db.py:53-74` `connect()` raises on any non-Postgres DSN. |
| `backend/app/core/` | **PostgreSQL only** for the connection helper. The *default DSN string* is a SQLite URL, which psycopg cannot open. | `backend/app/core/database.py:30` — `psycopg.connect(get_settings().sqlalchemy_dsn(), connect_timeout=timeout)`. `backend/app/core/config.py:27-29` — `database_url: str = "sqlite+aiosqlite:///./buglens_demo.db"`. |
| Any SQLite/FTS5 code path | **Does not exist.** | Repo-wide grep for `sqlite` in `*.py` returns exactly one hit: `backend/app/core/config.py:28`. No `sqlite3`, `FTS5`, `aiosqlite` import anywhere. `pyproject.toml:11-16` does not declare `aiosqlite`. |

**The one branch point that gates the whole retrieval plane** — `retrieval/db.py:63-71`:

```python
    dsn = get_dsn()
    if not (dsn.startswith("postgresql://") or dsn.startswith("postgres://")):
        raise BugLensError(
            ErrorCode.INTERNAL_ERROR,
            "Retrieval requires PostgreSQL; the configured DATABASE_URL is not a "
            "PostgreSQL DSN. Set DATABASE_URL to a postgresql+psycopg:// URL, or "
            "run without retrieval (history matches will be empty).",
        )
```

### 1.2 Defaults

| Setting | Default | File:line |
|---|---|---|
| `retrieval.config.RetrievalSettings.database_url` | `postgresql://buglens:buglens_dev_password@localhost:5432/buglens` | `retrieval/config.py:14`, `:32` |
| `backend.app.core.config.Settings.database_url` | `sqlite+aiosqlite:///./buglens_demo.db` | `backend/app/core/config.py:27-29` |
| `backend.app.core.config.Settings.investigation_repository` | `"memory"` | `backend/app/core/config.py:30` |
| `.env.example` `DATABASE_URL` | `postgresql+psycopg://buglens:...` | `.env.example:18` |
| `.env.example` `INVESTIGATION_REPOSITORY` | `postgres` | `.env.example:20` |
| `.env.example` legacy SQLite | present but **commented out**, "kept for reference only" | `.env.example:21-22` |

**Live `.env` on this machine (untracked) overrides the retrieval default to SQLite:**
`D:\BugLens\.env` → `DATABASE_URL=sqlite:///./buglens_demo.db` and `INVESTIGATION_REPOSITORY=memory`.

Verified by executing the settings loader read-only (no DB touched):

```
retrieval.database_url = sqlite:///./buglens_demo.db
```

→ **Consequence:** on this checkout, `retrieval.db.connect()` raises `BugLensError` and the entire retrieval plane returns zero matches. `retrieval/hybrid_search/search.py:319-326` catches that and degrades to an empty outcome with `sources_unavailable = {"retrieval": ...}`. The demo on the laptop therefore has **no historical-bug intelligence at all** unless `DATABASE_URL` is switched to the Postgres DSN.

### 1.3 Compose files

| File | DB | Evidence |
|---|---|---|
| `docker-compose.yml` | `pgvector/pgvector:pg16`, container `buglens-postgres`; `DATABASE_URL: postgresql+psycopg://...@postgres:5432/buglens`; `INSTALL_ML` build-arg controls whether sentence-transformers/torch are installed | `docker-compose.yml:20-38`, `:46`, `:56`, `:80-81` |
| `docker-compose.prod.yml` | Same Postgres; `DATABASE_URL: postgresql+psycopg://...@postgres:5432/buglens`; `INVESTIGATION_REPOSITORY: postgres` | `docker-compose.prod.yml:20-23` |

**Both compose files use PostgreSQL.** The production override explicitly overrides "any sqlite/demo values from .env" (`docker-compose.prod.yml:21`).

### 1.4 Are pgvector / tsvector / pg_trgm wired or dead?

**Fully wired, not dead code.**

| Feature | Schema | Query path |
|---|---|---|
| pgvector | `database/schema.sql:8` `CREATE EXTENSION IF NOT EXISTS vector;`; `:97` `embedding vector(384)`; `:109` ivfflat/hnsw index | `retrieval/hybrid_search/semantic.py:66-91` (`embedding <=> %s` cosine), `:110-139` chunk-level hits, `retrieval/db.py:73` `register_vector(conn)` |
| tsvector | `database/schema.sql:98` `tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', title || ' ' || body)) STORED`; `:103` GIN index | `retrieval/hybrid_search/keyword.py:27-37` (`tsv @@ plainto_tsquery('english', %s)`, `ts_rank`) |
| pg_trgm | `database/schema.sql:9` `CREATE EXTENSION IF NOT EXISTS pg_trgm;`; `:104` `GIN (title gin_trgm_ops)`; `:131-132` chunk heading trigram index | `retrieval/hybrid_search/fuzzy.py:30-47` (`similarity(title, %s)`, `similarity(left(body,2000), %s)`) |

### 1.5 ADR reality vs. the code

- **ADR-0006** (`docs/decisions/0006-demo-runtime.md:23-24`) specifies "SQLite 3 + FTS5" and "FTS5 full-text + TF-IDF scoring + RRF (no embeddings)" for the demo runtime. Its consequences section (`:36-38`) admits "pgvector/tsvector SQL cannot be executed as written".
- **ADR-0007** (`docs/decisions/0007-embeddings-pgvector.md:5`, `:22-33`) **supersedes ADR-0006 *for retrieval only*** and mandates PostgreSQL 16 + pgvector + tsvector + pg_trgm, local `all-MiniLM-L6-v2`, hybrid vector+keyword+fuzzy with RRF k=60, reranker off by default.
- **The code matches ADR-0007**, not ADR-0006. `docs/decisions/README.md:27-30` records the supersession correctly.

### 1.6 Documentation that contradicts the code

| Stale claim | File:line |
|---|---|
| "**Demo stack (ADR-0006):** SQLite + FTS5 + TF-IDF + RRF …" | `AGENTS.md:8` |
| "# Demo database: SQLite auto-created on first run (no Docker needed)" | `AGENTS.md:46` |
| "- **SQLite FTS5 + TF-IDF** replaces pgvector/tsvector — same tables/enums, different DDL" | `AGENTS.md:79` |
| `DATABASE_URL=sqlite:///./buglens.db  # auto-created` | `AGENTS.md:160` |
| "# Retrieval (demo uses SQLite FTS5 + TF-IDF)" | `AGENTS.md:169` |
| "Runtime (demo, ADR-0006): Python stdlib + `sqlite3` (FTS5) + TF-IDF scoring" / "Data (demo): SQLite + FTS5 mirroring the same tables/enums." | `retrieval/README.md:95-98` |

`README.md:214` is the one document that gets it right: *"The demo runtime may use SQLite/heuristic logic in some workflows, but the production-oriented configuration here uses PostgreSQL…"*.

**Verdict:** the runtime is PostgreSQL-only end to end (code, schema, both compose files, ADR-0007). SQLite is a **dead default string** in `backend/app/core/config.py:28` and a **stale claim** in `AGENTS.md` / `retrieval/README.md`. There is no SQLite/FTS5 adapter, contradicting `AGENTS.md:79` and ADR-0006's "migration" plan (`docs/decisions/0006-demo-runtime.md:39-40`).

---

## 2. HYBRID SEARCH — the actual algorithm

### 2.1 Channels

Three channels, all running against **PostgreSQL**, executed in `retrieval/hybrid_search/search.py:249-289`:

| Channel | `RetrievalMethod` | Implementation | SQL |
|---|---|---|---|
| Semantic | `VECTOR` (`search.py:47`) | `retrieval/hybrid_search/semantic.py:60-91` (document-level pgvector cosine) + `:94-139` (chunk-level, folded back to parent with the best section heading) | `1 - (embedding <=> %s)` |
| Keyword | `KEYWORD` (`search.py:48`) | `retrieval/hybrid_search/keyword.py:12-41` | `ts_rank(tsv, plainto_tsquery('english', %s))` |
| Fuzzy | `FUZZY` (`search.py:49`) | `retrieval/hybrid_search/fuzzy.py:19-48` | `GREATEST(similarity(title,%s), similarity(left(body,2000),%s)) >= 0.05` |

**A fourth, non-SQL TF-IDF path exists but only as a *fallback inside the semantic channel*** — `retrieval/hybrid_search/semantic.py:55-57`:

```python
    if embeddings_enabled() and sentence_transformers_available():
        return _semantic_vectors(conn, query, top_k, sources)
    return _semantic_tfidf(conn, query, top_k, sources), {}
```

`_semantic_tfidf` (`semantic.py:142-157`) selects **every** non-deleted document and builds an in-process TF-IDF index on each query (full table scan per query, no index reuse).

### 2.2 Combination — weighted RRF

Merge function — `retrieval/hybrid_search/rrf.py:16-37`:

```python
def rrf(
    rankings: list[list[str]],
    k: int = 60,
    weights: list[float] | None = None,
) -> dict[str, float]:
    """Fuse ranked id lists into ``{id: score}``.

    ``weights[i]`` scales ``rankings[i]``; defaults to 1.0 for every list.
    """

    if weights is None:
        weights = [1.0] * len(rankings)
    if len(weights) != len(rankings):  # pragma: no cover - programming error
        raise ValueError("weights must be the same length as rankings")

    scores: dict[str, float] = {}
    for ranking, weight in zip(rankings, weights, strict=False):
        if weight <= 0:
            continue
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + weight / (k + rank)
    return scores
```

Normalisation to `[0,1]` — `rrf.py:53-64` (`normalize_scores`) and `rrf.py:40-51` (`max_rrf_score`): ceiling = `sum(positive_weights) / (k + 1)`, i.e. the score of ranking first in *every* participating list.

Orchestration — `retrieval/hybrid_search/search.py:334-373`:

```python
        limit = settings.retrieval_candidate_limit or resolved_top_k
        rankings, stages, sections = _run_stages(active, query, limit, normalized_sources)
        ...
        weights = [
            settings.retrieval_weight_vector,
            settings.retrieval_weight_keyword,
            settings.retrieval_weight_fuzzy,
        ]
        participated = [
            weights[index]
            for index, ranking in enumerate(rankings)
            if ranking
        ]
        if not any(weight > 0 for weight in participated):
            return outcome

        fused = rrf(
            [ranking for ranking in rankings if ranking],
            k=settings.rrf_k,
            weights=participated,
        )
        outcome.fused_candidates = len(fused)
        scored = normalize_scores(
            fused, num_lists=len(participated), k=settings.rrf_k, weights=participated
        )
```

### 2.3 Tunable params and defaults

| Param | Env var | Default | File:line |
|---|---|---|---|
| `retrieval_top_k` | `RETRIEVAL_TOP_K` | `10` | `retrieval/config.py:46` |
| `rrf_k` | `RRF_K` | `60` | `retrieval/config.py:47` |
| `retrieval_min_score` | `RETRIEVAL_MIN_SCORE` | `0.01` | `retrieval/config.py:48` |
| `retrieval_candidate_limit` (per-retriever pre-fusion depth) | `RETRIEVAL_CANDIDATE_LIMIT` | `50` | `retrieval/config.py:50` |
| `retrieval_weight_vector` | `RETRIEVAL_WEIGHT_VECTOR` | `1.0` | `retrieval/config.py:52` |
| `retrieval_weight_keyword` | `RETRIEVAL_WEIGHT_KEYWORD` | `1.0` | `retrieval/config.py:53` |
| `retrieval_weight_fuzzy` | `RETRIEVAL_WEIGHT_FUZZY` | `1.0` | `retrieval/config.py:54` |
| `retrieval_chunk_size` | `RETRIEVAL_CHUNK_SIZE` | `800` | `retrieval/config.py:56` |
| `retrieval_store_chunks` | `RETRIEVAL_STORE_CHUNKS` | `True` | `retrieval/config.py:57` |

Verified at runtime (read-only):
```
retrieval_top_k = 10 rrf_k = 60
weights v/k/f = 1.0 1.0 1.0
candidate_limit = 50 min_score 0.01
```

### 2.4 Return type

- `search_history(query, top_k=None, conn=None, *, investigation_id=None, sources=None) -> list[HistoryMatch]` — `retrieval/hybrid_search/search.py:440-460`.
- `search_history_detailed(...) -> RetrievalOutcome` — `search.py:292-437`; `RetrievalOutcome` dataclass at `search.py:78-152` (fields: `matches`, `stages`, `reranker`, `reranker_error`, `embedding_backend`, `sources_requested`, `sources_searched`, `sources_unavailable`, `fused_candidates`, `top_k`, `min_score`).

### 2.5 Is this genuinely hybrid? Does one channel dominate?

**Yes it is genuinely hybrid** — three independent rankings, each computed by a different PostgreSQL mechanism, are fused by RRF. All three weights default to `1.0`, so no channel is structurally favoured; consensus (a document ranked by several channels) wins, which is the intended RRF property.

**However, one channel is structurally advantaged in practice:** the fuzzy channel matches on `similarity(left(body, 2000), %s)` (`fuzzy.py:35`) — a *trigram* comparison against the first 2 000 characters of the body. Because the evaluation queries are literally prefixes of the target document's body (§8.4), trigram similarity against that prefix is near 1.0 for the target and near 0 for everything else, which makes the fuzzy stage behave almost like an oracle on this benchmark.

### 2.6 BUG — RRF weights become misaligned when a stage fails

`_run_stages` (`search.py:249-289`) appends to `rankings` **only on success**; on exception it appends a `StageReport(status=FAILED)` but **no ranking**:

```python
    try:
        scored, section_map = search_semantic_with_sections(conn, query, limit, sources)
        sections = section_map
        _record(RetrievalMethod.VECTOR, scored)
    except Exception as exc:  # noqa: BLE001 - a broken embedder must not kill search
        logger.exception("semantic retrieval failed")
        stages.append(
            StageReport(method=RetrievalMethod.VECTOR, status=StageStatus.FAILED,
                        error=f"{type(exc).__name__}: {exc}")
        )
```
(`search.py:265-274`; the keyword/fuzzy loop at `:276-287` behaves the same way.)

But `search.py:341-352` pairs weights to rankings **by positional index** into the fixed list `[vector, keyword, fuzzy]`. Therefore, if the vector stage raises, `rankings == [keyword_list, fuzzy_list]` and:
- `weights[0]` (the **vector** weight) is applied to the **keyword** list,
- `weights[1]` (the **keyword** weight) is applied to the **fuzzy** list,
- the **fuzzy** weight is never used.

With the shipped defaults (all `1.0`) this is a no-op, but with any non-uniform `RETRIEVAL_WEIGHT_*` it silently mis-weights the fusion — exactly in the scenario where a stage has already failed. The failure is *reported* (`StageReport.status=FAILED`, `failures`), but the resulting ranking is computed from the wrong weights.

Additionally, `StageStatus.SKIPPED` (`search.py:55`) is **declared but never used anywhere** in the codebase (verified by grep) — dead enum member.

---

## 3. RERANKING — is a cross-encoder actually used?

**File:** `retrieval/reranking/cross_encoder.py` (141 lines).

### 3.1 What is loaded

`cross_encoder.py:43-50`:

```python
    def _load(self):  # type: ignore[no-untyped-def]
        if self._model is None:
            with self._lock:
                if self._model is None:
                    from sentence_transformers import CrossEncoder

                    self._model = CrossEncoder(self.model_name)
```

Model = `cross-encoder/ms-marco-MiniLM-L-6-v2` (`retrieval/config.py:61`). Scoring: `model.predict([(query, f"{title}\n{snippet}")])` (`cross_encoder.py:62-63`).

### 3.2 Enabled by default? **No.**

`retrieval/config.py:59-66`:

```python
    # Optional reranker (disabled by default).
    reranker_enabled: bool = False
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    # Never rerank more than this many fused candidates (cross-encoder is slow).
    reranker_max_candidates: int = 20
    # When the cross-encoder is unavailable, use a clearly-labelled lexical
    # fallback instead of silently skipping the rerank stage.
    reranker_fallback_enabled: bool = True
```

`.env.example:77-80` and `docker-compose.yml:85` both ship `RERANKER_ENABLED=false`.

### 3.3 Behaviour when the model is unavailable — **explicit, labelled fallback (not silent, not an error)**

`cross_encoder.py:103-135`:

```python
    settings = get_settings()
    if not settings.reranker_enabled:
        return matches, DISABLED, None
    if len(matches) < 2:
        return matches, NOT_APPLICABLE, None

    limited = matches if max_candidates is None else matches[:max_candidates]

    try:
        rescored = get_reranker().rerank(query, limited)
        tail = matches[len(limited) :]
        return rescored + tail, CROSS_ENCODER, None
    except Exception as exc:  # noqa: BLE001 - optional dependency/model missing
        reason = f"{type(exc).__name__}: {exc}"
        logger.info("Cross-encoder reranker unavailable (%s)", reason)

    if settings.reranker_fallback_enabled:
        return _lexical_rerank(query, limited), LEXICAL_FALLBACK, reason

    return matches, UNAVAILABLE, reason
```

Five mutually exclusive modes are returned: `disabled` / `cross_encoder` / `lexical_fallback` / `unavailable` / `not_applicable` (`cross_encoder.py:28-32`). The fallback is a TF-IDF cosine over `title\nsnippet` (`cross_encoder.py:80-100`) and is reported as `lexical_fallback`, never as `cross_encoder`.

The mode is propagated end-to-end: `retrieval/hybrid_search/search.py:408-412` → `RetrievalOutcome.reranker` → `shared/api_contracts/models.py:263` (`RetrievalDiagnostics.reranker`) and `:285` (`SearchResponse.reranker`) → the report limitation `"Ranking used a lexical fallback reranker, not a cross-encoder model."` (`backend/app/services/investigation_service.py:80-83`).

### 3.4 Test coverage

**No test exercises the cross-encoder.** There is no `retrieval/tests/test_reranking.py` or equivalent; the retrieval test files are `test_chunker.py`, `test_confluence.py`, `test_datasets.py`, `test_enrichment.py`, `test_rca.py`, `test_rrf.py`, `test_search.py`, `test_service.py`, `test_tfidf.py`, `test_webhooks.py`. `reranker_enabled` is `False` in every retrieval test because of the autouse fixture `retrieval/tests/conftest.py:15-24` (`RETRIEVAL_EMBEDDINGS_ENABLED=false`) and the shipped default.

**Practical effect:** the cross-encoder path is *implemented but never executed in CI*. The documented "rerank" stage of the MASTER.md pipeline (`docs/MASTER.md:249` "Cross-encoder rerank top 20–30 only") is off.

---

## 4. EMBEDDINGS

### 4.1 Model, dimension, download behaviour

| Item | Value | File:line |
|---|---|---|
| Model | `sentence-transformers/all-MiniLM-L6-v2` | `retrieval/config.py:35` |
| Dimension | `384` | `retrieval/config.py:36`; schema `vector(384)` at `database/schema.sql:97` |
| Loader | lazy, thread-safe, `lru_cache(maxsize=1)` | `retrieval/embeddings/model.py:39-46`, `:63-68` |
| Normalisation | `normalize_embeddings=True` | `retrieval/embeddings/model.py:52-56` |

**Yes — it is downloaded at runtime (network dependency on first use).** `retrieval/embeddings/model.py:45` calls `SentenceTransformer(self.model_name)`, which fetches from the HuggingFace Hub unless already cached. ADR-0007 acknowledges this: *"first run downloads the model (~90 MB) into the HuggingFace cache"* (`docs/decisions/0007-embeddings-pgvector.md:49-50`). `retrieval/HOW_TO_TEST.md:101` repeats it.

**Verified on this machine:** the HuggingFace cache (`~/.cache/huggingface`) contains `models--kalpeshk2011--dipper-paraphraser-xxl` and `models--t5-small` — **it does NOT contain `all-MiniLM-L6-v2`**. So the first embedding run on this host would download ~90 MB.

The `ml` extra is optional (`pyproject.toml:26-29`), and the Docker image ships without torch unless built with `INSTALL_ML=true` (`docker-compose.yml:44-46`, `.env.example:58-60`). In the default image `sentence_transformers_available()` returns `False` (`retrieval/embeddings/embed.py:22-25`) and the whole semantic channel degrades to TF-IDF.

### 4.2 Is there a TF-IDF path that avoids the model? **Yes.**

- Fallback trigger: `retrieval/hybrid_search/semantic.py:55-57` (see §2.1).
- Implementation: `retrieval/hybrid_search/semantic.py:142-157` `_semantic_tfidf` → `retrieval/indexing/tfidf.py:84-87` `build_tfidf_index` (pure Python, no deps; `tfidf.py:23-52` builds sublinear-ish TF-IDF vectors, `:54-74` scores, `:77-81` L2-normalises).
- Reported to the caller: `retrieval/hybrid_search/semantic.py:160-166` `embeddings_backend()` returns `"tfidf-fallback"` or `f"pgvector+{settings.embedding_model}"`.
- Ingestion-side equivalent: `retrieval/embeddings/pipeline.py:115-125` returns `EmbeddingStatus.SKIPPED` (embeddings disabled) or `EmbeddingStatus.FAILED` ("sentence-transformers is not installed; install the 'ml' extra"); `retrieval/embeddings/reindex.py:111-114` raises `EmbeddingUnavailableError` rather than degrading silently.

### 4.3 Dimension guard

`retrieval/embeddings/pipeline.py:208-232` `validate_vector_dimension` reads `pg_attribute.atttypmod` for `indexed_documents.embedding` and raises `ValueError` if `EMBEDDING_DIM` ≠ the schema's `vector(n)`. Called from `retrieval/embeddings/reindex.py:116` and `scripts/reindex_embeddings.py:94`.

---

## 5. HISTORICAL BUG INTELLIGENCE CAPABILITIES

MASTER.md §7.1 (`docs/MASTER.md:96-99`) lists the target set:
> "Duplicate detection · regression detection (fixed-then-reopened) · related-bug retrieval · historical-fix retrieval · release-risk scorecard with per-factor breakdown · log-signature-to-bug matching · triage suggestion with an abstain path · evidence-cited Q&A · component suggestion."

MASTER.md §8 (`docs/MASTER.md:117-135`) states the *current system status*: **Implemented = 0**, and lists *"Jira ingestion, retrieval, duplicates, regression, context pack, citations, review queue, logs, agent, evaluation"* as **Proposed**.

### 5.1 Verdict table

| Capability | Status | Implementing function (file:line) | Test |
|---|---|---|---|
| **Duplicate detection** | **Missing** (only *evaluation data* and *webhook dedup* exist) | No detector. `data/duplicate_pairs.yaml` is the label file; `scripts/import_external.py:164-182` generates it. `retrieval/indexing/loader.py:210` dedupes by `(source_type, external_id)` (idempotency, **not** duplicate detection). `retrieval/db.py:252-285` `mark_documents_deleted` marks upstream deletions. | `retrieval/tests/test_datasets.py:99-107` asserts the *label file* has 35 well-formed pairs — it does not test detection. |
| **Related-bug retrieval** | **Partial** — generic ranked retrieval exists; no "related-bug" concept, no issue-graph, no `duplicate_of`/`related_to` edge | `retrieval/hybrid_search/search.py:292-437` `search_history_detailed`; `retrieval/service.py:29-50` `match_new_bug`; `retrieval/hybrid_search/rca.py:51-98` `search_root_causes*` (source-restricted variant) | `retrieval/tests/test_search.py:41-53`; `retrieval/tests/test_rca.py:54-66`; `retrieval/tests/test_service.py:23-43` (all stubbed at the `search_history_detailed` seam except `test_search.py`, which needs a live DB) |
| **Regression detection (fixed-then-reopened)** | **Missing** | No implementation. Repo-wide grep for `regression` in `*.py` returns only: `buglens_bug_corpus/scripts/collect.py:92-93` (a *corpus-collection* text classifier, not product code) and `buglens_bug_corpus/scripts/validate.py:71`. No `reopen`/`status`/`resolution` field is read from any source; `retrieval/models.py` `RCA_METADATA_FIELDS` (`:15-27`) has no status/history field. No `reopens` edge table (`database/schema.sql` has none). | None |
| **Historical-fix retrieval from commit diffs** | **Partial at best** — fix *text* is retrievable; **diff content is not** | Fix text is folded into the body: `retrieval/indexing/enrichment.py:53-73` `enrich_body` adds a `"Previous fix: …"` section; `retrieval/models.py:56-62` `Document.resolution` reads `metadata["resolution"|"previous_fix"|"fix"]`. **No diff is ever fetched or parsed**: `retrieval/integrations/github/client.py:59-84` `fetch_commits` fetches commit *messages* only (`commit.commit.message`) and no diff; no git-diff parsing exists anywhere. | `retrieval/tests/test_enrichment.py:26`, `:42`, `:45` (pure text folding only) |
| **Log-signature matching** | **Missing** | No signature normaliser, no `error_signatures` / `log_events` table (`database/schema.sql` has neither). `data/sample_app.log` (1 000 synthetic lines) is **not loaded into any table** — stated explicitly at `data/README.md:81`: *"Logs (`sample_app.log`) are not yet loaded into any table — see the log-source-type decision."* Generated by `scripts/import_external.py:190-205`. | None |
| **Triage suggestion with an abstain path** | **Missing** (no triage module; no abstain path anywhere) | Repo-wide grep for `abstain`/`abstention` in `*.py` → **0 hits**. Grep for `triage` in `*.py` → **0 hits** (only frontend UI strings `frontend/src/components/Layout.tsx:31`, `:176`, `frontend/src/components/light/AppShell.tsx:117`). No `triage_suggestions` table. The *nearest* honest analogue is the retrieval abstain path (below). | None |
| **Release-risk scorecard with per-factor breakdown** | **Missing** | Grep for `release_risk` / `scorecard` in `*.py`/`*.ts`/`*.tsx` → **0 hits**. No table, no function. | None |
| **Citation verification** | **Missing** — provenance is *recorded*, never *verified* | Grep for `citation` in `*.py` → **0 hits**. Citation *rows* are persisted: `retrieval/db.py:417-446` `insert_source_reference`; `retrieval/hybrid_search/search.py:415-433` writes them for an investigation; schema `source_references` at `database/schema.sql:137`. Nothing re-reads the cited document to confirm the snippet still supports the claim. | `retrieval/tests/test_search.py:74-89` `test_persists_source_references_for_investigation` (counts rows only) |

### 5.2 The one genuine "abstain"-shaped behaviour that *does* exist

It is a **retrieval** abstain, not a triage abstain, and it is honest:

- `retrieval/hybrid_search/search.py:367-373` — if no fused candidate clears `retrieval_min_score`, the function returns an outcome with **zero** matches (no fabrication, no padding).
- `retrieval/tests/test_search.py:56-59` `test_no_match_returns_empty_list` — `search_history("zzzzzz qqqqqq xyzzy plugh")` → `[]`.
- `backend/app/services/investigation_service.py:86-95` — an empty result is reported to the reader as one of:
  - `"The search completed successfully and found no matching historical evidence."` (`:88-90`)
  - `"The search did not complete successfully; an empty history_matches list here is not evidence that no similar bug exists."` (`:92-95`)
- `backend/app/services/investigation_service.py:45-48` — the standing report limitations: `"Retrieval matches are historical text-similarity evidence, not proof of a shared root cause."` and `"No independent root-cause verification is performed."`

### 5.3 Related-bug retrieval: the *only* specialised retrieval mode that exists

`retrieval/hybrid_search/rca.py:28-32` — sources that normally hold post-mortem material:

```python
#: Sources that normally contain post-mortem material.
RCA_SOURCES: tuple[str, ...] = ("RCA", "CONFLUENCE")

#: How many extra candidates to ask for when filtering to structured RCA docs.
_STRUCTURAL_OVERFETCH = 3
```

with `has_structured_root_cause` (`:35-38`), `select_structured` (`:41-48`), `search_root_causes_detailed` (`:51-83`), `search_root_causes` (`:86-98`).

**But `rca.py` is not wired into any API route or backend service.** Repo-wide grep for `search_root_causes` shows only `retrieval/hybrid_search/rca.py` itself and `retrieval/tests/test_rca.py:13-14`. It is an unwired, test-only capability.

### 5.4 Component suggestion

`component` is carried as provenance on `Document` (`retrieval/models.py:47`), populated from Confluence space key (`retrieval/integrations/confluence/client.py:137`) and surfaced on `HistoryMatch.component` (`shared/api_contracts/models.py:164`). **There is no component *suggestion* function** — no code proposes a component for a new bug. `Implied` by MASTER.md §7.1 but **Missing** as an implementation.

---

## 6. CONTEXT PACK / EVIDENCE

### 6.1 Where the "context pack" is constructed

There is **no artefact named "context pack"** in the codebase — grep for `context_pack` / `context pack` in `*.py` → 0 hits. MASTER.md §9 (`docs/MASTER.md:153`) specifies *"Context Pack — cited, versioned"*.

The nearest real implementation is the **investigation evidence report**, assembled in `backend/app/services/investigation_service.py`:

| Stage | File:line |
|---|---|
| Build the query from the bug report | `backend/app/services/evidence_service.py:26-35` `build_query` (title + description + repro_steps + stack_trace) |
| Run retrieval + capture diagnostics | `backend/app/services/evidence_service.py:55-63` `search_evidence` → `retrieval.hybrid_search.search.search_history_detailed` |
| Graceful degradation | `backend/app/services/evidence_service.py:72-87` `retrieve_evidence` — catches everything and returns `([], RetrievalDiagnostics(ok=False, failures=["retrieval: the search index could not be reached"]))` |
| Persist the evidence | `backend/app/services/investigation_service.py:325-330` — `save_history_matches` + `save_retrieval_diagnostics` |
| Assemble the report | `backend/app/services/investigation_service.py:725-770` `_get_investigation_report_impl` |

### 6.2 Fields the pack carries

`shared/api_contracts/models.py:301-323` — `ReportResponse`:

```python
class ReportResponse(BaseModel):
    investigation_id: str
    bug: ReportBugSummary
    commit_sha: str | None = None
    test_outcome: TestOutcome = TestOutcome.NOT_RUN
    verification_status: VerificationStatus = VerificationStatus.NEEDS_REVIEW
    review_decision: ReviewDecision = ReviewDecision.PENDING
    facts: list[str] = Field(default_factory=list)
    hypotheses: list[Hypothesis] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    history_matches: list[HistoryMatch] = Field(default_factory=list)
    code_locations: list[CodeLocation] = Field(default_factory=list)
    test_runs: list[TestRun] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    retrieval: RetrievalDiagnostics | None = None
    policy_version: str = "v1"
    llm_calls: list[LLMCallTelemetry] = Field(default_factory=list)
    generated_at: datetime
```

`HistoryMatch` (`shared/api_contracts/models.py:143-169`) carries `record_id`, `title`, `source_url`, `source_type`, `score`, `snippet`, `synthetic`, `affected_files`, `external_id`, `space`, `component`, `section`, `root_cause`, `resolution`, `source_modified_at`, `rerank_score`.

`RetrievalDiagnostics` (`shared/api_contracts/models.py:255-271`) carries `retrieval_methods`, `reranker`, `embedding_backend`, `sources_requested`, `sources_searched`, `sources_unavailable`, `failures`, `fused_candidates`, `returned`, `ok`.

**"Versioned" is nominal only:** `policy_version` is a hard-coded literal `"v1"` in the contract default (`shared/api_contracts/models.py:321`); no versioned policy artefact exists in the repo.

### 6.3 How citations are validated

**They are not validated.** What exists:

- **Persistence** — `retrieval/db.py:417-446` `insert_source_reference` writes `(investigation_id, document_id, source_type, external_id, source_url, snippet, score)` into `source_references` (`database/schema.sql:137-151`).
- **Trigger** — `retrieval/hybrid_search/search.py:415-433`, only when `investigation_id` is supplied; persistence failure is swallowed with a logged exception (`":430-433"`) because *"provenance is optional, search is not"*.
- **Provenance of the snippet** — `retrieval/hybrid_search/search.py:155-174` `_snippet` extracts a query-focused excerpt from `document.body`; `retrieval/hybrid_search/search.py:402-403` populates `root_cause`/`resolution` from `Document.metadata` (`retrieval/models.py:51-62`).

There is **no** re-read of the cited document, no entailment check, no span check, no coverage metric, no "citation correctness" measurement — MASTER.md §21 requires *"Citation correctness **and** coverage"* (`docs/MASTER.md:967`) and neither is implemented.

### 6.4 Does an unmatched/empty retrieval produce an honest "no match" or a fabricated one?

**Honest — no fabrication path was found.** Evidence:

- `retrieval/hybrid_search/search.py:367-373` — below the `retrieval_min_score` threshold → `return outcome` with `matches == []`.
- `retrieval/hybrid_search/search.py:309-310` — empty/whitespace query → immediate empty outcome.
- `retrieval/hybrid_search/search.py:309` + `:331-332` — requested source with nothing indexed → early empty return, with the reason recorded in `sources_unavailable`.
- `retrieval/hybrid_search/search.py:338-339` — no stage produced a ranking → empty outcome.
- `retrieval/service.py:44-46` — empty query → `[]` without touching the DB.
- `backend/app/services/evidence_service.py:78-87` — retrieval failure → empty list + `ok=False` + a failure string.
- `backend/app/services/investigation_service.py:86-95` — the reader is told which of the two situations applies.
- `retrieval/tests/test_search.py:56-59` and `:62-64` assert the empty behaviour.
- `backend/tests/test_evidence_wiring.py:94-110` `test_report_says_when_a_clean_search_found_nothing` asserts the "found no matching historical evidence" limitation is present.

**One caveat:** `shared/api_contracts/models.py:180-184` `Hypothesis.status`/`confidence` are produced by the AI planner, and `backend/app/services/investigation_service.py:45-48` explicitly labels them as unverified. `code_intelligence` localisation produces `CodeLocation` entries whose `reason` is a hint, not proof. Neither is fabricated, but both are also not verified.

---

## 7. CORPUS INVENTORY

### 7.1 `buglens_bug_corpus/` — the Flask corpus

| File | Size (bytes) | Content |
|---|---|---|
| `buglens_bug_corpus/data/bugs.jsonl` | 947 036 | **72 JSON lines** (UTF-16LE encoded), 40+ fields each |
| `buglens_bug_corpus/data/bugs_clean.jsonl` | 473 517 | **72 JSON lines**, same content (cleaned) |
| `buglens_bug_corpus/data/bugs.csv` | 12 588 | flat CSV mirror |
| `buglens_bug_corpus/data/confirmed_relationships.jsonl` | 109 | 1 relationship group: `["FLASK-4935","FLASK-4560","FLASK-4230"]` |
| `buglens_bug_corpus/data/collection_checkpoint.json` | 4 964 | collection bookkeeping |
| `buglens_bug_corpus/data/raw/sample_source_url.txt` | 84 | one source URL |
| `buglens_bug_corpus/schema/bug_record.schema.json` | 19 300 | JSON Schema for a record |
| `buglens_bug_corpus/scripts/collect.py` | 32 216 | GitHub collector |
| `buglens_bug_corpus/scripts/{preprocess,validate,generate_summary}.py` | 1 710 / 13 434 / 4 296 | dedup / validation / summary |
| `buglens_bug_corpus/tests/{test_collect,test_preprocess,test_validate}.py` | 3 178 / 4 664 / 4 196 | corpus-side tests |
| `buglens_bug_corpus/reports/*.md` + `rejected_records.jsonl` | 229 – 9 708 | provenance & validation reports |
| `buglens_bug_corpus/{README.md,IMPL_LOG.md}` | 6 514 / 1 484 | docs |

**Exact counts (measured by parsing the files):**

- **Lines: 72.** **Distinct `record_id`s: 61** — 11 ids appear twice (`FLASK-4169`, `FLASK-4132`, `FLASK-4063`, `FLASK-4036`, `FLASK-3964`, `FLASK-3456`, `FLASK-3278`, `FLASK-3247`, `FLASK-3232`, `FLASK-3229`, `FLASK-3179`). The two copies differ **only** in the `changed_symbols` field.
- Source: `pallets/flask` — **72/72** records.
- `bug_category`: `incorrect_behavior` 31, `error_handling` 31, `configuration` 4, `regression` 3, `edge_case` 2, `parsing` 1.
- `deduplication_status`: `unique` for 72/72 — **but the file still contains 11 duplicated `record_id`s**, contradicting `buglens_bug_corpus/reports/validation_report.md:8` ("no duplicates in clean set") and `buglens_bug_corpus/reports/rejected_records.jsonl:1` ("72 unique records").
- `reproduction_status`: `patch_and_test_evidence_verified` for 72/72 (note: `validation_report.md:10` adds *"tests not executed during collection"*).
- `source_links_verified`: true for 72/72.

**Ground-truth fields present (this is the valuable part):**

| Field | Populated |
|---|---|
| `fix_commit_sha` | **71 / 72** |
| `buggy_commit_sha` | 72 / 72 |
| `introduced_commit_sha` | 0 / 72 |
| `regression_test_files` | 72 / 72 |
| `changed_files` / `changed_symbols` | 72 / 72 |
| `fix_summary` | 61 / 72 |
| `related_issue_ids` | **4 / 72** (`FLASK-3278`→3275, `FLASK-2362`→1433, `FLASK-2254`→1528, and `FLASK-3278`→3275 again) |
| `root_cause_summary` | 0 / 72 |
| `severity` | 0 / 72 |
| `expected_behavior` / `reproduction_steps` / `reported_environment` | mostly `null` |

**Crucially: this corpus is NOT loaded into the retrieval index.** There is no importer for it. `scripts/load_seeds.py` accepts only the `Document` CSV/JSON shape (`source_type,external_id,title,body,source_url,affected_files,synthetic`) — `retrieval/indexing/loader.py:408-444` / `:446-481`. The corpus's 40-field records cannot be ingested without a converter that does not exist. `rg "buglens_bug_corpus"` over `*.py` finds only `verify_state.py:4` and `sample_repo/DESIGN_PLAN.md:4`.

### 7.2 `data/`

| File | Size | Content |
|---|---|---|
| `data/duplicate_pairs.yaml` | 14 225 | **35 pairs**, each `{query, expected_external_id, label: "duplicate"}`; all `expected_external_id` are `MOZ-*` |
| `data/sample_app.log` | 95 362 | 1 000 synthetic log lines (`2026-10-13T..Z LEVEL [service] msg at file:line`) |
| `data/README.md` | 3 842 | provenance doc |
| `data/raw/` | — | **MISSING** (gitignored) |
| `data/processed/` | — | **MISSING** (gitignored) — `issues.csv` (32 749 rows) and `generated_bugs.csv` are not present |
| `archive (10)/` (repo root) | — | **MISSING** — the Mozilla/Netscape source `fix.csv` / `sev.csv` are not present |

### 7.3 `database/seeds/`

| File | Size | Rows | Provenance |
|---|---|---|---|
| `database/seeds/seed_documents.json` | 3 645 | **6** | hand-written synthetic (`synthetic: true`): RCA PAY-108, GH-221, CHECKOUT-57, INV-409, Confluence PRICING-RULES, PR-512 |
| `database/seeds/seed_documents_full.json` | 324 608 | **500** | generated by `scripts/generate_bugs.py`; source_type mix `GITHUB_PR` 115, `GITHUB_ISSUE` 108, `RCA` 95, `JIRA` 93, `CONFLUENCE` 89; **all `synthetic: true`** |
| `database/seeds/seed_minimal.csv` | 113 535 | **50** | **real** Mozilla/SWE-bench rows: `JIRA` 34 + `GITHUB_ISSUE` 16; **all `synthetic: false`** |
| `database/seeds/001_example_synthetic_rca.sql` | 1 190 | **1** | one illustrative RCA, `PAY-108` |

`scripts/generate_bugs.py` output is templated from 6 symptom / 6 root-cause / 6 resolution strings (`scripts/generate_bugs.py:39-80`) — i.e. the 500 "bugs" are 6 root causes × 8 components × 5 source types recombined. They are **not** distinct defects.

### 7.4 Seeded RCA records — exact count

- `database/seeds/seed_documents.json`: **2** RCA rows (`PAY-108`, `INV-409`) + 1 `CONFLUENCE` row + 1 `JIRA` + 1 `GITHUB_ISSUE` + 1 `GITHUB_PR` = 6 total.
- `database/seeds/seed_documents_full.json`: **95** RCA rows (of 500).
- `database/seeds/seed_minimal.csv`: **0** RCA rows.
- `database/seeds/001_example_synthetic_rca.sql`: **1** RCA row.
- **Total structured RCA records across all committed seed artefacts: 98** (97 distinct JSON/CSV rows + 1 SQL example, `PAY-108` appearing in both).

### 7.5 Number of issue embeddings

**UNVERIFIED** — the number of embedded rows in a live database could not be checked (no DB access permitted). What is verifiable:

- The schema stores vectors on `indexed_documents.embedding` and `document_chunks.embedding` (`database/schema.sql:97`, `:121`).
- Committed embedding artefacts on disk: **none**. There is no `.npy`, `.faiss`, or vector-dump file anywhere in the repo. Embeddings exist only inside Postgres.
- `retrieval/hybrid_search/semantic.py:73` requires `embedding IS NOT NULL`; documents without a vector are invisible to the vector channel.
- The commit-free corpus (`data/processed/issues.csv`) is explicitly loaded with `--no-embed` in the documented workflow (`data/README.md:55`, `retrieval/HOW_TO_TEST.md:152`) — "embeddings are slow on CPU".

### 7.6 Is there a LABELLED benchmark corpus? — **No.**

**There is no labelled duplicate-pair benchmark, and no fix-commit-link benchmark.**

The only label artefact is `data/duplicate_pairs.yaml` (35 pairs). It is **not** a duplicate-pair benchmark in the MASTER.md sense:

1. **The query is a literal prefix of the target document's own text.** `scripts/import_external.py:177`:
   ```python
           query = _clean(row["title"] + ". " + row["body"][:280])
   ```
   So `query == title + ". " + body[:280]` of the very document it is supposed to retrieve. Every pair is a **self-retrieval**, not a *duplicate-of-another-bug* pair. This is the same pathology MASTER.md §21 warns about (*"De-duplicate eval against train by text"*, `docs/MASTER.md:987-988`).
2. **All 35 labels are the same class** — `label: duplicate` for all 35 (`data/duplicate_pairs.yaml:7` etc.; asserted at `retrieval/tests/test_datasets.py:107`). There are **no negatives**, so no precision/false-positive measurement is possible.
3. **The targets are not in the repository.** Measured: **0 of the 35** `expected_external_id` values exist in `database/seeds/seed_minimal.csv` (the only committed real-provenance corpus). The 35 targets live only in `data/processed/issues.csv`, which is gitignored and **absent** from the working tree, as is `archive (10)/` and `data/raw/`.
4. **The Flask corpus has the labels you actually need** (`fix_commit_sha` 71/72, `changed_files` 72/72, `regression_test_files` 72/72, `related_issue_ids` 4/72) but is **not ingested** and has only **4** related-issue links — far too few for a duplicate benchmark.

**Conclusion for the evaluation question:** there is **no labelled duplicate benchmark and no fix-commit-link benchmark** usable today. The only ground truth that could be turned into one is `buglens_bug_corpus/` (61 distinct issues with real fix SHAs), which currently has no importer and no labels file.

---

## 8. EVALUATION HARNESS

### 8.1 The script

`scripts/evaluate_retrieval.py` (86 lines) — the only evaluation entry point in the repo. Usage string, `:8-11`:
```
    python scripts/evaluate_retrieval.py --k 10
```

### 8.2 What it measures

| Metric | Implementation | Line |
|---|---|---|
| `Recall@k` | `hits / evaluated` where a hit = expected id present in the top-k `record_id`s | `:65-67`, `:79` |
| `MRR` | `1.0 / (retrieved.index(expected_id) + 1)` summed and divided by `evaluated` | `:67`, `:80` |
| `mean Prec@k` | **`precision_sum += len(results) / args.k`** | `:68`, `:81` |

**`mean Prec@k` is not precision.** `len(results) / args.k` measures *how many results the pipeline chose to return*, not how many were correct. It is ≈ 1.0 whenever the search returns k rows, regardless of correctness. The reported value `mean Prec@10 : 1.000` is therefore vacuous.

### 8.3 Requirements

| Requirement | Answer | Evidence |
|---|---|---|
| Running DB? | **Yes — a live PostgreSQL with the corpus loaded.** `from retrieval.db import connect` (`:20`); `with connect() as conn:` (`:43`). There is no offline/dry-run mode and no fixture-based mode. | `:20`, `:43` |
| Running LLM? | **No.** The script imports only `yaml`, `retrieval.db.connect` and `retrieval.hybrid_search.search.search_history`. | `:18-21` |
| LLM / embeddings? | Indirectly — `search_history` will use pgvector if vectors exist, else the TF-IDF fallback (`retrieval/hybrid_search/semantic.py:55-57`). | — |
| Frozen corpus? | **No.** The corpus is whatever happens to be in `indexed_documents` at run time. The script reads `total_docs` and `embedded` counts for information (`:45-48`) but does not assert a corpus identity or checksum. | `:45-48` |
| Frozen policy snapshot? | **No.** There is no versioned policy file. The only "policy version" is the hard-coded literal `"v1"` on the contract (`shared/api_contracts/models.py:321`). The retrieval knobs are read from the live environment at run time (`retrieval/config.py:46-54`), so two runs of the same corpus can use different weights/limits. | `shared/api_contracts/models.py:321` |
| Label file | `data/duplicate_pairs.yaml` by default (`DEFAULT_PAIRS`, `:24`); overridable with `--pairs` (`:36`). | `:24`, `:36` |

### 8.4 Documented run command and output format

Command (`retrieval/HOW_TO_TEST.md:228-231`, `data/README.md:60-68`):
```powershell
.venv\Scripts\python.exe scripts/evaluate_retrieval.py --k 10
```

Output (`scripts/evaluate_retrieval.py:70-81`):
```
corpus            : {total_docs} documents ({embedded} embedded)
pairs total       : {len(pairs)}
pairs evaluated   : {evaluated}
pairs uncovered   : {len(skipped)}
  uncovered ids   : {preview} ...
Recall@{k}      : {hits/evaluated:.3f}  ({hits}/{evaluated})
MRR            : {reciprocal_rank/evaluated:.3f}
mean Prec@{k}  : {precision_sum/evaluated:.3f}
```

### 8.5 Is there a recorded prior result in the repo?

**Yes — in two Markdown files, nowhere else.**

`data/README.md:61-68`:
> "Latest run over the full Mozilla corpus (32,755 docs; keyword + fuzzy only, no embeddings):
> ```
> Recall@10      : 1.000  (35/35)
> MRR            : 0.957
> mean Prec@10   : 1.000
> ```"

`retrieval/HOW_TO_TEST.md:233-239` repeats the identical numbers, and `retrieval/HOW_TO_TEST.md:260` turns them into an acceptance gate:
> "| Retrieval quality | `evaluate_retrieval.py --k 10` → Recall@10 = 1.000, MRR ≥ 0.95 on the loaded corpus |"

**No machine-readable result artefact exists** (no `.json`, `.log`, `.csv` of a run; `artifacts/` contains no evaluation output — only `.buglens/graphify/` artefacts exist, which are code-graph renders, not retrieval results).

### 8.6 Critical assessment of that recorded result

1. **It is not reproducible from the repository as it stands.** The corpus it was measured on (`data/processed/issues.csv`, 32 749–32 755 rows) is gitignored and **absent**; `archive (10)/` and `data/raw/` are **absent**. Loading only the committed seeds gives **0 of 35** pairs covered → the harness would print `pairs evaluated: 0` and print no metrics at all (`:78`).
2. **The metric is near-tautological.** Because each query is a literal prefix of the target's own title+body (§7.6), the `tsvector` keyword channel alone ranks the target first. Recall@10 = 1.000 measures *"does PostgreSQL FTS find a document whose own text you pasted in"*, not duplicate detection.
3. **The run was explicitly without embeddings** (`data/README.md:62`, "keyword + fuzzy only, no embeddings"), so the headline number says nothing about the hybrid path or about pgvector.
4. **MASTER.md's required metrics are absent.** `docs/MASTER.md:964-969` requires Top-5 accuracy on labelled duplicate pairs, precision/recall/F1 for **vector-only vs hybrid vs hybrid+rerank**, false-positive rate on unrelated queries, and latency p50/p95. The harness computes **none** of: F1, a per-configuration comparison, a false-positive rate (no negatives exist), or latency. `scripts/evaluate_retrieval.py` has no `--mode`/`--channels`/`--rerank` flag and measures only the default fused pipeline.

---

## 9. INTEGRATIONS

### 9.1 Summary

| Integration | Client implemented | Real network calls | Credentials (env vars) | Wired into a runnable path? | Test coverage |
|---|---|---|---|---|---|
| **Jira** | Yes — `retrieval/integrations/jira/client.py` (74 lines) | **Yes** — `httpx.get(f"{base_url}/rest/api/3/search", ...)` at `:66-71` | `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN` (`retrieval/config.py:78-80`); secret `JIRA_WEBHOOK_SECRET` (`:81`) | **No** — `fetch_issues` is called by **nothing** in the repo | **None** — no `test_jira.py` |
| **GitHub** | Yes — `retrieval/integrations/github/client.py` (85 lines) | **Yes** — `httpx.get("https://api.github.com/repos/{repo}/issues")` at `:49-53`; `/commits` at `:62-68` | `GITHUB_TOKEN` (optional; `retrieval/config.py:87`), `GITHUB_DEFAULT_REPO` (`:89`); secret `GITHUB_WEBHOOK_SECRET` (`:88`) | **No** — `fetch_issues` / `fetch_commits` are called by **nothing** | **None** — no `test_github.py` |
| **Confluence** | Yes — `retrieval/integrations/confluence/{client,loader,sync}.py` (325 + 69 + 122 lines) | **Yes** — `httpx.Client(...).get(path, params=params)` at `client.py:210`, with retries/backoff (`:200-237`), `Retry-After` handling (`:239-247`), `_links.next` pagination (`:284-289`) | `CONFLUENCE_BASE_URL`, `CONFLUENCE_EMAIL`, `CONFLUENCE_API_TOKEN` (`retrieval/config.py:83-85`); plus `CONFLUENCE_SPACES` (`:69`), `CONFLUENCE_CQL` (`:75`), `CONFLUENCE_PAGE_LIMIT` (`:70`), `CONFLUENCE_REQUEST_TIMEOUT` (`:71`), `CONFLUENCE_MAX_RETRIES` (`:72`), `CONFLUENCE_VERIFY_SSL` (`:73`), `CONFLUENCE_SYNC_ENABLED` (`:74`) | **Yes** — `scripts/sync_confluence.py:91-103` → `sync_confluence` (`sync.py:40-122`) → `load_documents` (`loader.py:147-...`) | **Yes** — `retrieval/tests/test_confluence.py` (6 320 bytes) via `httpx.MockTransport` (`:41-49`). **No live-network test.** |
| **Webhooks** | Yes — `retrieval/webhooks/{verify,handler}.py` | N/A (inbound) | `JIRA_WEBHOOK_SECRET`, `GITHUB_WEBHOOK_SECRET` (`retrieval/config.py:81`, `:88`) | **Yes** — `backend/app/api/v1/webhooks.py:9-16` → `backend/app/services/webhook_service.py:36-61` → `retrieval/webhooks/handler.py:77-118` → `retrieval/db.py:449-483` | **Yes** — `retrieval/tests/test_webhooks.py` (HMAC, tamper, fail-closed, event-id) and `backend/tests/test_webhook_api.py` (monkeypatched handler) |

### 9.2 Jira — implemented but entirely unwired

`retrieval/integrations/jira/client.py:56-74`:
```python
def fetch_issues(jql: str, *, limit: int = 25) -> list[Document]:
    """Search Jira with ``jql`` and return normalised documents.

    Raises ``RuntimeError`` when Jira is not configured.
    """

    settings = get_settings()
    if not jira_configured():
        raise RuntimeError("Jira integration is not configured")
    url = f"{settings.jira_base_url.rstrip('/')}/rest/api/3/search"
    response = httpx.get(
        url,
        params={"jql": jql, "maxResults": limit, "fields": "summary,description"},
        auth=(settings.jira_email or "", settings.jira_api_token or ""),
        timeout=30.0,
    )
```

**Repo-wide grep for `fetch_issues` finds only the definition and its own internals.** The *only* consumer of the Jira module is `jira_configured()` — used solely to decide whether to report a source as "configured but empty" in `retrieval/hybrid_search/search.py:186-189`:

```python
    if source == "JIRA":
        from retrieval.integrations.jira.client import jira_configured

        return jira_configured()
```

There is **no Jira ingestion script**, no `scripts/sync_jira.py`, and no call from `load_seeds.py` / `sync_confluence.py`. The 34 `JIRA` rows in `seed_minimal.csv` came from the offline Mozilla CSV import (`scripts/import_external.py:74-109`), not from the Jira client.

### 9.3 GitHub — implemented but entirely unwired

`retrieval/integrations/github/client.py:59-84` `fetch_commits` fetches **commit messages only** (`commit.commit.message`, `:72`) — **no diff/patch is retrieved**, so "historical-fix retrieval from commit diffs" cannot be satisfied by this client.

**Repo-wide grep: `fetch_issues` / `fetch_commits` are called by nothing.** `github_default_repo` and `github_token` are read by `retrieval/config.py:87-89` and by `_headers()` (`client.py:20-25`), and `github_token` is used by `search.py:190-191` for source-availability reporting — but no ingestion path exists. The 16 `GITHUB_ISSUE` rows in `seed_minimal.csv` came from the offline SWE-bench parquet import (`scripts/import_external.py:112-152`).

### 9.4 Confluence — the only fully wired real integration

- Client: `retrieval/integrations/confluence/client.py` — real REST, CQL builder (`:49-76`), ADF/storage body extraction (`:79-90`), page → `Document` normalisation (`:108-145`), retry on 429/5xx with exponential backoff (`:200-237`), `Retry-After` (`:239-247`), `_links.next` pagination (`:284-289`).
- Loader: `retrieval/integrations/confluence/loader.py:42-48` `load_exported_pages` (offline JSON export) and `:51-69` `fetch_pages` (live). **`load_exported_pages` is called by nothing** — the "exported pages first" safety ordering described at `loader.py:1-10` is not implemented in any runnable path.
- Sync: `retrieval/integrations/confluence/sync.py:40-122` — fetch → `load_documents` → optional prune (`mark_documents_deleted`, `:109-119`); incremental sync never prunes (`:12`).
- CLI: `scripts/sync_confluence.py:82-109`.
- Not-configured behaviour is honest: `sync.py:77-84` returns `IngestStats` with an explicit error listing the three missing env vars, and the CLI exits non-zero (`scripts/sync_confluence.py:109`).

### 9.5 Webhooks — wired, but the events go nowhere

- Signature verification: `retrieval/webhooks/verify.py:19-37` — HMAC-SHA256; GitHub `sha256=<hex>`; Jira bare hex (with a `sha256=` prefix tolerated, `:35-36`); **fails closed** when secret or signature is missing (`:27-28`); uses `hmac.compare_digest` (`:33`, `:37`).
- Event normalisation: `retrieval/webhooks/handler.py:53-74` — GitHub uses `x-github-delivery`, Jira uses `x-atlassian-webhook-identifier`, falling back to `payload["id"]` then to a SHA-256 of the body (`:62`).
- Idempotency: `retrieval/db.py:464-483` `INSERT ... ON CONFLICT (provider, external_event_id) DO NOTHING`, returning `(accepted, duplicate)`.
- API: `backend/app/api/v1/webhooks.py:9-16` — `POST /api/v1/webhooks/{provider}` → 202.
- **Two gaps:**
  1. **Invalid-signature events are still persisted** (`handler.py:84-88`: *"Invalid signatures are still recorded (`signature_valid = false`) so they are auditable"*; insert at `:104-111`), and the API only then raises 401 (`backend/app/services/webhook_service.py:58-59`). Untrusted payload bytes are therefore stored in `webhook_events.payload` (`database/schema.sql:238`) even when the signature failed.
  2. **`webhook_events.processed` is never set to `true`.** The column exists (`database/schema.sql:240`, index at `:245`) but no code writes it — grep for `processed` in `*.py` finds only the schema and unrelated files. **There is no downstream processing of any webhook event**: no webhook payload is ever turned into an `indexed_documents` row. Jira/GitHub webhooks are stored and ignored.

---

## 10. KNOWN GAPS — every TODO / stub / mock / hardcoded value

### 10.1 `TODO` / `FIXME` / `XXX` / `HACK`

**None.** Repo-wide grep for `TODO|FIXME|XXX|HACK` in `*.py` returns **0 hits**. The gaps are therefore *implicit* (unwired code, absent features), not flagged.

### 10.2 `NotImplementedError` — abstract repository interface only

`backend/app/repositories/investigation_repository.py:60`, `:63`, `:66`, `:69`, `:72`, `:75`, `:78`, `:83`, `:86`, `:89`, `:92`, `:95`, `:98`, `:101`, `:104`, `:107` — the abstract base class. Not a gap per se, but it confirms the concrete repository is a *separate* class; see 10.6.

### 10.3 Dead code — implemented, never called (verified by repo-wide grep)

| Symbol | File:line | Note |
|---|---|---|
| `fetch_issues(jql, ...)` | `retrieval/integrations/jira/client.py:56` | **No Jira ingestion exists** |
| `fetch_issues(repo, ...)` | `retrieval/integrations/github/client.py:46` | **No GitHub issue ingestion exists** |
| `fetch_commits(repo, ...)` | `retrieval/integrations/github/client.py:59` | **No commit ingestion exists**; fetches messages only, no diffs |
| `load_exported_pages(path)` | `retrieval/integrations/confluence/loader.py:42` | the "offline export first" path is never used |
| `search_root_causes` / `search_root_causes_detailed` | `retrieval/hybrid_search/rca.py:51`, `:86` | **not exposed via any API route or backend service**; test-only |
| `match_new_bug` | `retrieval/service.py:29` | the module's advertised public entry point; test-only |
| `ensure_schema` | `retrieval/db.py:88` | schema is applied by compose init (`docker-compose.yml:33`) or `scripts/migrate.py` |
| `list_documents` | `retrieval/db.py:220` | never called |
| `vector_literal` | `retrieval/embeddings/store.py:11` | never called |
| `cosine_similarity` | `retrieval/embeddings/store.py:17` | never called |
| `store_chunks` | `retrieval/indexing/chunker.py:88` | superseded by `replace_chunks` (`chunker.py:54`) |
| `maybe_rerank` | `retrieval/reranking/cross_encoder.py:138` | never called; only `rerank_with_status` (`:103`) is used |
| `empty_stats` | `retrieval/ingest/stats.py:120` | never called |
| `StageStatus.SKIPPED` | `retrieval/hybrid_search/search.py:55` | declared, never assigned |
| `StageStatus` in general | `retrieval/hybrid_search/search.py:52-55` | only `OK` and `FAILED` are ever produced |
| `webhook_events.processed` | `database/schema.sql:240` | never written → no event processing |

### 10.4 Mocked / stubbed paths

| Item | File:line | Note |
|---|---|---|
| `httpx.MockTransport` in Confluence tests | `retrieval/tests/test_confluence.py:41-49` | the only integration test; no live-network test anywhere |
| `monkeypatch.setattr(STUB, fake)` | `retrieval/tests/test_rca.py:20`, `:62`, `:96`, `:112`, `:126` | the entire RCA test suite runs against a fake `search_history_detailed` |
| `monkeypatch.setattr(search_module, "search_history", ...)` | `retrieval/tests/test_service.py:17`, `:30` | `match_new_bug` never touches a DB in tests |
| `STUB = "backend.app.services.search_service.search_history_detailed"` | `backend/tests/test_search_api.py:20` | all search API tests are stubbed |
| `monkeypatch.setattr(SEARCH_EVIDENCE, fake)` | `backend/tests/test_evidence_wiring.py:23`, `:43`, `:53`, `:76`, `:101` | all report/evidence tests are stubbed |
| `monkeypatch.setattr("backend.app.services.webhook_service.handle_webhook", ...)` | `backend/tests/test_webhook_api.py:31` | webhook API tests never touch the DB |
| `planner_stub` | `backend/tests/test_investigations.py:207-210` | planner stubbed in API tests |
| `raise NotImplementedError` | `ai/llm/providers.py:77` | abstract provider base |
| `pass  # Actual caching test requires more framework; this is placeholder` | `sample_repo/tests/test_requests.py:11` | sample-repo placeholder test |
| `handle_webhook = None  # type: ignore[no-redef]` | `backend/app/services/webhook_service.py:21` | degraded import path when `psycopg` is absent |

### 10.5 Hardcoded / literal values

| Value | File:line | Note |
|---|---|---|
| `"v1"` (policy version) | `shared/api_contracts/models.py:321` | the only "versioned policy" reference; no policy artefact exists |
| `MIN_SIMILARITY = 0.05` (trigram floor) | `retrieval/hybrid_search/fuzzy.py:16` | not env-configurable |
| `_SNIPPET_CHARS = 240` | `retrieval/hybrid_search/search.py:42` | snippet width; not env-configurable |
| `_TOKEN_RE = re.compile(r"[a-z0-9]+")` | `retrieval/hybrid_search/search.py:43` | query tokenizer for snippet focus |
| `_STRUCTURAL_OVERFETCH = 3` | `retrieval/hybrid_search/rca.py:32` | over-fetch multiplier for structured RCA |
| `RCA_SOURCES = ("RCA", "CONFLUENCE")` | `retrieval/hybrid_search/rca.py:29` | hard-coded source default |
| `WORKFLOW_DEADLINE_SECONDS = 300` | `backend/app/services/investigation_service.py:59` | hard-coded workflow budget |
| `pytest tests/test_blueprints.py -q` | `backend/app/services/investigation_service.py:370` | the test command is hard-coded; not derived from the bug |
| `RETRY_STATUSES = {429,500,502,503,504}`, `MAX_BACKOFF_SECONDS = 30.0`, `PAGE_SIZE = 100` | `retrieval/integrations/confluence/client.py:35-37` | |
| `_API = "https://api.github.com"` | `retrieval/integrations/github/client.py:17` | |
| `SOURCE_SYSTEM = "confluence"` | `retrieval/integrations/confluence/sync.py:30` | |
| 6 symptom / 6 root-cause / 6 resolution strings | `scripts/generate_bugs.py:39-80` | the 500 "bugs" are recombinations of 6 root causes |
| `synthetic` default `True` | `retrieval/models.py:40`; `_as_bool` default `True` at `retrieval/indexing/loader.py:408` | a CSV row with a blank `synthetic` column is labelled synthetic |
| Hard-coded corpus counts in docs | `data/README.md:61-68`; `retrieval/HOW_TO_TEST.md:67`, `:233-239` | 32 749 / 32 755 / 35 — three different numbers for the same corpus across two files |
| `default=5` for `top_k` in `retrieval/service.py` docs vs `10` in config | `retrieval/HOW_TO_TEST.md:14` vs `retrieval/config.py:46` | docstring says `top_k: int = 5`, actual default is `10` |
| `retrieval_top_k` default `10` vs `SearchRequest.top_k` default `10` | `retrieval/config.py:46`; `shared/api_contracts/models.py:246` | consistent |
| `README.md:214` claim about SQLite | `README.md:214` | the only doc that hedges correctly |

### 10.6 Behavioural / correctness gaps found by reading

| # | Gap | Evidence |
|---|---|---|
| G1 | **RRF weights misalign when a stage fails** (vector weight applied to the keyword list; fuzzy weight unused). | `retrieval/hybrid_search/search.py:265-287` (no ranking appended on failure) vs `:341-352` (positional pairing) |
| G2 | **The live `.env` points retrieval at SQLite**, so `connect()` raises and retrieval returns zero matches on this checkout. | `.env` `DATABASE_URL=sqlite:///./buglens_demo.db`; `retrieval/config.py:24-29`; `retrieval/db.py:65-71` |
| G3 | **`mean Prec@k` in the evaluator is not precision.** | `scripts/evaluate_retrieval.py:68` |
| G4 | **The 35 evaluation pairs are self-retrievals** (query = target's own title+body prefix) and have **no negatives**. | `scripts/import_external.py:177`; `data/duplicate_pairs.yaml` (all `label: duplicate`) |
| G5 | **The evaluated corpus is not in the repository** (0/35 targets present in the committed seeds); the recorded Recall@10 = 1.000 is not reproducible. | `data/processed/`, `data/raw/`, `archive (10)/` all absent; measured 0/35 overlap with `database/seeds/seed_minimal.csv` |
| G6 | **The best ground-truth corpus is not ingested** — `buglens_bug_corpus/` (61 distinct issues, 71 fix SHAs) has no importer. | no loader accepts its 40-field shape (`retrieval/indexing/loader.py:408-481`); `rg buglens_bug_corpus` in `*.py` → only `verify_state.py:4` |
| G7 | **11 duplicate `record_id`s** in the "unique" Flask corpus. | measured: 72 lines / 61 distinct ids; contradicts `buglens_bug_corpus/reports/validation_report.md:8` and `reports/rejected_records.jsonl:1` |
| G8 | **`AGENTS.md` and `retrieval/README.md` still document a SQLite+FTS5 runtime that does not exist.** | `AGENTS.md:8`, `:46`, `:79`, `:160`, `:169`; `retrieval/README.md:95-98` |
| G9 | **`webhook_events.processed` is never set** → webhook ingestion is a dead end. | `database/schema.sql:240`; no writer |
| G10 | **Invalid-signature webhook payloads are still persisted.** | `retrieval/webhooks/handler.py:84-88`, `:104-111`; `backend/app/services/webhook_service.py:58-59` |
| G11 | **The cross-encoder reranker is never exercised by any test.** | no `test_*rerank*` file in `retrieval/tests/`; `RERANKER_ENABLED=false` in `retrieval/config.py:60` |
| G12 | **`retrieval/hybrid_search/rca.py` is not wired to any API route.** | grep: only `retrieval/hybrid_search/rca.py` + `retrieval/tests/test_rca.py` |
| G13 | **The frontend never calls `POST /api/v1/search`** — the search endpoint is API-only; the UI's "search" is client-side title filtering. | `frontend/src/pages/InvestigationsListPage.tsx:21`; grep for `/search` in `frontend/src` → only test labels |
| G14 | **The embedding model is not present in the local HF cache** → first run needs a ~90 MB download. | `~/.cache/huggingface/hub` contains only `models--kalpeshk2011--dipper-paraphraser-xxl` and `models--t5-small` |
| G15 | **Log-signature matching has no implementation and its data is not loaded.** | `data/README.md:81`; no `log_events` / `error_signatures` table in `database/schema.sql` |
| G16 | **`DATABASE_DESIGN.md` says "Ten tables"**; `database/schema.sql` actually creates **13** (`investigations`, `bug_reports`, `indexed_documents`, `document_chunks`, `source_references`, `code_evidence`, `investigation_hypotheses`, `investigation_plans`, `test_runs`, `webhook_events`, `review_decisions`, `embedding_runs`, + `schema_migrations` created by `scripts/migrate.py:33-39`). | `docs/database/DATABASE_DESIGN.md:24`; `database/schema.sql` CREATE TABLE lines 24, 48, 66, 115, 137, 155, 172, 187, 209, 233, 250, 266; `scripts/migrate.py:33-39` |
| G17 | **`policy_version` is a literal, not a versioned policy.** | `shared/api_contracts/models.py:321` |

---

## Appendix A — Files read (retrieval plane / data layer)

`retrieval/{__init__,config,db,models,service}.py`; `retrieval/embeddings/{__init__,embed,model,pipeline,reindex,store}.py`; `retrieval/hybrid_search/{__init__,filters,fuzzy,keyword,rca,rrf,search,semantic}.py`; `retrieval/indexing/{__init__,chunker,enrichment,loader,tfidf}.py`; `retrieval/ingest/{__init__,stats}.py`; `retrieval/integrations/**`; `retrieval/reranking/cross_encoder.py`; `retrieval/webhooks/{handler,verify}.py`; `retrieval/tests/*`; `retrieval/{README.md,HOW_TO_TEST.md}`;
`scripts/{evaluate_retrieval,generate_bugs,import_external,load_seeds,migrate,reindex_embeddings,sync_confluence}.py`, `scripts/README.md`;
`database/schema.sql`, `database/migrations/*`, `database/seeds/{001_example_synthetic_rca.sql,README.md,seed_documents.json,seed_documents_full.json,seed_minimal.csv}`, `database/tests/test_schema.py` (grep only);
`data/{README.md,duplicate_pairs.yaml}`, `buglens_bug_corpus/**`;
`backend/app/core/{config,database}.py`, `backend/app/main.py`, `backend/app/api/v1/{search,webhooks,health}.py`, `backend/app/services/{evidence,search,webhook,investigation}_service.py`, `backend/app/repositories/investigation_repository.py` (grep only), `backend/tests/{test_evidence_wiring,test_search_api,test_webhook_api}.py`;
`shared/api_contracts/models.py`, `shared/enums/status.py` (indirect);
`ai/{config.py,llm/providers.py}` (grep only);
`docs/{MASTER.md,TECHNICAL_ARCHITECTURE.md}`, `docs/database/DATABASE_DESIGN.md`, `docs/decisions/{0006-demo-runtime,0007-embeddings-pgvector,README}.md`, `docs/api/API_CONTRACTS.md`;
`.env`, `.env.example`, `docker-compose.yml`, `docker-compose.prod.yml`, `pyproject.toml`, `AGENTS.md`, `README.md`, `MEMBER4_DEV_LOG.md`, `sample_repo/DESIGN_PLAN.md`.

## Appendix B — Commands run (all read-only)

```
git log --oneline -20 ; git status --short
Get-ChildItem -Recurse (retrieval, scripts, database, data, buglens_bug_corpus, docs, oracle_reference, BUglense, artifacts, .buglens)
rg -n "duplicate|regression|citation|context_pack|abstain|triage|scorecard|release_risk|error_signatures" (py/ts/tsx/md)
rg -n "TODO|FIXME|XXX|HACK|NotImplemented|placeholder|stub" (py)
rg -n "sqlite|aiosqlite|FTS5" (py/toml)
rg -n "CREATE EXTENSION|vector\(|tsvector|pg_trgm|CREATE INDEX|CREATE TABLE" database/schema.sql
python -c "from retrieval.config import RetrievalSettings; print(...)"      # settings only, no DB
python -c "import importlib.util; print(find_spec(...))"                   # dependency presence only
python -c "import json,collections; ..."                                   # corpus counting only
```

**Not run (prohibited):** `pytest`, `psql`, `docker compose up`, any server start, any outbound HTTP.
