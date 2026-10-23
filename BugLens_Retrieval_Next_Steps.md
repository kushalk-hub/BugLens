# BugLens Retrieval --- Next Steps After the Current Implementation

**Scope:** Retrieval and database only\
**Project:** BugLens\
**Purpose:** Continue from the existing implementation in `retrieval/`
and `database/`. Do not rebuild the retrieval system from scratch.

------------------------------------------------------------------------

## 1. Current implementation found in the project archive

The archive already contains the main retrieval components:

-   PostgreSQL + pgvector storage and database migrations.
-   Document normalization, content hashing, and upsert-based indexing.
-   Section-aware document chunking.
-   Local `all-MiniLM-L6-v2` embeddings (384 dimensions).
-   Semantic search, PostgreSQL full-text search, and `pg_trgm` fuzzy
    search.
-   Reciprocal Rank Fusion (RRF).
-   Optional cross-encoder reranking.
-   Retrieval result provenance and detailed retrieval diagnostics.
-   RCA-focused search and a Confluence export/REST integration path.
-   Retrieval tests and a documented manual testing workflow.
-   Synthetic RCA/Confluence seed data and a duplicate-pair evaluation
    file.

**Therefore, the next step is not to create another embedding pipeline
or another database schema.** The priority is to prove the existing path
works on the actual project, measure retrieval quality, and close the
gaps between the documented workflow and the files that are actually
available.

> This document is a plan based on inspecting `retival system.zip`. It
> does not claim that the commands or tests have been run successfully
> against your live database.

------------------------------------------------------------------------

## 2. Priority 0 --- Verify the real project and its runnable commands

### Why this comes first

`retrieval/HOW_TO_TEST.md` refers to scripts such as:

-   `scripts/load_seeds.py`
-   `scripts/import_external.py`
-   `scripts/generate_bugs.py`
-   `scripts/evaluate_retrieval.py`
-   `scripts/sync_confluence.py`

However, **the uploaded ZIP does not contain a `scripts/` directory**.
Check your actual Git repository before assuming those scripts are
missing: the archive might simply have omitted them. If they are absent
from the repository too, restore/create them or update the documentation
to match the commands that really exist.

### Tasks

1.  Open the actual repository root.
2.  Check that the documented scripts exist.
3.  Check `.env.example`, `pyproject.toml`, `docker-compose.yml`, and
    `database/schema.sql`.
4.  Start PostgreSQL and verify the schema and extensions.
5.  Load the small seed corpus using the real, available ingestion
    command.
6.  Run the retrieval and database tests.
7.  Perform one semantic/keyword/fuzzy search manually.

### Windows PowerShell verification

Run from the repository root:

``` powershell
Test-Path .\scripts\load_seeds.py
Test-Path .\scripts\evaluate_retrieval.py
Test-Path .\scripts\sync_confluence.py

docker compose up -d postgres
docker compose ps

.venv\Scripts\python.exe -m pytest retrieval/tests database/tests -v
.venv\Scripts\python.exe -m ruff check retrieval
```

If a script check returns `False`, do not continue using its command
until you find or restore the script. If Docker or the virtual
environment has a different setup in your repository, use that project's
actual configuration.

### Acceptance criteria

-   [ ] The database starts and is healthy.
-   [ ] The live database has the expected tables, `vector` extension,
    and `pg_trgm` extension.
-   [ ] The seed/indexing command actually inserts documents.
-   [ ] Embedding coverage is measurable; failures are visible.
-   [ ] Tests run and their pass/skip/fail counts are recorded.
-   [ ] A manual query returns ranked matches with source URLs.
-   [ ] An unrelated query does not return convincing-looking but
    irrelevant evidence.

Record the actual output in `retrieval/NEXT_STEP_RESULTS.md` or your
team issue tracker.

------------------------------------------------------------------------

## 3. Priority 1 --- Build a trustworthy retrieval evaluation set

**This is the main next engineering task.** A retrieval system can
return plausible results and still retrieve the wrong historical
incident. You need a labelled test set to measure whether the right
evidence appears near the top.

The repository documentation mentions `data/duplicate_pairs.yaml` with
35 labelled pairs. That is a useful starting point, but it is too small
to prove production-quality retrieval, and duplicate-pair matching alone
does not fully measure whether RCA/Confluence evidence is useful.

### Tasks

1.  Inspect the existing 35 pairs and confirm every expected target
    document is actually loaded.
2.  Add realistic bug queries that resemble what a developer would
    submit:
    -   short title only;
    -   detailed description;
    -   stack trace or exception name;
    -   component/service name;
    -   paraphrased description without exact keyword overlap;
    -   queries where the correct result is an RCA;
    -   queries where the correct result is a Confluence runbook;
    -   queries where no relevant document exists.
3.  For each query, label the relevant `external_id` values and, where
    possible, relevance grade:
    -   `3` = direct RCA / confirmed same root cause;
    -   `2` = directly useful troubleshooting or fix documentation;
    -   `1` = related background only;
    -   `0` = irrelevant.
4.  Split the labelled queries into a tuning set and a held-out test
    set. Do not tune thresholds against the held-out set.
5.  Make evaluation report missing/unloaded target IDs explicitly rather
    than silently counting them as failures or successes.

Start with **50--100 carefully labelled queries**. Increase toward 200+
as your corpus grows. Quality of labels matters more than the number
alone.

### Metrics to report

-   **Recall@5 and Recall@10:** whether relevant evidence appears in the
    first 5/10 results.
-   **MRR@10:** how early the first relevant result appears.
-   **nDCG@10:** whether the ranking puts highly relevant evidence above
    merely related documents.
-   **No-match false-positive rate:** how often irrelevant queries
    receive results above the chosen threshold.
-   **Source coverage:** whether queries that need RCA/Confluence
    evidence actually retrieve those source types.
-   **Latency:** median and p95 query time, including cold-start and
    warm-model behavior.
-   **Embedding coverage:** embedded, missing, stale, and failed
    document/chunk counts.

Report the metrics separately for: 1. semantic/vector search; 2. keyword
search; 3. fuzzy search; 4. hybrid RRF; 5. hybrid RRF plus reranking, if
enabled.

### Acceptance criteria

-   [ ] Every test query has a clear expected answer or is explicitly
    labelled no-match.
-   [ ] Missing target documents are reported.
-   [ ] Baseline metrics are saved before tuning.
-   [ ] A held-out set is kept out of tuning.
-   [ ] Results can be reproduced from a documented command.

If the documented `scripts/evaluate_retrieval.py` is not present in the
real repository, create or restore it. It should evaluate the existing
public retrieval interface rather than duplicate the search
implementation.

------------------------------------------------------------------------

## 4. Priority 2 --- Validate chunk-level retrieval and source provenance

The code already supports section-aware chunks and vector retrieval. Now
prove that the returned evidence is the *matching section*, not just a
vaguely related page.

### Test cases

For each case, store a known source document with at least two distinct
sections and then query for content found in only one section.

  ---------------------------------------------------------------------
  Case                               Expected behavior
  ---------------------------------- ----------------------------------
  Query matches a section named      Result points to that section and
  "Root cause"                       its parent RCA

  Query matches a runbook procedure  Result points to the relevant
                                     Confluence section

  Same document is found by vector   RRF returns one deduplicated
  and keyword search                 parent document

  Two pages have similar titles      The correct page is ranked using
                                     body/section evidence, not title
                                     alone

  Document is updated and re-indexed Existing document is updated, not
                                     duplicated

  Document is deleted upstream       It is marked deleted only when the
  during a full sync                 full-sync/prune rules permit it

  Source filter is `RCA`             Non-RCA results do not leak into
                                     the result set

  Query returns a result             It includes a valid source URL,
                                     source type, score, and
                                     synthetic/real provenance
  ---------------------------------------------------------------------

### Fix only demonstrated failures

-   Do not add a second chunk table if `document_chunks` already
    supports the requirement.
-   Do not change the embedding dimension without a planned migration
    and re-embedding strategy.
-   Do not overwrite the RRF score with a cross-encoder score; the two
    scores have different meanings.
-   Do not remove the source URL or synthetic-data marker from results.

### Acceptance criteria

-   [ ] Chunk-level matches preserve section headings.
-   [ ] Parent-document results are deduplicated.
-   [ ] Source filters are tested for each supported source type.
-   [ ] Every result has usable provenance.
-   [ ] Re-indexing the same document is idempotent.

------------------------------------------------------------------------

## 5. Priority 3 --- Make RCA retrieval useful, not merely similar

BugLens should distinguish an RCA that explains the root cause from a
page that only mentions the same error.

### Required RCA content

Use a consistent structure for each RCA document:

``` text
Title
Incident / bug ID
Service and component
Symptoms
Environment / version
Reproduction details
Root cause
Evidence supporting the root cause
Resolution / code change
Verification / regression test
Known limitations
Source URL
Synthetic or real-data marker
Last updated timestamp
```

Store structured fields in the existing metadata model or existing RCA
fields. Inspect `database/schema.sql` and `retrieval/models.py` first;
do not add duplicate columns just because this plan lists fields.

### Tasks

1.  Confirm that an RCA's `root_cause` and `resolution` survive
    ingestion and are returned to the caller.
2.  Test `search_root_causes()` against mixed RCA and Confluence data.
3.  Verify that `structured_only=True` excludes results without a
    structured root cause or resolution.
4.  Test that structured RCA results are not lost because of a too-small
    candidate pool.
5.  Make synthetic RCA results visibly labelled in any API/report that
    consumes them.
6.  Add a test where a general Confluence page shares keywords with an
    incident but a different RCA contains the actual explanation.

### Acceptance criteria

-   [ ] The correct RCA is in the top 5 for labelled RCA queries.
-   [ ] Root cause and resolution fields are preserved.
-   [ ] Related background pages do not outrank the actual RCA without a
    relevance reason.
-   [ ] Demo data is never presented as a verified real incident.

------------------------------------------------------------------------

## 6. Priority 4 --- Validate the Confluence ingestion path

The repository contains an offline Confluence export loader and a REST
client. Validate the offline path first, then connect a real Confluence
Cloud workspace only if you have authorized access.

### Stage A: Offline export

1.  Load `database/seeds/confluence_export_sample.json` using the
    existing Confluence sync/export function or its verified CLI.
2.  Confirm HTML is normalized into searchable text.
3.  Confirm page title, space key, source URL, modification metadata,
    labels, and section headings survive ingestion.
4.  Confirm exported sample pages are marked synthetic when appropriate.
5.  Re-run the same import and verify that it does not create
    duplicates.

### Stage B: Authorized live connection

1.  Use a dedicated least-privilege account/API token.
2.  Keep credentials in environment variables or a secret manager, never
    in source control.
3.  Start with a read-only, limited sync for one approved space.
4.  Verify that each page retains its canonical URL and real-data
    provenance.
5.  Test incremental sync after updating one page.
6.  Test full-sync pruning only in a safe test space. Never run prune
    against a partial/incomplete fetch.
7.  Respect Confluence permissions; do not expose content to BugLens
    users who could not access it in the source system.

### Acceptance criteria

-   [ ] The export path works without credentials.
-   [ ] Live sync fails clearly when credentials are missing or invalid.
-   [ ] Sync is idempotent.
-   [ ] Incremental sync updates changed pages.
-   [ ] A partial sync cannot mark unseen pages as deleted.
-   [ ] Source URL, modification time, space, labels, and provenance
    remain available.
-   [ ] Access-control behavior is documented and tested before real
    company data is indexed.

------------------------------------------------------------------------

## 7. Priority 5 --- Tune ranking only after you have baseline metrics

Do not start by changing `RRF_K`, `RETRIEVAL_MIN_SCORE`, or enabling a
large reranker blindly. First capture baseline metrics from Priority 1.

### Experiments

Run one change at a time and compare on the same held-out set:

1.  Current vector + keyword + fuzzy + RRF.
2.  Adjusted RRF weights or candidate counts, if the implementation
    supports them.
3.  Different minimum-score thresholds.
4.  Cross-encoder reranking enabled for a limited candidate pool.
5.  RCA-focused source filters for root-cause queries.
6.  Chunk-level vector retrieval versus document-level-only retrieval.

Track both retrieval quality and latency. A reranker is a win only if it
improves held-out ranking enough to justify its additional latency and
memory.

### Acceptance criteria

-   [ ] Each experiment has a recorded configuration and metric result.
-   [ ] Changes are evaluated on held-out queries.
-   [ ] No-match false positives do not increase unacceptably.
-   [ ] Cross-encoder availability/fallback is reported honestly.
-   [ ] The chosen configuration has a documented reason.

------------------------------------------------------------------------

## 8. Priority 6 --- Performance and operational hardening

Only after retrieval quality is measured:

-   Inspect query plans using `EXPLAIN (ANALYZE, BUFFERS)` on
    representative queries.
-   Check indexes for vector search, full-text search, trigram search,
    source filters, and active/deleted status.
-   Benchmark at 50, 500, 5,000, and larger document counts where
    practical.
-   Measure cold and warm embedding-model latency.
-   Batch embeddings during ingestion; do not download or reload the
    model per query.
-   Confirm failed embedding batches can be retried without corrupting
    existing vectors.
-   Track document and chunk embedding status, model name, and
    dimension.
-   Add explicit limits and timeouts to ingestion and search operations.
-   Ensure database failures return a clear error/diagnostic instead of
    silently claiming there were no matches.
-   Keep logs free of API tokens and sensitive source content.

**Important:** the current fuzzy-search path may become expensive on a
large corpus. Measure it before optimizing; if it is a bottleneck,
investigate the query plan and suitable trigram indexes rather than
replacing it without evidence.

### Operational dashboard candidates

Expose metrics that can be measured reliably:

-   search request count and error count;
-   search latency;
-   candidates returned by vector, keyword, and fuzzy stages;
-   embedding/index coverage;
-   ingestion success/failure counts;
-   Confluence sync duration and number of changed pages;
-   reranker mode and failures.

Prometheus/Grafana are optional monitoring additions, not prerequisites
for proving retrieval quality.

------------------------------------------------------------------------

## 9. Recommended order of work

Follow this sequence rather than working on every item in parallel:

1.  **Verify archive/repository completeness and run the existing
    system.**
2.  **Capture a reproducible baseline and test output.**
3.  **Build/expand the labelled retrieval evaluation set.**
4.  **Fix chunk, source-filter, provenance, and RCA ranking failures
    found by tests.**
5.  **Validate offline Confluence ingestion, then authorized live
    sync.**
6.  **Tune RRF, thresholds, and optional reranking against the held-out
    set.**
7.  **Benchmark and optimize database/search performance.**
8.  **Add operational monitoring and document the final configuration.**

------------------------------------------------------------------------

## 10. Definition of done for the next milestone

The next milestone is complete when:

-   [ ] The actual repository has reproducible setup and evaluation
    commands.
-   [ ] Database schema, migrations, and documented table counts agree.
-   [ ] Seed and Confluence ingestion are idempotent.
-   [ ] Semantic, keyword, fuzzy, and hybrid results are evaluated
    separately.
-   [ ] Recall@5/10, MRR@10, nDCG@10, no-match false-positive rate, and
    latency are recorded.
-   [ ] RCA queries retrieve structured root-cause evidence with source
    provenance.
-   [ ] Chunk-level results identify the correct section.
-   [ ] Real versus synthetic data is clearly distinguished.
-   [ ] Threshold/reranker choices are supported by evaluation results.
-   [ ] Tests and lint pass, with any skipped tests explained.
-   [ ] No duplicate database schema or parallel retrieval
    implementation was introduced.

## 11. Prompt for your coding agent

Use this prompt with your coding agent after opening the actual BugLens
repository:

> Work only on BugLens retrieval and database. Inspect the existing code
> before editing. Do not rebuild embeddings, hybrid search, chunking,
> schema, or Confluence integration if they already exist. First compare
> the repository files with `retrieval/HOW_TO_TEST.md`; identify missing
> or outdated commands, including the documented `scripts/` files. Run
> the available database, retrieval, and lint tests and report the exact
> results. Then implement the next milestone: a reproducible retrieval
> evaluation harness over labelled queries, with Recall@5/10, MRR@10,
> nDCG@10, no-match false-positive rate, source coverage, and latency.
> Reuse the existing `search_history` / detailed retrieval APIs and
> current schema. Ensure unloaded target IDs are reported explicitly.
> Add tests for section-level evidence, RCA-vs-background ranking,
> source filters, synthetic provenance, and idempotent re-indexing. Do
> not tune ranking thresholds on the held-out evaluation set. Do not add
> duplicate tables or columns. Finish with changed files, commands run,
> test results, baseline metrics, known limitations, and the exact next
> action.

------------------------------------------------------------------------

**My recommendation:** start with **Priority 0, then Priority 1**. The
most valuable next improvement is not another retrieval feature; it is a
reliable way to prove that BugLens retrieves the right RCA and
Confluence evidence for a new bug.

------------------------------------------------------------------------

# IMPORTANT UPDATE --- First Embed the Synthetic RCA and Confluence Data

## Your actual current status

You clarified that **you have not embedded the synthetic
bug/RCA/Confluence data yet**. Therefore, do not start with evaluation
tuning or performance optimization. First make sure the synthetic
documents are loaded into PostgreSQL and have real vectors stored in the
database.

The ZIP includes these data files:

  -------------------------------------------------------------------------------------
  File                                             What it provides   Recommended use
  ------------------------------------------------ ------------------ -----------------
  `database/seeds/seed_documents.json`             6 hand-written     First smoke test
                                                   synthetic          
                                                   documents,         
                                                   including RCA and  
                                                   other bug-context  
                                                   examples           

  `database/seeds/seed_documents_full.json`        500 generated      Main demo corpus
                                                   synthetic          
                                                   documents,         
                                                   including RCA and  
                                                   Confluence records 

  `database/seeds/confluence_export_sample.json`   Sample             Validate the
                                                   Confluence-style   Confluence export
                                                   pages with         ingestion path
                                                   headings,          
                                                   root-cause         
                                                   explanations, and  
                                                   resolutions        

  `database/seeds/001_example_synthetic_rca.sql`   One illustrative   Optional
                                                   synthetic RCA row  SQL-based example
  -------------------------------------------------------------------------------------

These files are **synthetic demo data**, not actual company incidents.
Keep their synthetic flag visible in retrieval results and demos.

## Step A --- Verify your working repository

The uploaded ZIP contains the data and retrieval modules, but it does
not contain the `scripts/` directory referenced by its README. Check
your actual repository before running commands.

From the BugLens repository root in Windows PowerShell:

``` powershell
Test-Path .\scripts\load_seeds.py
Test-Path .\scripts\sync_confluence.py
Test-Path .\scripts\generate_bugs.py
Test-Path .\retrieval\embeddings\reindex.py
```

If `scripts/load_seeds.py` exists, continue with Step B. If it does not
exist in your actual repository, **restore or implement the documented
CLI first** by reusing the existing ingestion/embedding functions. Do
not create a second independent indexing pipeline.

## Step B --- Start PostgreSQL and check configuration

``` powershell
docker compose up -d postgres
docker compose ps
```

Make sure `.env` or your environment has the correct database connection
settings and that the embedding settings are enabled. Check
`.env.example` and the existing configuration rather than inventing new
variable names.

The embedding model documented in this project is `all-MiniLM-L6-v2`
with **384 dimensions**. The database vector column and configured
`EMBEDDING_DIM` must agree. The first run may download the model, so
allow network access and enough disk space.

## Step C --- Load and embed the small synthetic seed first

If the documented loader exists, run:

``` powershell
.venv\Scripts\python.exe scripts/load_seeds.py --seed database/seeds/seed_documents.json
```

Do **not** add `--no-embed`: that option explicitly skips vector
generation.

The loader should perform both operations:

1.  Upsert the synthetic documents into the existing document index.
2.  Generate embeddings and persist vectors/model/status metadata.

Confirm from the command output that embedding was actually requested
and completed. A message saying only "loaded documents" is not
sufficient proof that vectors were stored.

## Step D --- Load and embed the larger synthetic corpus

After the small seed works, load the 500-document corpus:

``` powershell
.venv\Scripts\python.exe scripts/load_seeds.py --seed database/seeds/seed_documents_full.json
```

Check the loader's summary for: - documents discovered and
inserted/updated; - embeddings requested and generated; - embedding
failures; - model name and vector dimension; - chunk counts, if chunk
storage is enabled; - synthetic provenance.

The loader should be idempotent. Running it twice should update/reuse
the same source records rather than create duplicates.

**Avoid loading `seed_documents.json` and `seed_documents_full.json`
blindly if they reuse the same `(source_type, external_id)` values.**
Check their IDs and the loader's upsert key first. If there is an ID
collision, use a separate test database or make the loader's source IDs
unique in a deliberate, consistent way.

## Step E --- Ingest the Confluence export sample

The ZIP includes `database/seeds/confluence_export_sample.json`. It
contains Confluence-format pages that should be normalized into
searchable text, chunked by section, and indexed.

If the documented CLI exists:

``` powershell
.venv\Scripts\python.exe scripts/sync_confluence.py --exported database/seeds/confluence_export_sample.json --chunks
```

This path is intended for an offline sample and does not require real
Confluence credentials. Sample/export pages must be marked synthetic. If
`scripts/sync_confluence.py` is missing from the actual repository,
restore or implement it by reusing
`retrieval/integrations/confluence/loader.py`, `sync.py`, and the
existing document loader; do not write a second separate Confluence
ingestion system.

After ingestion, verify that: - page title and body text are stored; -
headings such as **Symptom**, **Root cause**, and **Resolution** are
searchable; - page URL/source reference is preserved; - source type and
synthetic marker are preserved; - chunk vectors are saved if chunk
storage is enabled; - re-running the import does not create duplicate
pages.

## Step F --- Verify embeddings in the database

Do not guess table or column names. Inspect `database/schema.sql` and
use the actual names in the current schema. The project documents
`indexed_documents` and an `embedding_status` field; if these still
match the schema, run a check like:

``` sql
SELECT
    source_type,
    synthetic,
    embedding_status,
    embedding_model,
    COUNT(*) AS document_count,
    COUNT(embedding) AS documents_with_vectors
FROM indexed_documents
GROUP BY source_type, synthetic, embedding_status, embedding_model
ORDER BY source_type, synthetic, embedding_status;
```

If the schema uses different column names, adapt the query to the real
schema rather than adding duplicate columns.

The result should let you distinguish: - synthetic RCA documents with
vectors; - synthetic Confluence documents with vectors; - documents that
have no vector; - failed or stale embedding records.

If `embedding` is a vector column, `COUNT(embedding)` counts rows with a
non-NULL vector; it does not prove that the vector has the expected
dimension. Check the schema/configured dimension and the embedding run
output as well.

## Step G --- Run an end-to-end retrieval smoke test

Use bug queries whose expected synthetic evidence is known. Examples
based on the supplied sample data:

1.  **Pricing:** "The final order total is too high when a percentage
    coupon and percentage discount are used together."
    -   Expected evidence: the pricing RCA/runbook describing coupon
        calculation against the original subtotal.
2.  **Inventory:** "Inventory requests intermittently return 504
    timeouts when traffic increases."
    -   Expected evidence: the inventory timeout RCA/postmortem
        describing a synchronous network call without a timeout.
3.  **Checkout:** "Checkout throws a TypeError if a cart item has no
    price."
    -   Expected evidence: the synthetic checkout issue/RCA describing a
        missing-price guard.

For each query, confirm: - relevant results appear near the top; -
result source type is RCA or Confluence when expected; - result has a
title and source URL/reference; - synthetic data is clearly labelled; -
semantic/vector search is actually available, not silently falling back
to keyword-only search; - database and embedding errors are surfaced
clearly.

A result found by keyword search alone is not proof that embedding
search works. Test a paraphrased query that does not copy the exact
source wording, and check that the vector stage ran.

## Step H --- Only then build the evaluation harness

Once the synthetic corpus is indexed and the smoke tests pass:

1.  Create labelled query-to-document expectations.
2.  Record a baseline for vector-only, keyword-only, and hybrid RRF
    search.
3.  Measure Recall@5/10, MRR@10, nDCG@10, no-match false positives, and
    latency.
4.  Tune reranking only after baseline metrics exist.
5.  Keep synthetic data labelled in reports and screenshots.

## Acceptance checklist for this immediate milestone

-   [ ] PostgreSQL starts and the expected schema/extensions exist.
-   [ ] The small synthetic seed corpus loads successfully.
-   [ ] The 500-document synthetic corpus loads successfully, with no
    unintended ID collisions.
-   [ ] Synthetic Confluence export pages load successfully.
-   [ ] Embedding generation is enabled and the model loads.
-   [ ] The configured vector dimension matches the database column.
-   [ ] Database checks confirm non-NULL vectors for the intended
    synthetic documents.
-   [ ] RCA and Confluence records can be retrieved with source
    provenance.
-   [ ] A paraphrased query demonstrates that semantic search is
    working.
-   [ ] Synthetic provenance is visible in results.
-   [ ] Re-running ingestion does not create duplicates.
-   [ ] Failed embedding operations are reported and can be retried.

## Updated coding-agent prompt

> Work only on the existing BugLens retrieval and database
> implementation. Current status: the synthetic bug/RCA/Confluence
> corpus has not yet been embedded. Inspect the real repository and
> schema first. The uploaded project archive contains
> `database/seeds/seed_documents.json`,
> `database/seeds/seed_documents_full.json`, and
> `database/seeds/confluence_export_sample.json`, but the archive does
> not include the documented `scripts/` directory; verify whether the
> scripts exist in the real working tree. Do not assume commands exist
> if they are absent.
>
> First make the current ingestion path runnable by restoring or
> implementing only missing CLI wrappers that reuse existing modules.
> Then load the small synthetic seed and confirm it generates and stores
> actual vectors. Next load the 500-document synthetic corpus, checking
> for source-ID collisions and preserving `synthetic=true`. Then ingest
> the Confluence export sample through the existing Confluence
> normalization and document loader, chunk it by headings, and embed it
> using the configured model. Confirm the configured vector dimension
> matches the database schema. Report document counts, vector counts,
> chunk counts, failed embeddings, model/dimension, and source types
> from the actual database.
>
> Add an end-to-end smoke test for pricing discount/coupon ordering and
> inventory timeout RCA retrieval. Confirm a paraphrased query exercises
> vector search, not just keyword fallback. Keep source URLs and
> synthetic labels in returned results. Make ingestion idempotent. Do
> not create duplicate tables, duplicate embedding pipelines, or fake
> successful results. Do not start ranking optimization until the
> synthetic data is indexed and verified. Finish with exact commands
> run, test results, and any remaining blockers.

------------------------------------------------------------------------

# Additional Module --- Prometheus and Time-Series Monitoring for BugLens

## 1. Purpose and boundary

Add **Prometheus monitoring** to observe BugLens retrieval and indexing
behavior over time. This is an operational/observability module; it is
not part of the semantic retrieval algorithm.

Prometheus is a monitoring system that scrapes numeric metrics over time
and includes its own local time-series database (TSDB). For a local
hackathon/MVP, you generally do **not** need to install a second TSDB
just to use Prometheus. Add another time-series database only if you
have a concrete requirement for longer retention, remote storage,
multi-node durability, or analytics that Prometheus's local storage does
not satisfy. Prometheus local storage is not itself a replicated
cluster. See the [Prometheus storage
documentation](https://prometheus.io/docs/prometheus/latest/storage/).

### Keep the data stores separate

  -----------------------------------------------------------------------
  Store                   What BugLens should put Examples
                          there                   
  ----------------------- ----------------------- -----------------------
  PostgreSQL + pgvector   Application records and bug reports, synthetic
                          retrieval knowledge     RCA/Confluence
                                                  documents, chunks,
                                                  embeddings, source
                                                  metadata, retrieval
                                                  references

  Prometheus TSDB         Time-stamped numeric    search latency,
                          operational             requests per second,
                          measurements            errors, embedding
                                                  failures, indexing
                                                  duration, candidate
                                                  counts

  Grafana (optional       Visualizes metrics      retrieval latency
  dashboard)              queried from Prometheus trends, error rate,
                                                  embedding coverage over
                                                  time
  -----------------------------------------------------------------------

**Do not store document bodies, RCA prose, chunks, embeddings, or
individual bug reports as Prometheus labels or time series.** Those
belong in PostgreSQL. Metrics should be numeric, aggregated, and use
bounded-cardinality labels.

## 2. Recommended architecture

``` text
BugLens React UI
      |
      v
FastAPI backend
  |-- retrieval pipeline ---> PostgreSQL + pgvector
  |-- indexing/embedding ---> PostgreSQL + pgvector
  |-- /metrics endpoint
            |
            | Prometheus scrapes every 15s (example)
            v
        Prometheus TSDB
            |
            v
       Grafana dashboard (optional)
```

Prometheus should scrape the FastAPI `/metrics` endpoint. Do not make
the user-facing retrieval request depend on Prometheus being available;
monitoring failure must not break bug investigation.

## 3. Metrics to instrument

Start with a small set of metrics that answer operational questions:

  -----------------------------------------------------------------------------------------
  Metric                                    Suggested Prometheus    Meaning
                                            type                    
  ----------------------------------------- ----------------------- -----------------------
  `buglens_http_requests_total`             Counter                 HTTP requests by
                                                                    route/method/status
                                                                    class

  `buglens_http_request_duration_seconds`   Histogram               HTTP request duration

  `buglens_retrieval_requests_total`        Counter                 Retrieval requests by
                                                                    result state/source
                                                                    mode

  `buglens_retrieval_duration_seconds`      Histogram               Time spent running
                                                                    retrieval

  `buglens_retrieval_candidates_total`      Counter or histogram    Candidate counts per
                                                                    retrieval stage; choose
                                                                    one consistent
                                                                    definition

  `buglens_embedding_documents_total`       Counter                 Documents processed by
                                                                    embedding status

  `buglens_embedding_duration_seconds`      Histogram               Embedding batch
                                                                    duration

  `buglens_ingestion_runs_total`            Counter                 Ingestion runs by
                                                                    source and status

  `buglens_ingestion_duration_seconds`      Histogram               Ingestion run duration

  `buglens_indexed_documents`               Gauge                   Current
                                                                    indexed-document count

  `buglens_documents_missing_embeddings`    Gauge                   Current count of
                                                                    documents missing
                                                                    vectors

  `buglens_documents_embedding_failed`      Gauge                   Current count of
                                                                    documents with failed
                                                                    embedding status

  `buglens_reranker_runs_total`             Counter                 Reranker outcomes such
                                                                    as cross-encoder,
                                                                    fallback, disabled,
                                                                    unavailable
  -----------------------------------------------------------------------------------------

Avoid unbounded labels such as raw query text, full document title, bug
ID, source URL, stack trace, user ID, or arbitrary exception message.
Use a small fixed set of labels such as `route`, `method`,
`status_class`, `source_type`, `stage`, and `status`.

## 4. Implementation plan

### Step 1 --- Add dependencies

Add a Prometheus Python client and FastAPI instrumentation library to
the project's existing dependency management (for example,
`prometheus-client` and `prometheus-fastapi-instrumentator`). Match the
project's current dependency manager; do not create a second dependency
file.

### Step 2 --- Expose `/metrics`

-   Add FastAPI instrumentation during app startup.
-   Expose `/metrics` on the backend.
-   Keep metrics endpoint access appropriate for the deployment
    environment; do not expose sensitive application internals publicly
    without controls.
-   Test that `GET /metrics` returns Prometheus text exposition.
-   Verify that normal API requests still work if monitoring is
    unavailable.

### Step 3 --- Add retrieval and embedding metrics

Instrument existing functions rather than rewriting them:

-   Measure total retrieval duration around the existing hybrid search
    entry point.
-   Record a retrieval outcome as success, empty, or error; distinguish
    empty results from actual failures.
-   Record which ranking path was used, including reranker status
    already reported by the retrieval code.
-   Time embedding batches in the existing embedding pipeline.
-   Count generated and failed vectors using the existing embedding run
    statistics.
-   Refresh document/vector coverage gauges from the database on a
    controlled interval or at the end of ingestion runs. Avoid a full
    table scan on every search request.

### Step 4 --- Configure Prometheus scraping

Create a configuration such as `monitoring/prometheus.yml`:

``` yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: "buglens-api"
    metrics_path: /metrics
    static_configs:
      - targets: ["buglens-api:8000"]
```

The target hostname must match the actual FastAPI service name and port
in your Compose file. If running the API directly on Windows instead of
inside Docker, use the correct host-reachable address. Do not copy the
example target blindly.

### Step 5 --- Add Prometheus to Docker Compose

Add a Prometheus service using an official Prometheus image, mount the
configuration read-only, and persist its TSDB data in a named volume.
Pin an appropriate version instead of using an unpinned `latest` tag in
a reproducible deployment.

Illustrative Compose fragment (adapt service names, image version, and
paths to your repository):

``` yaml
services:
  prometheus:
    image: prom/prometheus:<PINNED_VERSION>
    command:
      - "--config.file=/etc/prometheus/prometheus.yml"
      - "--storage.tsdb.path=/prometheus"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - prometheus_data:/prometheus
    ports:
      - "9090:9090"
    depends_on:
      - buglens-api

volumes:
  prometheus_data:
```

This is an example only. Integrate it into the existing Compose file
without duplicating top-level `services` or `volumes` sections. Set the
actual API service name correctly.

### Step 6 --- Optional Grafana dashboard

Add Grafana only if you need dashboards for the demo. Useful panels:

-   API request rate and error rate;
-   p50/p95 retrieval latency;
-   vector/keyword/hybrid retrieval outcomes;
-   embedding batches generated versus failed;
-   number of indexed documents and documents missing embeddings;
-   ingestion duration and failures;
-   reranker mode distribution.

Prometheus is the metrics collection/storage component; Grafana is the
optional visualization layer.

## 5. Useful initial PromQL queries

These examples assume the suggested metric names and histogram buckets
are actually implemented. Adapt names to the emitted metrics.

**Request rate:**

``` promql
sum(rate(buglens_http_requests_total[5m]))
```

**HTTP 5xx rate:**

``` promql
sum(rate(buglens_http_requests_total{status_class="5xx"}[5m]))
```

**p95 retrieval duration:**

``` promql
histogram_quantile(
  0.95,
  sum by (le) (rate(buglens_retrieval_duration_seconds_bucket[5m]))
)
```

**Embedding failures per minute:**

``` promql
sum(rate(buglens_embedding_documents_total{status="failed"}[5m])) * 60
```

## 6. Do you need a separate time-series database?

### Recommended MVP choice: Prometheus's built-in TSDB

Use this when you need: - current operational metrics and historical
trends; - retrieval latency and error-rate monitoring; -
embedding/indexing job visibility; - a simple local or single-instance
hackathon deployment.

It avoids operating another database. Prometheus stores scraped metric
samples in its own local time-series database.

### Add a separate TSDB only for a specific requirement

Consider an external/remote time-series store if you need capabilities
such as long-term retention, multi-node durability, or centralized
storage across many Prometheus instances. Choose one only after
specifying retention, scale, availability, and query requirements.

**Do not put Prometheus metrics into the BugLens PostgreSQL/pgvector
tables by default.** PostgreSQL remains the source for retrieval
documents and vectors; Prometheus TSDB is for monitoring measurements.

## 7. Tests and acceptance criteria

-   [ ] FastAPI exposes `/metrics`.
-   [ ] Prometheus reports the BugLens target as `UP`.
-   [ ] A retrieval request increments the expected request metric.
-   [ ] Retrieval latency is observed even for empty results and failed
    requests, with outcomes distinguished.
-   [ ] Embedding and ingestion success/failure counts match actual run
    statistics.
-   [ ] Current indexed-document and missing-vector gauges agree with
    database checks.
-   [ ] Metrics do not contain raw bug text, document contents, URLs,
    credentials, or unbounded IDs as labels.
-   [ ] BugLens retrieval still works when Prometheus is stopped.
-   [ ] Prometheus TSDB data survives container recreation through a
    named volume.
-   [ ] Grafana is optional and does not become a dependency for the
    core retrieval path.

## 8. Updated order of work

1.  Verify schema and load/embedding of synthetic RCA + Confluence data.
2.  Confirm real vectors exist and smoke-test semantic retrieval.
3.  Build the labelled retrieval evaluation set and capture baseline
    metrics.
4.  Fix correctness issues in chunking, provenance, source filtering,
    and RCA ranking.
5.  Add Prometheus metrics for retrieval, embedding, and ingestion.
6.  Add Prometheus scraping and verify the target is `UP`.
7.  Add Grafana if the team needs a monitoring dashboard for the demo.
8.  Optimize retrieval/database performance based on measured evidence.
