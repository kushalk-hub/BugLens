# Testing Report

Date: 2026-12-27 (local verification run)

## Environment

- OS: Windows (win32)
- Python: `.venv` (`python 3.12`)
- Node: frontend toolchain in the Node 22 Docker build (`Vite 8.4.6`)
- DB: PostgreSQL/pgvector in existing Compose project `buglens1` (not reset)
- Local GPT-2 snapshot: `C:\Users\kusha\.cache\huggingface\hub\models--gpt2\snapshots\607a30d783dfa663caf39e06633721c8d4cfcd7e`
- Live Docker backend used for E2E: `http://localhost:8000/api/v1`
- Live Docker frontend used for browser E2E: `http://localhost:5173`
- Docker compose project reconciled safely: `docker compose -p buglens1 -f docker-compose.yml up -d` (existing `buglens1_buglens_pgdata` volume preserved)

## Executed Results

### 1) Local GPT-2 load/generation (real)
- Loaded local GPT-2 from the existing snapshot (no download, no model-file modification).
- Generation smoke result: `provider=local_gpt2`, `model=gpt2`, non-empty draft, `latency_ms≈2897.8`.

### 2) Full Python test suite (real)
Command:
```powershell
$env:PYTHONPATH='.'; .\.venv\Scripts\python.exe -m pytest -v --tb=short
```
Result:
- **318 passed, 9 skipped, 16 warnings in 250.30s (0:04:10)**
- Exit code: 0
- Warnings are existing collection/deprecation warnings (Pydantic/Test* class-name collection warnings; tarfile deprecation from checkout overlay).

### 3) Frontend build/tests (real)
Commands:
```powershell
cd frontend
npm run build
npm test
```
Result:
- Build: **PASS** (`tsc -b && vite build`, exit 0)
- Docker tests: **16 test files passed, 70 tests passed**, exit 0
- `npm audit`: **0 vulnerabilities**

The five Graphify CLI-dependent tests skipped in the host `.venv` passed inside the backend container (Graphify CLI 0.9.134). The remaining skips were two Python-version-targeted tests, one unconditional PostgreSQL test skip, and one clean-tree assertion skipped because `sample_repo` has pre-existing user changes.

### 4) Live API end-to-end workflow (real, local backend + real DB)
Investigation: `5ca5e43f-4327-4647-9e53-dd250ff9bf6a` (BL-001 nested blueprint prefix lost, `sample_repo`, buggy baseline `7916628`).

Verified live responses:
- `POST /api/v1/investigations` -> 200, investigation created.
- Polling reached `COMPLETED` after ~26s.
- `GET /api/v1/investigations/{id}/report` -> 200, `test_outcome=FAILED`, `verification_status=NOT_VERIFIED` initially, facts=17, history_matches=10, code_locations=5.
- Report includes `gpt2_draft.status=GENERATED` (`provider=local_gpt2`, model `gpt2`) and 9-node `workflow_trace` including `gpt2_draft_generation` and `validate_draft_output`.
- `GET /api/v1/metrics` -> 200 (total investigations observed during run: 63).
- `GET /api/v1/risk/project` -> 200 (score 51.0, medium, `deterministic_rule_based_v1`).
- `POST /api/v1/duplicates/check` -> 200 (top score 1.0, 5 candidates; reasoned results). Duplicate decisions persisted (8 items) via `/api/v1/duplicates/decisions`.
- `POST /api/v1/search` -> 200 (10 results; vector/keyword/fuzzy methods reported; `pgvector+sentence-transformers/all-MiniLM-L6-v2`).
- `GET /api/v1/crash-testing/results` -> 200 (20 scenarios, 18 failures detected from existing live CrashLab artifact).
- `GET /api/v1/observability/overview` -> 200 in live mode. Prometheus returned request counter samples and Loki returned 20 live backend log lines after enabling Alloy collection.
- `GET /api/v1/graphify/meta?investigation_id=...` -> 200 (available; latest live graph 18 files, 117 symbols, 177 links).
- `GET /api/v1/investigations/{id}/impact` -> 200, populated (`direct=15`, `transitive=44`, `affected_tests=6`) using indexed graph version `0f829330d60e89d4a97c3509114936ddda6db63b`; disclaimer states requested commit was unindexed and indexed graph version was used.
- `POST /api/v1/investigations/{id}/propose` -> 200, real unified diff, `agent_runtime=heuristic-fallback`, `ran_tests=false`.
- `POST /api/v1/investigations/{id}/review` -> 200, decision `APPROVED` recorded.
- Draft PR was not requested during the initial verification pass. GitHub CLI/auth are now available in the backend container.

### 5) Fix verification (real execution evidence)
Initial issue: live `/verify` returned `BLOCKED` with `git apply: error: corrupt patch at line 18`.

Root cause (confirmed):
- `VerificationRequest.candidate_patch` passed through strict request whitespace stripping, removing the final newline required by unified diff/apply.
- Baseline test hashes were computed from the dirty `sample_repo` working tree while execution used the clean baseline checkout overlay, causing a false tamper signal.

Fixes applied:
- Preserve final newline for `candidate_patch` in API contract validation.
- Write patch files with LF + final newline.
- Hash baseline tests from the exact baseline git revision (`git show <sha>:...`) with CRLF/LF normalization.
- Corrected BL-001 heuristic patch to apply cleanly on baseline and pass tests (validated by actual `git apply` + `pytest`).

Post-fix live verification (local backend, real API):
- `POST /api/v1/investigations/{id}/verify` with proposed patch -> **`VERIFIED`**
- `baseline_run`: PASSED, exit 0, 2 passed (`pytest tests/test_blueprints.py -q`)
- `candidate_run`: PASSED, exit 0, 2 passed
- `integrity`: `test_executed=true`, `test_not_skipped=true`, `test_unmodified=true`, `suite_not_shrunk=true`
- DB state after review: `verification_status=VERIFIED`, `status=COMPLETED`

Post-fix docker backend smoke (same investigation, mounted code, port 8000):
- `POST /api/v1/investigations/{id}/propose` -> 200 (diff returned)
- `POST /api/v1/investigations/{id}/verify` -> **`VERIFIED`**, candidate PASSED, `test_unmodified=true`

### 6) Frontend browser verification (real)
Browser session (`agent-browser`) against `http://127.0.0.1:5175`:
- Pages rendered against live backend data. Duplicate search returned HTTP 200 after the local embedding model loaded; the first call took longer than the UI check window. Duplicate-key warnings were fixed in the duplicate result and decision lists.
- Routes exercised: `/`, `/submit`, `/investigations`, `/duplicates`, `/reports`, `/graph`, `/crash-testing`, `/test-verification`, `/release-risk`, `/settings`, `/observability`, `/integrations`.
- Dashboard showed live backend data (69 investigations observed).
- Reports page loaded real reports (42 reports / 8 verified / 35 awaiting review observed).
- Graph page showed real Graphify metadata/impact edges and disclaimer.
- Fix Verification page showed persisted impact evidence and honest verification state. Draft PR creation was not invoked because it commits and pushes.
- CORS fixed for dev browser origins (`localhost/127.0.0.1` ports 5173/5175).

### 7) Docker stack reconciliation (real, safe)
- Existing `buglens1` compose project was reconciled without resetting DB/volumes.
- `docker compose -p buglens1 -f docker-compose.yml up -d` brought services up.
- Fixed `scripts/migrate.py` to read SQL files with `utf-8-sig` (BOM in migration files caused container startup failure).
- Verified healthy services: `buglens1-postgres-1`, `buglens1-backend-1`, `buglens1-frontend-1`, `buglens1-crashlab-1`.
- Smoke: `GET http://127.0.0.1:8000/api/v1/health` 200, frontend `http://127.0.0.1:5173/` 200, crashlab `http://127.0.0.1:8099/health` 200.
- Data integrity preserved: `indexed_documents=42039`, `public tables=36`, latest migration includes `0016_verification_status_blocked.sql`.

## Not Completed / Environment-Limited

- Prometheus returns request-counter series. Grafana Alloy now ships logs from BugLens Compose services to Loki through a Docker API proxy restricted to read-only container and network discovery.
- The host `.venv` lacks the Graphify CLI, so five CLI-dependent tests skip there. They passed in the backend container, where Graphify CLI 0.9.134 is installed. Two tests skip because Python 3.12 is outside their target condition; one database test has an unconditional skip; one clean-tree check skips to preserve pre-existing `sample_repo` changes.
- GitHub CLI is installed and authenticated in the backend container. A draft PR was not created in this verification pass.
- Benchmark artifact `reports/performance_benchmark.json`: GPT-2 model load 24.4s, first/warm generation 6.2s/4.7s at 160 output tokens, 1,044.9 MiB peak host process RSS, API investigation 58.7s, cold duplicate check 77.5s, four warm concurrent duplicate checks 4.1–5.7s each, retrieval 2.7s, verification 4.2s, and backend container 599.2 MiB at sample time.
- The Docker backend mounts the existing local GPT-2 snapshot read-only at `/opt/models/gpt2`; the local model is configured.
- No commit/push performed (explicit user authorization required).

## Known Honest Failures / Constraints

- `sample_repo` has pre-existing local tracked modifications; tests/verification use isolated git overlays and do not require resetting it.
- Draft PR creation writes a real commit and pushes it to the configured sample repository.
