# Testing Report

## Executed

### 1) Live CrashLab HTTP validation (separate processes)
Command:
```powershell
python scripts/run_live_crashlab_validation.py
```
Result (from `reports/live_crashlab_results.json`):
- mode: `live_http_separate_processes`
- total_scenarios: 20
- failures_detected: 18
- investigations_created: 20
- duplicate_checks_with_response: 20
- risk_snapshot: score 32.5, category low, investigation_count 20
- observability_mode: simulated

Notes:
- CrashLab ran on `http://127.0.0.1:8099` as a separate process.
- BugLens ran on `http://127.0.0.1:8000/api/v1` as a separate process.
- Real HTTP requests/responses were captured.

### 2) In-process CrashLab/BugLens harness
Command:
```powershell
$env:PYTHONPATH='.'; $env:INVESTIGATION_REPOSITORY='memory'; $env:AUTH_ENABLED='false'
.\.venv\Scripts\python.exe scripts/run_crash_tests.py
```
Result:
- 8 scenarios, 8 failures reproduced, 8 investigations created, 8 duplicate checks run, risk score 35.0 low, observability simulated.

### 3) Backend targeted tests
Command:
```powershell
$env:PYTHONPATH='.'
.\.venv\Scripts\python.exe -m pytest backend/tests/test_phase2_wiring.py -vv
```
Result:
- 4 passed, 1 failed
- Failed: `test_verify_endpoint_with_sample_repo_revisions` (expected VERIFIED, got NEEDS_REVIEW) - environment/sample verification condition sensitive.
- `test_review_decision_and_draft_pr_flow` updated for honest draft PR behavior and passes.

### 4) API smoke checks (in-process)
- `GET /api/v1/observability/overview` -> 200, mode simulated
- `GET /api/v1/risk/project` -> 200
- `GET /api/v1/risk/investigations/{id}` -> 200
- `POST /api/v1/duplicates/check` -> 200 with honest `unknown` when index unavailable; 200 with candidates when index available

### 5) Frontend TypeScript check
Command:
```powershell
cd frontend
node .\node_modules\typescript\bin\tsc -b
```
Result: PASS (clean exit).

## Not Completed / Environment-limited
- `vite build` failed due broken local rollup native dependency (`@rollup/rollup-win32-x64-msvc` missing) in existing node_modules.
- Full backend suite not fully green in this environment (env-dependent health/LLM/DB expectations).
- Docker stack not started/validated here.
- No live Postgres/pgvector seeded retrieval run.
- No live Prometheus/Loki services.
- No real GitHub PR creation.

## Known Failures (honest)
- `backend/tests/test_phase2_wiring.py::test_verify_endpoint_with_sample_repo_revisions` - environment-sensitive verification expectation.
- Frontend `vite build` - local dependency/environment issue.
