# Member 3 — Retrieval: what was built & how to test it

Covers **Workstream 2 (Data & Retrieval Setup)**: the PostgreSQL + pgvector data layer, local
sentence-transformers embeddings, document indexing, hybrid search (semantic + keyword + fuzzy with
RRF), webhooks, and optional Jira/Confluence/GitHub integrations.

Runtime decision: [ADR-0007](../docs/decisions/0007-embeddings-pgvector.md) (supersedes ADR-0006 for
retrieval only).

Public interface (unchanged, frozen):

```python
from retrieval.hybrid_search.search import search_history
search_history(query: str, top_k: int = 5) -> list[shared.api_contracts.models.HistoryMatch]
```

---

## 1. What was built

### Core data layer
| File | Purpose |
|---|---|
| `retrieval/config.py` | `RetrievalSettings` (env-driven), `get_settings()`; DB URL, model, top-k, RRF k, thresholds, integration secrets. |
| `retrieval/models.py` | Internal `Document` dataclass (never crosses a module boundary). |
| `retrieval/db.py` | psycopg + pgvector connection helpers; `ensure_schema`, `upsert_document`, `list_documents`, `fetch_documents_by_ids`, `insert_source_reference`, `insert_webhook_event`. |

### Embeddings
| File | Purpose |
|---|---|
| `retrieval/embeddings/model.py` | Lazy, thread-safe `SentenceTransformerEmbedder` around `all-MiniLM-L6-v2` (dim 384); cached via `get_embedder()`. |
| `retrieval/embeddings/embed.py` | `embed_texts`, `embed_query`, availability checks, TF-IDF fallback switch. |
| `retrieval/embeddings/store.py` | Vector literal helpers + cosine similarity (pure Python). |

### Indexing
| File | Purpose |
|---|---|
| `retrieval/indexing/loader.py` | Normalise docs, compute `content_hash`, upsert (idempotent), load JSON seeds, optional embedding. |
| `retrieval/indexing/chunker.py` | Section-level chunking (provenance-preserving), stored in `document_chunks`. |
| `retrieval/indexing/tfidf.py` | Deterministic TF-IDF scorer used as the offline semantic fallback. |

### Hybrid search
| File | Purpose |
|---|---|
| `retrieval/hybrid_search/semantic.py` | pgvector cosine (`<=>`) over embeddings; TF-IDF fallback when embeddings are off. |
| `retrieval/hybrid_search/keyword.py` | PostgreSQL full-text `ts_rank` / `tsvector`. |
| `retrieval/hybrid_search/fuzzy.py` | `pg_trgm` trigram similarity with an absolute floor. |
| `retrieval/hybrid_search/rrf.py` | Reciprocal Rank Fusion (`k=60`) + score normalisation. |
| `retrieval/hybrid_search/search.py` | Orchestrator: runs all three, fuses, thresholds, returns `HistoryMatch[]` with provenance; optionally persists `source_references`. |

### Webhooks, integrations, reranking
| File | Purpose |
|---|---|
| `retrieval/webhooks/verify.py` | HMAC-SHA256 verification (GitHub `sha256=...`, Jira bare hex). Fails closed. |
| `retrieval/webhooks/handler.py` | Normalise + idempotently store events in `webhook_events`. |
| `retrieval/integrations/jira/client.py` | Jira REST search → `Document` (optional; needs creds). |
| `retrieval/integrations/github/client.py` | GitHub issues/PRs/commits → `Document`. |
| `retrieval/integrations/confluence/loader.py` | Exported pages first, REST optional. |
| `retrieval/reranking/cross_encoder.py` | Optional cross-encoder reranker (off by default). |

### Data & scripts
| File | Purpose |
|---|---|
| `database/seeds/seed_documents.json` | 6 hand-written synthetic documents (RCA/Jira/Confluence/PR/commit), `synthetic = true`. |
| `database/seeds/seed_documents_full.json` | 500 generated synthetic documents (all `synthetic = true`). |
| `database/seeds/seed_minimal.csv` | 50-row curated subset (34 JIRA + 16 GitHub issues) from the real corpus. |
| `data/processed/issues.csv` | 32,749 imported real rows (Mozilla corpus + SWE-bench Lite). |
| `data/duplicate_pairs.yaml` | 35 labelled duplicate pairs for retrieval evaluation. |
| `data/sample_app.log` | 1,000 synthetic log lines for log-signature work. |
| `data/README.md` | Provenance, column shape, regeneration + load commands. |
| `scripts/import_external.py` | Builds `issues.csv`, `seed_minimal.csv`, `duplicate_pairs.yaml`, `sample_app.log` (deterministic, no DB). |
| `scripts/generate_bugs.py` | Generates the 500-row full synthetic set (JSON + CSV). |
| `scripts/load_seeds.py` | Loads a `.json` **or** `.csv` corpus into `indexed_documents` (`--no-embed`, `--limit N`). |
| `scripts/evaluate_retrieval.py` | Scores `search_history` against `duplicate_pairs.yaml` (Recall@k, MRR, Prec@k). |

### Docs
- `docs/decisions/0007-embeddings-pgvector.md` — the runtime decision.
- Updated: `retrieval/README.md`, `database/README.md`, `database/seeds/README.md`,
  `docs/decisions/README.md`, `.env.example`.

### Data flow

```
bug query
  ├─ semantic  : pgvector cosine over indexed_documents.embedding   (all-MiniLM-L6-v2)
  ├─ keyword   : tsvector @@ plainto_tsquery
  └─ fuzzy     : pg_trgm similarity
        └─ RRF fusion (k=60) → min-score threshold → top_k
              └─ list[HistoryMatch]  (record_id, title, source_url, source_type,
                                      score, snippet, synthetic, affected_files)
                    └─ optionally persisted to source_references
```

---

## 2. Prerequisites (already installed on this machine)

- Docker Desktop + WSL2 (container `buglens-postgres`, image `pgvector/pgvector:pg16`).
- Python 3.12 virtualenv at `.venv` with `pip install -e ".[db,ml,dev]"` (psycopg, pgvector,
  sentence-transformers, numpy, pytest, ruff).
- First embedding run downloads `all-MiniLM-L6-v2` (~90 MB) into the HuggingFace cache (once).

---

## 3. How to test

All commands are PowerShell, run from the repo root
(`C:\Users\kusha\OneDrive\Documents\BugLens`).

### Step 1 — Start the database

```powershell
$env:Path = "C:\Program Files\Docker\Docker\resources\bin;" + $env:Path
docker compose up -d postgres
docker ps --format "{{.Names}} {{.Status}}"      # expect: buglens-postgres ... (healthy)
```

The schema (`database/schema.sql`) is applied automatically on first start.

Sanity check (10 tables + extensions):

```powershell
docker exec -it buglens-postgres psql -U buglens -d buglens -c "\dt"
docker exec -it buglens-postgres psql -U buglens -d buglens -c "\dx"
```

### Step 2 — Load the seed corpus (with embeddings)

```powershell
.venv\Scripts\python.exe scripts/load_seeds.py
# skip embeddings (keyword + fuzzy still work):
# .venv\Scripts\python.exe scripts/load_seeds.py --no-embed
```

Expected: `loaded 6 documents from seed_documents.json (embed=True)`.

### Step 2b — Generate & load the datasets (optional, larger)

```powershell
# 1. build the processed corpus + seed_minimal.csv + duplicate_pairs.yaml + sample_app.log
.venv\Scripts\python.exe scripts/import_external.py
# 2. generate the 500-row synthetic set
.venv\Scripts\python.exe scripts/generate_bugs.py

# load curated real subset (50 rows, with embeddings)
.venv\Scripts\python.exe scripts/load_seeds.py --seed database/seeds/seed_minimal.csv

# full synthetic set (500 rows, with embeddings)
.venv\Scripts\python.exe scripts/load_seeds.py --seed database/seeds/seed_documents_full.json

# large real corpus (keyword/fuzzy first — embeddings are slow on CPU)
.venv\Scripts\python.exe scripts/load_seeds.py --seed data/processed/issues.csv --no-embed --limit 2000
```

See `data/README.md` for provenance and how `issues.csv` was produced.

Verify rows and embeddings:

```powershell
docker exec -it buglens-postgres psql -U buglens -d buglens `
  -c "SELECT source_type, external_id, (embedding IS NOT NULL) AS embedded FROM indexed_documents ORDER BY source_type;"
```

### Step 3 — Run the automated tests

```powershell
# Retrieval + database schema (incl. live-Postgres integration tests)
.venv\Scripts\python.exe -m pytest retrieval/tests database/tests -v

# Whole project suite (respects pyproject testpaths)
.venv\Scripts\python.exe -m pytest
```

Expected: all pass. `retrieval/tests` = 29 tests (RRF, TF-IDF, chunker, webhook HMAC, e2e search,
dataset pipeline); `database/tests` = 7 schema tests. DB tests **skip** (not fail) if Postgres is
down. Whole project suite = 35 tests.

Lint:

```powershell
.venv\Scripts\python.exe -m ruff check retrieval scripts
```

### Step 4 — Manual end-to-end search

```powershell
.venv\Scripts\python.exe -c "from retrieval.hybrid_search.search import search_history; [print(round(m.score,3), m.source_type, '|', m.title, '|', m.source_url) for m in search_history('order total too high when coupon and discount stack', top_k=5)]"
```

Expected (top result is the matching RCA):

```
1.0 RCA | PAY-108 coupon and discount ordering | confluence://RCA/PAY-108
...
```

Confirm the active backend:

```powershell
.venv\Scripts\python.exe -c "from retrieval.hybrid_search.semantic import embeddings_backend; print(embeddings_backend())"
# pgvector+sentence-transformers/all-MiniLM-L6-v2
```

### Step 5 — Test the offline fallback (no embeddings)

```powershell
$env:RETRIEVAL_EMBEDDINGS_ENABLED="false"
.venv\Scripts\python.exe -c "from retrieval.hybrid_search.search import search_history; print(len(search_history('coupon and discount ordering', top_k=5)))"
```

Returns ranked results via TF-IDF + keyword + fuzzy. Unrelated queries (e.g. `"zzzz qqqq xyzzy"`)
must return `[]` — an empty result is a valid, honest answer.

### Step 6 — Test webhook signature handling

```powershell
.venv\Scripts\python.exe -m pytest retrieval/tests/test_webhooks.py -v
```

Covers: valid GitHub/Jira HMAC accepted; wrong secret and tampered body rejected; missing
secret/signature fails closed.

### Step 6 — Evaluate retrieval quality (optional)

Loads `data/duplicate_pairs.yaml`, resolves each `expected_external_id` to a document id, and scores
`search_history`:

```powershell
# needs the corpus loaded (Step 2.5); pairs whose target isn't loaded are reported as uncovered
.venv\Scripts\python.exe scripts/evaluate_retrieval.py --k 10
```

Result on the full Mozilla corpus (32,755 docs, keyword + fuzzy only):

```
Recall@10      : 1.000  (35/35)
MRR            : 0.957
mean Prec@10   : 1.000
```

Run it in the background if you loaded the full 32k corpus — the `pg_trgm` fuzzy stage is O(n) per
query (~6 s) and semantic adds one query-embedding encode (~tens of ms once the model is warm).

---

## 4. Test matrix (what "done" means)

| Check | Command / expectation |
|---|---|
| Schema present | `\dt` shows 10 tables; `\dx` shows `vector`, `pg_trgm` |
| Seeds indexed | `indexed_documents` has 6 rows, all `embedding IS NOT NULL` |
| True match ranks first | Step 4 prints `PAY-108` at rank 1 |
| No-match returns empty | `search_history("zzzz qqqq")` → `[]` |
| Empty input safe | `search_history("")` → `[]` |
| Every result has provenance | each `HistoryMatch` has `source_url`, `score`, `synthetic`, `affected_files` |
| Offline fallback | Step 5 returns results with embeddings disabled |
| Webhooks | bad signature rejected; duplicate deduped (unique `(provider, event_id)`) |
| Dataset pipeline deterministic | `pytest retrieval/tests/test_datasets.py -v` passes |
| CSV corpus loads | `load_seeds.py --seed database/seeds/seed_minimal.csv` → `loaded 50 documents` |
| Retrieval quality | `evaluate_retrieval.py --k 10` → Recall@10 = 1.000, MRR ≥ 0.95 on the loaded corpus |
| Lint clean | `ruff check retrieval scripts` → "All checks passed!" |

---

## 5. Configuration

Set via environment or `.env` (see `.env.example`):

| Variable | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | postgres DSN | PostgreSQL 16 + pgvector connection |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | embedding model |
| `EMBEDDING_DIM` | `384` | must match `vector(384)` |
| `RETRIEVAL_EMBEDDINGS_ENABLED` | `true` | `false` forces TF-IDF fallback |
| `RETRIEVAL_TOP_K` | `10` | default result count |
| `RRF_K` | `60` | RRF constant |
| `RETRIEVAL_MIN_SCORE` | `0.01` | minimum fused score |
| `RERANKER_ENABLED` | `false` | optional cross-encoder |
| `JIRA_*`, `CONFLUENCE_*`, `GITHUB_*` | empty | integrations off unless set |

---

## 6. Troubleshooting

| Symptom | Fix |
|---|---|
| DB tests skip | Postgres not running → `docker compose up -d postgres` |
| `operator does not exist: vector <=> double precision[]` | query vector must be a `pgvector.Vector` (already handled in `semantic.py`) |
| First search slow | model downloading/loading (~90 MB, once per process) |
| HuggingFace symlink warning on Windows | harmless; set `HF_HUB_DISABLE_SYMLINKS_WARNING=1` |
| `docker` not found in a fresh shell | prepend `C:\Program Files\Docker\Docker\resources\bin` to `PATH` |
| Wrong Python interpreter | always use `.venv\Scripts\python.exe` (native 3.12), not the MSYS2 `python` on PATH |
| `_csv.Error: field larger than field limit` | raised limit to 16 MB in `loader.load_seed_documents_csv` (already handled) |
| Full-corpus search slow | `pg_trgm` fuzzy is O(n); use the small seed for the demo, or raise Postgres `work_mem`/add a body trigram index |
