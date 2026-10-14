# data/ — datasets, evaluation assets and generated corpora

Layout (large/derived files are gitignored; small curated files are committed):

| Path | Committed | What it is |
|---|---|---|
| `raw/` | no | Downloaded source datasets (untouched). |
| `raw/swebench_lite/` | no | SWE-bench Lite parquet (test 300 + dev 300), via HuggingFace. |
| `processed/issues.csv` | no | Full corpus mapped to the `Document` shape (archive + SWE-bench). |
| `processed/generated_bugs.csv` | no | 500-row synthetic bug set (mirror of `seed_documents_full.json`). |
| `duplicate_pairs.yaml` | yes | 35 evaluation pairs (`query` → `expected_external_id`). |
| `sample_app.log` | yes | 1,000 synthetic server-log lines for signature normalisation. |

## Provenance

- **`archive (10)/`** (repo root, gitignored) — Mozilla/Netscape bug reports:
  `fix.csv` / `sev.csv` (32,426 usable rows) with `Description`, `Fixing_time`,
  `Severity`, `Label`. Imported as `source_type = JIRA`, `synthetic = false`.
- **SWE-bench Lite** (`SWE-bench/SWE-bench_Lite`, HuggingFace) — real GitHub issues
  with gold patches and tests. `affected_files` is derived from each instance's
  `patch` (`diff --git a/<path> b/<path>`). Imported as `source_type = GITHUB_ISSUE`,
  `synthetic = false`.
- **Generated** — `scripts/generate_bugs.py` produces `seed_documents_full.json`
  (500 rows, all `synthetic = true`) referencing files under `sample_repo/`.

## How it was produced

```powershell
# 1. download SWE-bench Lite (no auth) into data/raw/swebench_lite/
.venv\Scripts\python.exe -c "from huggingface_hub import hf_hub_download as d; [d(repo_id='SWE-bench/SWE-bench_Lite', filename=f'data/{s}-00000-of-00001.parquet', repo_type='dataset', local_dir='data/raw/swebench_lite') for s in ('test','dev')]"

# 2. build processed corpus + seed_minimal.csv + duplicate_pairs.yaml + sample_app.log
.venv\Scripts\python.exe scripts/import_external.py

# 3. generate the 500-row synthetic set
.venv\Scripts\python.exe scripts/generate_bugs.py
```

## Column shape (`processed/issues.csv`, `seed_minimal.csv`)

`source_type, external_id, title, body, source_url, affected_files, synthetic`

`affected_files` is `|`-separated (commas are unsafe inside CSV).

## Load into PostgreSQL

```powershell
# small curated subset
.venv\Scripts\python.exe scripts/load_seeds.py --seed database/seeds/seed_minimal.csv

# full synthetic set
.venv\Scripts\python.exe scripts/load_seeds.py --seed database/seeds/seed_documents_full.json

# large real corpus (keyword/fuzzy first; embeddings are slow on CPU)
.venv\Scripts\python.exe scripts/load_seeds.py --seed data/processed/issues.csv --no-embed --limit 2000
```

## Evaluation

`scripts/evaluate_retrieval.py` scores `search_history` against `duplicate_pairs.yaml`
(`expected_external_id` → document id). Latest run over the full Mozilla corpus
(32,755 docs; keyword + fuzzy only, no embeddings):

```
Recall@10      : 1.000  (35/35)
MRR            : 0.957
mean Prec@10   : 1.000
```

The fuzzy `pg_trgm` stage is O(n) per query (~6 s at 32k docs), so run the evaluator in the
background and/or load only a subset.

## Notes / limits

- Archive rows have **no `source_url` and no `affected_files`** — the Mozilla corpus
  is text-only. `affected_files`/localisation ground truth comes from SWE-bench rows.
- Real-provenance rows are `synthetic = false` (new real `source_url` where known). This
  amends ADR-0003 for imported data; the hand-written synthetic seeds stay `synthetic = true`.
- SWE-bench `affected_files` refer to upstream repos (e.g. `django/...`), not to
  `sample_repo/`; only the generated synthetic set references `sample_repo/` paths.
- Logs (`sample_app.log`) are not yet loaded into any table — see the log-source-type decision.
