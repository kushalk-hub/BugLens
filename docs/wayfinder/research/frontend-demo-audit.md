# BugLens — Frontend / Run-Surface / Demo-Evidence Audit

**Audit date:** 2026-10-20
**Auditor:** read-only planning subagent
**Repo:** `D:\BugLens` (branch `docs/production-readme-update`, HEAD `69fcf66`)
**Method:** file reads + `git log` / `git status` / `grep` only. **No** server started, **no** build run, **no** `npm install`/`npm test`/`npm run build` executed by me. Recorded test output files were read as prior evidence.

Every claim below carries a `path:line` citation. Anything I could not read directly is marked **UNVERIFIED**.

---

## 0. Executive summary (decision-relevant)

| # | Finding | Evidence |
|---|---|---|
| 1 | **React 18.3.1, not React 19.** The brief's premise is wrong. | `frontend/package.json:26-27`; `frontend/node_modules/react/package.json` → `18.3.1` |
| 2 | **Playwright is not installed and not a dependency.** `frontend/playwright_output.txt` is a **Vitest failure log**, not a Playwright run. | `frontend/package.json` (no `playwright`); `frontend/node_modules/playwright` absent; `frontend/playwright_output.txt:1-13` = `"Error: Vitest failed to access its internal state."`; last line `"Error: No tests found"` |
| 3 | **Only 6 of 8 routed screens touch the network, and 2 of those 6 only for browser-local IDs.** Repositories and Settings make **zero** API calls; Integrations & Test-Verification are unrouted. | §2.2 |
| 4 | **The Repositories page makes zero API calls** and seeds one fake entry pointing at a path that is never sent to the server. | `frontend/src/services/repoStore.ts:32-46` |
| 5 | **Settings is entirely hardcoded** — API-key "Set/Not set", "OpenRouter", "BGE-M3", "pgvector", "v1", "Active (Docker)" are literal strings, not readings. | `frontend/src/pages/SettingsPage.tsx:83-86,147-154,168-179` |
| 6 | **Integrations page is a static 6-card catalogue** with disabled Connect buttons. | `frontend/src/pages/IntegrationsPage.tsx:11-54,86-94` |
| 7 | **There is no list endpoint**, so the Investigations and Evidence Reports pages are empty on a fresh browser even if the DB is full. | `frontend/src/pages/InvestigationsListPage.tsx:25` — *"The API currently has no list endpoint."* |
| 8 | **Reasoning provenance IS surfaced** (model vs deterministic template, with the failure reason). | `frontend/src/services/reportAggregation.ts:130-176`; `frontend/src/pages/ReportPage.tsx:415-436` |
| 9 | **The Graphify page is the real artifact, iframed**, and the UI states which renderer produced it. | `frontend/src/components/GraphView.tsx:112-122`; `frontend/src/pages/ReportPage.tsx:609-615` |
| 10 | **No CI.** `D:\BugLens\.github` does not exist. | `Test-Path D:\BugLens\.github` → `False` |
| 11 | **Not reproducible from a clean checkout without steps**: `.env` is git-ignored; on a bare checkout the backend defaults to `sqlite` + `memory` repository + `heuristic` LLM + **no `SAMPLE_REPO_PATH`** ⇒ test execution skipped and the graph stage SKIPPED. | `backend/app/core/config.py:27-30,34`; `.gitignore:8-11`; `backend/app/services/investigation_service.py:564-566,377-378` |
| 12 | **Seed corpus and sample repo describe different systems.** Seeds reference `shop/pricing.py`, `shop/cart.py`; `sample_repo/` contains `src/tinyroute/`. | `database/seeds/seed_documents.json:5-8` vs `sample_repo/src/tinyroute/` listing |
| 13 | **`package.json` and `package-lock.json` are out of sync** (lock root deps list `reactflow`; package.json does not). `npm ci` risk in both Dockerfiles. | `frontend/package-lock.json:25` vs `frontend/package.json:13-30` |
| 14 | **`frontend/README.md` still says "No components exist yet"** — the folder README is badly stale. | `frontend/README.md:3-5` |
| 15 | **Recorded vitest evidence is from a different tree state** (it lists `light-canvas.test.tsx`, which does not exist; it omits `MetricsPage.test.tsx` and `reportAggregation.test.ts`, which do). | `frontend/vitest-output.txt` vs `frontend/src/tests/` listing |

---

## 1. FRONTEND STACK & BUILD

### 1.1 Declared dependencies — `frontend/package.json`

| Package | `package.json` range | Installed (`node_modules/<pkg>/package.json`) | Lockfile (`package-lock.json`) |
|---|---|---|---|
| `react` | `^18.3.1` (`package.json:26`) | **18.3.1** | 18.3.1 (`:5830-5831`) |
| `react-dom` | `^18.3.1` (`:27`) | 18.3.1 | — |
| `react-router-dom` | `^6.27.0` (`:28`) | 6.30.6 | 6.30.6 (`:5935-5936`) |
| `vite` | `^5.4.8` (`:50`) | 5.4.21 | 5.4.21 (`:6727-6728`) |
| `tailwindcss` | `^3.4.14` (`:47`) | 3.4.19 | 3.4.19 (`:6331-6332`) |
| `typescript` | `^5.5.3` (`:48`) | 5.9.3 | 5.9.3 (`:6582-6583`) |
| `vitest` | `^2.1.3` (`:51`) | 2.1.9 | 2.1.9 (`:6810-6811`) |
| `lucide-react` | `^0.454.0` (`:25`) | 0.454.0 | 0.454.0 (`:5244-5245`) |
| `@tanstack/react-query` | `^5.59.0` (`:22`) | 5.104.2 | 5.104.2 (`:2482-2483`) |
| `reactflow` | **NOT in `package.json`** | **11.11.4 (installed)** | 11.11.4 (`:5974-5975`) and listed in the lock root deps (`:25`) |
| `zustand` | **NOT in `package.json`** | **4.5.7 (installed, transitive via reactflow)** | 4.5.7 (`:7039-7040`) |
| `playwright` / `@playwright/test` | **ABSENT** | **NOT INSTALLED** | absent from lockfile |

**Correction to the brief:** the stack is React **18.3.1**, Vite 5, Tailwind 3.4, TS 5.9, Vitest 2.1.9. `reactflow` and `zustand` are *installed* but appear in **no** `import` in `frontend/src` — verified by grep across `frontend/src` (zero hits for `reactflow`/`zustand`/`from 'reactflow'`). The 7-stage canvas is therefore **not** a ReactFlow graph: it is a hand-rolled vertical list (`frontend/src/components/process/StageProcessView.tsx:19-63`).

`@tanstack/react-query` is declared and installed but **never used** in `frontend/src` — all fetching is hand-rolled `fetch` + `useState`/`usePolling`.

### 1.2 npm scripts — `frontend/package.json:6-12`

```
"dev":     "vite"
"build":   "tsc -b && vite build"
"preview": "vite preview"
"test":    "vitest run"
"lint":    "eslint . --report-unused-disable-directives --max-warnings 0"
```

- **No stub scripts.** All five are real.
- `lint` uses `--max-warnings 0`, and `eslint.config.js:20` sets `react-refresh/only-export-components` to `'warn'` — so any warning fails the lint gate. Whether it currently passes is **UNVERIFIED** (lint not re-run).
- There is **no** `e2e`, `test:e2e`, `playwright`, or `typecheck` script. `npm test` == `vitest run` only.

### 1.3 Build config

- `frontend/vite.config.ts:6-24` — `defineConfig` from `vitest/config` (single file for app + test config), alias `@` → `./src` (`:9-11`), dev server `port: 5173`, `host: '0.0.0.0'` (`:13-16`); vitest `environment: 'jsdom'`, `globals: true`, `setupFiles: ['./src/tests/setup.ts']`, `include: ['src/**/*.{test,spec}.{ts,tsx}']` (`:17-23`).
  - Note the vitest `include` is `src/**` only → `frontend/tests/` (which contains only a README) is **not** in the test glob.
- `frontend/tsconfig.json:2-23` — `strict: true`, `noUnusedLocals: true`, `noUnusedParameters: true`, `noFallthroughCasesInSwitch: true`, `jsx: 'react-jsx'`, `noEmit: true`, `paths: { "@/*": ["./src/*"] }`.
- `frontend/tsconfig.node.json` exists (referenced at `tsconfig.json:23`).

### 1.4 Lockfile consistency

`frontend/package-lock.json` exists and is committed (256 826 bytes, `lockfileVersion: 3` at `:4`).

**Out of sync with `package.json`:**
- Lock root dependency block `package-lock.json:8-30` lists `"reactflow": "^11.11.4"` (`:25`) — **`package.json:13-30` does not contain `reactflow`**.
- `zustand` is only a transitive dep of `reactflow` (`package-lock.json:7039`), not a direct dep of either manifest.
- Both Dockerfiles run `npm ci` when a lockfile exists: `docker/frontend.Dockerfile:17` and `docker/frontend.prod.Dockerfile:19` → `RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi`.
  - **UNVERIFIED (not re-run):** whether `npm ci` currently aborts on the `reactflow` mismatch. npm normally reports *"package.json and package-lock.json are not in sync"* for root-level discrepancies; this is a **live risk for `docker compose build`**, not a verified failure.

### 1.5 Build artifacts

`frontend/dist/` exists (git-ignored via `.gitignore` `frontend/dist/`), last written **2026-10-20 20:31:22**:
- `frontend/dist/index.html` (1 230 B)
- `frontend/dist/assets/index-B7oo-JpL.css` (36 584 B)
- `frontend/dist/assets/index-D-YSaQlM.js` (353 471 B)

This is evidence a build succeeded locally on the audit date; I did not re-run it.

---

## 2. ROUTES & PAGES — exhaustive

Router: `frontend/src/routes.tsx:32-52`. Entry: `frontend/src/main.tsx` → `<BrowserRouter><AppRoutes/></BrowserRouter>`.

`frontend/src/App.tsx` is intentionally empty:
```
// App entry moved to ./routes (AppRoutes). This module is intentionally empty.
export {};
```
(`frontend/src/App.tsx:1-2`)

### 2.1 Route table (`frontend/src/routes.tsx:34-49`)

| # | Route | Element | Line |
|---|---|---|---|
| 1 | `/` | `<Navigate to="/repositories" replace />` (index) | `:36` |
| 2 | `/submit` | `SubmitBugPage` | `:37` |
| 3 | `/investigations` | `InvestigationsListPage` | `:38` |
| 4 | `/investigations/:id` | `InvestigationPage` | `:39` |
| 5 | `/investigations/:id/report` | `ReportPage` | `:40` |
| 6 | `/repositories` | `RepositoriesPage` | `:41` |
| 7 | `/reports` | `ReportsPage` | `:42` |
| 8 | `/metrics` | `MetricsPage` | `:43` |
| 9 | `/settings` | `SettingsPage` | `:44` |
| 10 | `/graph` | `<Navigate to="/investigations" replace />` | `:45` |
| 11 | `/test-verification` | `<Navigate to="/investigations" replace />` | `:46` |
| 12 | `/integrations` | `<Navigate to="/investigations" replace />` | `:47` |
| 13 | `*` | `NotFound` (custom empty state) | `:48` |

### 2.2 Page-by-page: endpoints, real vs mocked

#### `SubmitBugPage` — `frontend/src/pages/SubmitBugPage.tsx`
- **API:** `POST {BASE_URL}/investigations` — via `createInvestigation()` (`frontend/src/services/investigations.ts:54-58`), called at `SubmitBugPage.tsx:152-161`. `source: 'MANUAL'` hardcoded (`:157`).
- **REAL** for the submission.
- **MOCKED (hardcoded) sample payload:** `SAMPLE_DATA` at `SubmitBugPage.tsx:31-42`, loaded by the "Load sample data" button (`:196-199`, handler `:135-140`):
  ```ts
  const SAMPLE_DATA: FormData = {
    title: 'Payment total incorrect when coupon and discount are combined',
    description: 'When a user applies both a percentage coupon code (e.g., SAVE20) and an item-level discount at checkout, the final payment total is calculated incorrectly. ...',
    repro_steps: '1. Add an item with a 10% item-level discount to the cart.\n2. Apply coupon code "SAVE20" (20% off).\n3. Proceed to checkout.\n4. Observe the total — it does not match manual calculation.',
    stack_trace: 'Traceback (most recent call last):\n  File "shop/checkout.py", line 84, in calculate_total\n ... AssertionError: Expected 72.00, got 76.80',
    jira_key: 'PAY-108',
    repo_url: 'https://github.com/example/shop',
    commit_sha: 'a1b2c3d',
  };
  ```
  These paths (`shop/checkout.py`, `shop/pricing.py`) **do not exist** in `sample_repo/` (which is `src/tinyroute/`). A reviewer clicking "Load sample data" submits a bug about a `shop/` codebase while the backend analyses `sample_repo/src/tinyroute/`.
- Client-side validation mirrors the backend constraints exactly (`:44-59` vs `shared/api_contracts/models.py:61-89`).
- Page copy: *"Developer convenience — fills the form with a demo investigation"* (`:200-202`).

#### `InvestigationsListPage` — `frontend/src/pages/InvestigationsListPage.tsx`
- **API:** `GET {BASE_URL}/investigations/{id}` — **only for IDs already in this browser's localStorage** (`getRecentInvestigations()` → `services/investigations.ts:42-52` → `getInvestigation` `:60-61`).
- **MOCKED/partial:** the *set* of investigations comes from `window.localStorage` key `buglens.recent-investigations` (`services/investigations.ts:11,21,29`). There is **no list endpoint** — the page says so at `:25`:
  > *"The API currently has no list endpoint. Reports submitted in this browser are tracked here."*
- Consequence: **on a fresh browser the list is empty** even when the database holds many investigations. The empty state is *"No tracked reports yet"* (`:25`).

#### `InvestigationPage` — `frontend/src/pages/InvestigationPage.tsx`
- **API (all REAL):**
  - `GET {BASE_URL}/investigations/{id}` — polled (`hooks/useInvestigation.ts:17` → `services/investigations.ts:60-61`), every 1 500 ms, max 120 polls, stops on terminal status (`hooks/useInvestigation.ts:19-24`; `hooks/usePolling.ts:42-77`).
  - `GET {BASE_URL}/investigations/{id}/report` — fetched **only once terminal** (`InvestigationPage.tsx:221-257`; call at `:226`).
  - `GET {BASE_URL}/investigations/{id}/graphify/meta` — `:262` → `services/investigations.ts:69-70`.
  - `GET {BASE_URL}/investigations/{id}/graphify` — **probe** (`probeGraphify`, `:280`; `services/investigations.ts:83-91`).
- **Note (side effect):** the graphify probe (`:276-300`) runs on mount **regardless of investigation status**; the backend generates the artifact on demand in `GET /investigations/{id}/graphify` (`backend/app/services/investigation_service.py:586-611`, 120 s cap). So opening the page can trigger a ~2-minute server-side graph build.
- **MOCKED:** none in the data path. **Deliberately disabled:** the "Pause" button is `disabled` with `title="Pause is not available in this demo build"` (`:372-379`).
- Stage mapping is deterministic: `services/stageMapping.ts:86-180`, labels at `:38-46` (`Submit Bug`, `Retrieve History`, `Localize Code`, `Plan Hypotheses`, `Code Graph`, `Run Tests`, `Evidence Report`).
- Fallback copy when the backend reports nothing: `:101-119` (e.g. `'Created via POST /investigations (201).'`, `'Hypotheses pending.'`, `'No details available yet.'`).
- Stalled banner after 120 polls × 1.5 s: `:390-400` — *"Investigation has not progressed in 60s — the backend may still be working."* (the code says 60 s; the actual bound is 120 polls ≈ 180 s — `useInvestigation.ts:23`).

#### `ReportPage` — `frontend/src/pages/ReportPage.tsx`
- **API (all REAL):**
  - `GET {BASE_URL}/investigations/{id}/report` (`:249`)
  - `GET {BASE_URL}/investigations/{id}/graphify/meta` (`:252`)
  - `GET {BASE_URL}/investigations/{id}/graphify/report` (`:255`; `services/investigations.ts:76-81`)
  - `GET {BASE_URL}/investigations/{id}/graphify` — iframe `src` (`:326`, `:640`, `:695`; `services/investigations.ts:72-74`)
- **MOCKED:** none. Explicit refusal to fabricate, at `:367-368`:
  > `/* Severity/subsystem are not in the API contract — showing them as hardcoded chips would fabricate findings, so none rendered. */`
- 409 → *"Report not ready — investigation still running. Retrying automatically…"* with auto-retry up to 40 × 1.5 s (`:278-290`, `:310-314`). 404 → *"Unknown investigation. Check the ID and try again."* (`:315-319`).

#### `RepositoriesPage` — `frontend/src/pages/RepositoriesPage.tsx`
- **API calls: ZERO.** Data comes entirely from `window.localStorage` (`services/repoStore.ts:1,66-76`).
- **MOCKED:** the first-visit seed, `services/repoStore.ts:32-46`:
  ```ts
  function seedRepos(): RepoEntry[] {
    const now = new Date().toISOString();
    return [
      {
        id: newId(),
        name: 'BugLens demo corpus (demo)',
        path: 'sample_repo',
        description:
          'Single synthetic demo repository for the BL-001 walkthrough. Catalogue only — no code is uploaded.',
        language: 'Python',
        synthetic: true,
        createdAt: now,
      },
    ];
  }
  ```
  Persisted on first visit (`repoStore.ts:71-75`).
- The page is explicit that it is inert (`:75-78`):
  > *"Local catalogue only — selecting a card does not change backend analysis (fixed server SAMPLE_REPO_PATH). Card paths are never sent to any endpoint."*
- Card copy repeats it (`components/repos/RepoCard.tsx:60-63`): *"Catalogue only — paths are never sent to the backend. Investigations read the server-side sample repo directly."*
- `RepoCard.tsx:4-8` documents the strict contract: *"ONLY localStorage fields. No status pills, file counts, sync times, SHAs, progress, or queue data — none exist in any backend response."*
- Header shows *"N Active Units"* (`:46-51`) — a **static count of localStorage entries**, not server repos.

#### `ReportsPage` — `frontend/src/pages/ReportsPage.tsx`
- **API:** `GET {BASE_URL}/investigations/{id}/report` for each **localStorage-known** ID (`:15-21`).
- **MOCKED/partial:** the *set* of reports is browser-local (same `buglens.recent-investigations` key). Counts (`Reports available`, `Verified`, `Awaiting review`, `:27`) are computed from whatever loaded — real once loaded, zero on a fresh browser.
- Honest banner at `:28`: *"Reports separate user-provided facts, hypotheses, unknowns, retrieved history, code locations, and actual test outcomes. Human review remains in control."*

#### `MetricsPage` — `frontend/src/pages/MetricsPage.tsx`
- **API:** `GET {BASE_URL}/metrics` (`:32`; `services/investigations.ts:66-67`) — **REAL**, server-aggregated.
- **MOCKED:** none. Explicit honesty note at `:77`:
  > *"Counts appear here once real investigations run. Nothing is pre-seeded or extrapolated in this view."*
- Empty state when `metrics.total === 0` (`:72-85`).

#### `SettingsPage` — `frontend/src/pages/SettingsPage.tsx`
- **API calls: ZERO.** 241 lines, five tabs, **all content is hardcoded literals**.
  - API key presence flags — `:82-86`:
    ```ts
    { label: 'OpenRouter API Key', env: 'OPENROUTER_API_KEY', set: true },
    { label: 'GitHub Token', env: 'GITHUB_TOKEN', set: true },
    { label: 'Jira API Token', env: 'JIRA_API_TOKEN', set: true },
    { label: 'Confluence Token', env: 'CONFLUENCE_API_TOKEN', set: false },
    ```
    → the UI renders **"Set"** for OpenRouter/GitHub/Jira *regardless of the actual environment*.
  - Security claims — `:146-154`: `'Authentication'` → *"Not configured"*; `'Prompt injection protection'` → *"Active (backend)"*; `'Sandbox isolation'` → *"Active (Docker)"*.
  - Advanced — `:168-179`: `'LLM Provider'` → `OpenRouter`, `'Embedding Model'` → `BGE-M3`, `'Vector Store'` → `pgvector`, `'Policy Version'` → `v1`.
    - **These contradict the actual demo runtime**: `backend/app/core/config.py:35` default `llm_provider = "heuristic"`; `.env.example:50` `EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2` (not BGE-M3); `.env.example:64` `RRF_K=60` and `docker-compose.yml:80` `EMBEDDING_MODEL` default is MiniLM, not BGE-M3; the demo DB is SQLite/memory, not pgvector.
  - Toggles are `useState`-only (`:27-45,49-51,113-118`) and the "Save Changes" button (`:232-235`) has **no handler**.
  - Only the API Base URL row is real (`:54-61`, reads `import.meta.env.VITE_API_BASE_URL`).
  - The page admits at `:143`: *"Authentication is managed by the backend. This frontend does not implement login or session management in the demo."*

#### `NotFound` — `frontend/src/routes.tsx:15-30`
- Static empty state, no data.

### 2.3 Orphaned / unreachable page components

Two page components exist but are **not routed** (routes 10–12 redirect instead):

| Component | File | Reachable? |
|---|---|---|
| `IntegrationsPage` | `frontend/src/pages/IntegrationsPage.tsx` (4 475 B) | **No** — `/integrations` → `<Navigate to="/investigations">` (`routes.tsx:47`). Its 6-card static catalogue (`IntegrationsPage.tsx:11-54`) and disabled *Connect (unavailable)* button (`:86-94`) are **dead code**. |
| `TestVerificationPage` | `frontend/src/pages/TestVerificationPage.tsx` (1 902 B) | **No** — `/test-verification` → redirect (`routes.tsx:46`). |

Unreferenced components (grep of `frontend/src` shows no importer):
- `frontend/src/components/Layout.tsx` (10 159 B) — the old dark-theme shell. **No importer.**
- `frontend/src/components/EvidenceCard.tsx` (3 289 B) — **no importer** (only self-references). The report renders history matches inline instead.
- `frontend/src/components/bauhaus/*` (`BrutalButton.tsx`, `EmptyState.tsx`, `ErrorPanel.tsx`) — the legacy `bauhaus/` set; only `bauhaus/ErrorPanel.tsx` imports `bauhaus/BrutalButton.tsx`. The live app uses `components/light/Panels.tsx` instead.
- `frontend/src/components/Spinner.tsx` — imported by `SubmitBugPage.tsx:7` only.
- `frontend/src/components/ErrorBanner.tsx` — imported by `SubmitBugPage.tsx:6` only.
- `frontend/src/components/SyntheticTag.tsx` — imported by `EvidenceCard.tsx:3` only ⇒ effectively dead (the report uses its own inline `SYNTHETIC SEED` / `LIVE RECORD` chips at `ReportPage.tsx:720-729`).

### 2.4 What the reviewer would see if the backend returned nothing

| Screen | Fake data shown |
|---|---|
| `/repositories` | **1 fake repo card** — *"BugLens demo corpus (demo)"*, path `sample_repo`, tagged `Synthetic` (`repoStore.ts:32-46`, `RepoCard.tsx:27-31`). Zero server data. |
| `/investigations` | Empty ("No tracked reports yet") — even with a full DB. |
| `/reports` | Empty ("No reports available"). |
| `/metrics` | Empty state ("No investigations yet") — **correctly** not fabricated (`MetricsPage.tsx:72-85`). |
| `/settings` | **Entirely fake**: 3 keys shown "Set", "OpenRouter", "BGE-M3", "pgvector", "v1", "Active (Docker)" — regardless of backend state. |
| `/submit` | "Load sample data" fills a `shop/` bug (not `sample_repo`). |
| `/investigations/:id` | Real (or an honest error panel). |
| `/investigations/:id/report` | Real; empty states for every section. |

---

## 3. API CLIENT & CONTRACT CONFORMANCE

### 3.1 The client

`frontend/src/services/apiClient.ts`
- `BASE_URL` = `import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'` (`:1-2`).
- `MOCK_DELAY_MS` = `import.meta.env.VITE_MOCK_DELAY_MS ?? '1500'` (`:4`).
- `VITE_MOCKED === 'true'` ⇒ **adds a latency delay only** (`:43-46`). It does **not** substitute data. `frontend/.env` (local, git-ignored) sets `VITE_MOCKED=false`.
- Error envelope parsing: `isErrorEnvelope` (`:33-40`) → `ApiError(code, message, status, details)` (`:11-23`, `:74-79`). Matches the backend envelope `shared/api_contracts/models.py:398-405` and `backend/app/main.py:19-35`.
- Network failure ⇒ `ApiError('NETWORK_ERROR', 'Could not reach the server', 0)` (`:58-60`).

### 3.2 Endpoint map — frontend vs backend

Backend routers: `backend/app/main.py:52-53` mounts all routers under `settings.api_v1_prefix` (default `/api/v1`, `backend/app/core/config.py:24`).

| Frontend function | File:line | Method + path | Backend route | Verdict |
|---|---|---|---|---|
| `createInvestigation` | `services/investigations.ts:54-58` | `POST /investigations` | `backend/app/api/v1/investigations.py:21-33` | ✅ match |
| `getInvestigation` | `:60-61` | `GET /investigations/{id}` | `investigations.py:36-45` | ✅ match |
| `getReport` | `:63-64` | `GET /investigations/{id}/report` | `investigations.py:48-57` | ✅ match |
| `getMetrics` | `:66-67` | `GET /metrics` | `backend/app/api/v1/metrics.py:15-20` | ✅ match |
| `getGraphifyMeta` | `:69-70` | `GET /investigations/{id}/graphify/meta` | `investigations.py:60-72` | ✅ match |
| `getGraphifyUrl` | `:72-74` | `GET /investigations/{id}/graphify` (iframe src) | `investigations.py:75-85` (`FileResponse`, `text/html`) | ✅ match |
| `getGraphifyReport` | `:76-81` | `GET /investigations/{id}/graphify/report` | `investigations.py:88-113` (`PlainTextResponse`, `text/markdown`) | ✅ match |
| `getHealth` | `:38-40` | `GET /health` | `backend/app/api/v1/health.py:24-36` | ⚠️ declared but **never called** anywhere in `frontend/src` (grep: only its own definition). `services/README.md:8` proposes a separate `health.ts` that **does not exist**. |
| — | — | `POST /search` | `backend/app/api/v1/search.py:17-19` | ⚠️ **backend capability unused by the frontend** — no `/search` call anywhere in `frontend/src`. |
| — | — | `POST /webhooks/jira`, `POST /webhooks/github` | `backend/app/api/v1/webhooks.py` | n/a (server-to-server) |

### 3.3 Type-level mismatches

| # | Frontend | Backend | Issue |
|---|---|---|---|
| M1 | `InvestigationCreateRequest` — `types/investigation.ts:3-12` has 8 fields, **no `sources`** | `shared/api_contracts/models.py:60-89` also has `sources: list[SourceType] \| None` (`:70`) | Frontend type is a **subset** — it cannot send the `sources` restriction. Not a runtime break; a capability gap. |
| M2 | `RetrievalDiagnostics` — `types/report.ts:55-64` omits `returned` and `ok` | `models.py:255-271` defines `returned: int = 0` and `ok: bool = True` | TS type is **not a faithful mirror**. Unused by the UI ⇒ no runtime break. |
| M3 | `HistoryMatch` — `types/report.ts:15-24` omits `external_id, space, component, section, root_cause, resolution, source_modified_at, rerank_score` | `models.py:143-169` defines all of these | TS type is a **subset**. `rerank_score` in particular is the "only set when a reranker ran" field the backend docstring calls out (`models.py:146-150`) — the frontend cannot show it. |
| M4 | `getHealth()` return type: `status: 'ok' \| 'degraded' \| 'down'` (`services/investigations.ts:38`) | `HealthResponse.status: str = "ok"` (`models.py:372`); the handler only ever emits `"ok"` or `"down"` (`health.py:30`) | Frontend allows a `'degraded'` value the backend **never** sends. Dead union member. |
| M5 | `TestOutcome` — `types/enums.ts:19`: `'PASSED' \| 'FAILED' \| 'NOT_RUN' \| 'INCONCLUSIVE'` | `shared/enums/status.py` — same 4 values | ✅ match. But `services/reportAggregation.ts:12` adds a 5th raw value `'NOT RUN'` (with a space) that the backend enum does not define. |
| M6 | `StepStatus` — `types/enums.ts:17`: `PENDING\|RUNNING\|DONE\|FAILED\|SKIPPED` | identical | ✅ match |
| M7 | `VerificationStatus` — `types/enums.ts:21`: `VERIFIED\|NOT_VERIFIED\|NEEDS_REVIEW` | identical | ✅ match |
| M8 | `ReviewDecision` — `types/enums.ts:23`: `PENDING\|APPROVED\|REJECTED\|CHANGES_REQUESTED` | identical | ✅ match |
| M9 | `HypothesisStatus` — `types/enums.ts:27`: `PROPOSED\|SUPPORTED\|CONTRADICTED\|UNKNOWN` | identical | ✅ match |
| M10 | `SourceType` — `types/enums.ts:1-7`: `MANUAL\|JIRA\|GITHUB_ISSUE\|GITHUB_PR\|CONFLUENCE\|RCA` | identical | ✅ match |
| M11 | `GraphifyMetaResponse` — `types/investigation.ts:57-69` | `models.py:331-357` | ✅ **exact** match (all 10 fields, same nullability) |
| M12 | `MetricsResponse` — `types/investigation.ts:48-54` | `models.py:378-385` | ✅ exact match |
| M13 | `ReportResponse` — `types/report.ts:76-94` | `models.py:306-323` | ✅ field-for-field match (`retrieval` nullable-optional on both sides) |
| M14 | `InvestigationStatusResponse` / `InvestigationSummary` / `InvestigationStep` — `types/investigation.ts:14-45` | `models.py:97-135` | ✅ exact match, incl. the `key` and `summary` fields (`models.py:110-111`) |

**No field the frontend reads is absent from the backend, and no path/method mismatch was found.** The divergences are all *backend → frontend* supersets (M1–M3), i.e. unused capability rather than breakage.

### 3.4 One documentation gap in the API contract

`docs/api/API_CONTRACTS.md` documents `GET .../graphify/meta` (§8c, `:482`) and `GET .../graphify/report` (§8d, `:539`) but **has no section for `GET /api/v1/investigations/{id}/graphify`** — the HTML endpoint the frontend actually iframes (`services/investigations.ts:72-74`). Grep for `/graphify` in that file returns only lines 482 and 539. The endpoint exists (`backend/app/api/v1/investigations.py:75-85`) but is undocumented in `docs/api/API_CONTRACTS.md`, which `AGENTS.md` requires to change with any endpoint.

---

## 4. DEMO FLOW — exact reviewer journey

Shell: `AppShell` (`frontend/src/components/light/AppShell.tsx`) with a persistent left `Sidebar` (`components/light/Sidebar.tsx:7-13`, five entries: **Repositories / Investigation Canvas / Evidence Reports / Metrics / Settings**) and a top bar with a global search and a `+ Triage Bug` button (`AppShell.tsx:113-118`). Footer: *"BugLens demo build"* / *"© 2025 BugLens Inc."* (`AppShell.tsx:126-127`).

### Step 0 — landing
`/` → redirect to `/repositories` (`routes.tsx:36`).

### Step 1 — Repositories (the "home" screen)
`/repositories` → `RepositoriesPage`.
- **Renders:** a grid of repo cards. On a fresh browser this is exactly **one** card: *"BugLens demo corpus (demo)"*, path `sample_repo`, language `Python`, badge `Synthetic` (`repoStore.ts:32-46`, `RepoCard.tsx:19-31`), plus the caption *"Catalogue only — paths are never sent to the backend."* (`RepoCard.tsx:60-63`).
- Header counter: *"1 Active Unit"* (`RepositoriesPage.tsx:46-51`).
- **Data rendered by:** `window.localStorage['buglens.repos.v1']` only. **No backend data.**
- Reviewer can click `+ New Repository` → Radix dialog (`components/repos/NewRepoDialog.tsx`) → creates another **local** entry (`repoStore.ts:94-116`).

### Step 2 — Submit
`/submit` → `SubmitBugPage`.
- **Fastest demo path:** click **"Load sample data"** (`SubmitBugPage.tsx:196-199`) → the form is filled with the `shop/` coupon/discount bug (`:31-42`) → click **"Start Investigation"** (`:330-347`).
- **Data rendered by:** user input only, then the backend response `InvestigationSummary`.
- On success: `rememberInvestigation(summary, title)` writes to `localStorage['buglens.recent-investigations']` (`services/investigations.ts:17-25`) and the app navigates to `/investigations/{id}` (`SubmitBugPage.tsx:162-163`).

### Step 3 — Investigation Canvas (the 7-stage pipeline)
`/investigations/{id}` → `InvestigationPage`.
- **Renders:** header (breadcrumbs, `StatusPill` for `status` and `verification_status`, elapsed timer, refresh, **disabled** Pause, "View Report" button) (`InvestigationPage.tsx:346-387`); a progress bar `doneSteps / totalSteps` (`:403-421`); the **7-stage vertical pipeline** (`components/process/StageProcessView.tsx:19-63`) driven by `services/stageMapping.ts:86-180`; and a right-hand **stage inspector** (`InvestigationPage.tsx:80-190`) showing Started / Finished / Duration / Evidence / Evidence total, plus a deterministic "Step timeline" (`services/reportAggregation.ts:88-108`).
- **Data rendered by:** `GET /investigations/{id}` (polled every 1.5 s) + `GET /investigations/{id}/report` (once terminal) + `GET /investigations/{id}/graphify/meta` + a `GET /investigations/{id}/graphify` probe. **All real.**
- Each stage's own line is the backend's `step.summary` — `stageMapping.ts:80`: `detail: step.summary ?? step.error ?? fallbackDetail`. The backend writes those in `backend/app/services/investigation_service.py:330-389` (e.g. `_retrieve_summary`, `_localize_summary`, `_plan_summary`, `_graph_summary`, `_tests_summary`, `_report_summary`).
- Clicking the **Code Graph** stage when DONE deep-links to the report anchor: `→ /investigations/{id}/report#repository-graph` (`InvestigationPage.tsx:179-183`).

### Step 4 — Evidence Report
`/investigations/{id}/report` → `ReportPage` (789 lines).
Sections, top to bottom:
1. **Hero** — commit SHA (click-to-copy), *"REPORT GENERATED &lt;timestamp&gt;"*, deterministic test-outcome chip (`:364-402`).
2. **Root-Cause Hypotheses** (left col, 7/12) — with the **reasoning-source badge** (`:408-446`).
3. **Test Runs** (right col, 5/12) — real `command`, `exit:`, `duration_ms`, passed/failed/skipped counts, collapsible stdout/stderr, 400-line cap with *"…N lines truncated"* (`:82-153`, `:455-464`).
4. **Limitations & Caveats** — always rendered, red panel (`:467-481`).
5. **Flagged Source Locations** — full-width table (Path / Symbol / Lines / Reason / Copy path:line) (`:486-540`).
6. **Verified Facts** ⟷ **Remaining Unknowns** — side-by-side, full width (`:543-588`).
7. **Interactive Code Topology** — full width; the real Graphify page in an iframe + "Open in new tab" + "Fullscreen" (`:592-643`, `:674-698`).
8. **Graphify Report** — Graphify-Labs' own `GRAPH_REPORT.md` verbatim in a `<pre>` (`:646-670`).
9. **Historical Evidence Correlated** — full width, `SYNTHETIC SEED` / `LIVE RECORD` tags, relevance score, snippet, affected files (`:703-758`).
10. **LLM Telemetry (real calls)** — only rendered when `report.llm_calls.length > 0` (`:761-781`).

### Step 5 — Evidence Reports (list)
`/reports` → `ReportsPage`. Cards for each localStorage-known report that the backend can still serve. **Real report data; browser-local set.**

### Step 6 — Metrics
`/metrics` → `MetricsPage`. **Fully real** — `GET /metrics` (`MetricsPage.tsx:32`). Shows Total investigations / Avg run duration / Test runs recorded, plus per-status and per-outcome breakdowns (`:89-139`).

### Step 7 — Settings
`/settings` → `SettingsPage`. **All fake** (see §2.2).

### Where the code topology / graphify view lives
Only in the **report page**, as an iframe — see §9. There is no standalone graph route (`/graph` redirects, `routes.tsx:45`).

---

## 5. TESTING EVIDENCE (prior recorded runs — NOT re-run by me)

> **The two files below are recorded output captured previously. I did not execute `npm test`, `npm run build`, `npm install`, or any Playwright command.**

### 5.1 `frontend/vitest-output.txt` (17 886 B) — recorded Vitest run

Header: `RUN v2.1.9 D:/BugLens/frontend`. Footer:
```
 Test Files  15 passed (15)
      Tests  56 passed (56)
   Start at  15:57:10
   Duration  3.34s (transform 1.67s, setup 3.43s, collect 8.11s, tests 3.24s, environment 17.63s, prepare 5.60s)
```

Per-file results exactly as recorded (ANSI stripped):

| Recorded file | Tests | Time |
|---|---|---|
| `src/tests/repoStore.test.ts` | 6 passed | 8 ms |
| `src/tests/apiClient.test.ts` | 4 passed | 9 ms |
| `src/tests/stageMapping.test.ts` | 5 passed | 6 ms |
| `src/tests/light-canvas.test.tsx` | 4 passed | 187 ms |
| `src/tests/GraphView.test.tsx` | 3 passed | 194 ms |
| `src/tests/light.test.tsx` | 4 passed | 210 ms |
| `src/tests/light-report.test.tsx` | 4 passed | 213 ms |
| `src/tests/SubmitBugBauhaus.test.tsx` | 1 passed | 185 ms |
| `src/tests/ReportPage.test.tsx` | 5 passed | 303 ms |
| `src/tests/NewRepoDialog.test.tsx` | 2 passed | 335 ms |
| `src/tests/RepositoriesPage.test.tsx` | 3 passed | 261 ms |
| `src/tests/SubmitBugPage.test.tsx` | 3 passed | 361 ms |
| `src/tests/light-submit.test.tsx` | 3 passed | 365 ms |
| `src/tests/light-cutoff.test.tsx` | 3 passed | 68 ms |
| `src/tests/light-repos.test.tsx` | 6 passed | 535 ms |

Recorded stderr is **only** React Router v7 future-flag warnings (e.g. *"React Router will begin wrapping state updates in `React.startTransition` in v7"*) — no test failures.

**⚠️ The recorded run does not match the current tree:**
- It lists `src/tests/light-canvas.test.tsx` (4 tests) — **that file does not exist** in `frontend/src/tests/` today.
- It does **not** list `src/tests/MetricsPage.test.tsx` or `src/tests/reportAggregation.test.ts` — **both exist** in the current tree (2 034 B and 1 923 B).
- ⇒ The recorded evidence is from an **earlier or later commit** than the working tree. Treat "56 passed" as **historical**, not as a statement about the current source.

Current tree inventory (`frontend/src/tests/`, 16 test files + `setup.ts`):

| File | Asserts (test names, verbatim) |
|---|---|
| `apiClient.test.ts` | *parses JSON on success* (`:13`) · *maps the error envelope to ApiError with code and details* (`:23`) · *maps network failure to NETWORK_ERROR* (`:47`) · *maps a non-envelope error body to INTERNAL_ERROR* (`:59`) |
| `GraphView.test.tsx` | *renders iframe only after a successful html probe, least-privilege sandbox* (`:27`) · *shows unavailable state for json error bodies and never assigns the url* (`:38`) · *retry re-probes after failure* (`:47`) · *states who renders the page and what it needs* (`:60`) |
| `light-cutoff.test.tsx` | *Metrics renders the real empty state (no fabricated telemetry copy)* (`:25`) · *Settings renders without making API calls* (`:29`) · *NotFound renders a friendly empty state* (`:33`) |
| `light-report.test.tsx` | *renders light hero with real bug title and honest empty states* (`:26`) · *409 shows report-not-ready with auto-retry; 404 shows unknown investigation* (`:42`) · *renders iframe only after successful html probe with least-privilege sandbox* (`:58`) · *json error body shows honest unavailable state, never enters iframe* (`:66`) |
| `light-repos.test.tsx` | 6 tests (`:15,23,35,41,50,58`) incl. *renders only localStorage fields; zero fabricated operational data*, *labels synthetic seeds and shows catalogue-only copy*, *creates a repository and persists it across reload* |
| `light-submit.test.tsx` | *renders light Bauhaus form…* (`:15`) · *shows required-field errors on empty submit and does not call the API* (`:23`) · *validates jira key, repo url and commit sha patterns* (`:33`) |
| `light.test.tsx` | *yellow CTA carries brutal shadow and press-down classes* (`:10`) · *StatusPill renders exact status text for pipeline states* (`:17`) · *MaterialIcon renders ligature text in a fixed box* (`:25`) · *Sidebar shows the five Stitch nav entries with active state* (`:31`) · *Sidebar collapses to an icon rail, hides labels, and persists the choice* (`:43`) |
| `MetricsPage.test.tsx` | *renders real counts from the metrics endpoint* (`:37`) · *shows an honest empty state when nothing has run yet* (`:47`) · *formats a duration under a minute in seconds* (`:61`) |
| `NewRepoDialog.test.tsx` | *shows validation errors for empty submit and does not create* (`:6`) · *calls onCreate with trimmed values for valid input* (`:15`) |
| `reportAggregation.test.ts` | *labels a successful LLM plan with the model that produced it* (`:18`) · *labels a fallback with the reason, so a template is never shown as reasoning* (`:27`) · *handles the no-telemetry case for records created before provenance existed* (`:40`) · *reports a rate limit distinctly from an upstream failure* (`:45`) |
| `ReportPage.test.tsx` | 9 tests (`:81,94,118,141,151,179,190,201,214,228`) incl. *names the model that produced the hypotheses* (`:94`), *says the hypotheses are the template when the model call was discarded* (`:118`), *says no LLM call was recorded when the report has none* (`:141`), *always shows limitations* (`:201`), *shows report-not-ready with auto-retry on 409* (`:228`) |
| `RepositoriesPage.test.tsx` | *renders only localStorage fields and no fabricated indexing content* (`:15`) · *shows synthetic tags and catalogue-only copy* (`:26`) · *search filters by name or path* (`:32`) |
| `repoStore.test.ts` | *seeds exactly one clearly-labelled synthetic demo entry when empty* (`:9`) · *does not overwrite existing data on second load* (`:16`) · *survives corrupt JSON with empty state* (`:21`) · *validates required name and path and field limits* (`:26`) · *persists created repos non-synthetic and round-trips* (`:33`) · *saveRepos persists and loadRepos reads back* (`:40`) |
| `stageMapping.test.ts` | 8 tests (`:27,46,64,70,85,99,128,138`) incl. *maps all heuristic planner phrasing variants without index fallback*, *leaves unknown steps visible instead of force-mapping*, *marks plan/tests/report/graph DONE only on real evidence*, *marks tests FAILED only on runner error, graph FAILED on limitation* |
| `SubmitBugBauhaus.test.tsx` | *submit button carries the press-down interaction class* (`:7`) |
| `SubmitBugPage.test.tsx` | *blocks submit with required-field errors when empty* (`:39`) · *submits and navigates to the new investigation on success* (`:50`) · *shows an error banner when the API rejects the submit* (`:75`) |
| `setup.ts` | jsdom shims: `MockResizeObserver` (`:4-13`), `window.matchMedia` (`:15-24`) |

`frontend/tests/` contains **only** `README.md` (423 B) — no tests. The Vitest `include` glob (`vite.config.ts:22`) does not cover `frontend/tests/` anyway.

### 5.2 `frontend/playwright_output.txt` (23 572 B) — **not a Playwright run**

This file is a **Vitest failure log**. It contains **13 repetitions** of:

```
Error: Vitest failed to access its internal state.

One of the following is possible:
- "vitest" is imported directly without running "vitest" command
- "vitest" is imported inside "globalSetup" (to fix this, use "setupFiles" instead, because "globalSetup" runs in a different context)
- Otherwise, it might be a Vitest bug. Please report it to https://github.com/vitest-dev/vitest/issues

    at getWorkerState (D:\BugLens\frontend\node_modules\vitest\dist\chunks\utils.C8RiOc4B.js:8:11)
    at getCurrentEnvironment (D:\BugLens\frontend\node_modules\vitest\dist\chunks\utils.C8RiOc4B.js:22:17)
    at createExpect (D:\BugLens\frontend\node_modules\vitest\dist\chunks\vi.DgezovHB.js:521:20)
    at D:\BugLens\frontend\node_modules\vitest\dist\chunks\vi.DgezovHB.js:566:22
```

and terminates with:

```
Error: No tests found
```

**Consequences:**
- There is **zero recorded Playwright evidence** of any kind.
- `playwright` / `@playwright/test` are **not in `package.json`** and **not in `node_modules`**.
- There is **no `playwright.config.*`** anywhere in the repo (recursive search, excluding `node_modules`/`.venv`).
- There are **no `*.spec.ts` / `*.e2e.*` files** in `frontend/`; `tests/e2e_production_workflow.spec.ts` (planned in `docs/superpowers/plans/2026-10-16-buglens-production-e2e-workflow.md:127`) **does not exist**.

### 5.3 `frontend/test-results/`

Contains exactly one file: `frontend/test-results/.last-run.json` (45 B):
```json
{
  "status": "failed",
  "failedTests": []
}
```
This is the Playwright reporter's last-run marker. It records **`"status": "failed"`** with an **empty** `failedTests` array — i.e. a run that failed without recording individual test failures (consistent with a collection/config error rather than assertion failures). **`frontend/test-results/` is untracked and not git-ignored** (see §7).

### 5.4 Manual browser evidence (not a test suite)

`.playwright-mcp/` (untracked) holds **~40** `console-*.log` files and **~95** `page-*.yml` accessibility snapshots dated **2026-10-16 → 2026-10-18**. These are MCP-driven manual walkthrough artifacts, not automated assertions.

`artifacts/frontend-rebuild/` (untracked) holds 15 PNGs — `task1-overview.png`, `task1-repos.png`, `task1-settings.png`, `task1-shell-*.png`, `task2-created.png`, `task2-search.png`, `task3-network-error.png`, `task3-validation.png`, `task4-canvas.png`, `task4-inspector.png`, `task5-report.png`, plus `before/` (14 older PNGs including `metrics-notfound.png`, `report-unknown-id.png`, `investigation-unknown-id.png`).

Repo-root PNGs (all untracked): `audit-canvas.png` (119 104 B), `audit-investigations.png` (66 236 B), `audit-report.png` (519 683 B), `audit-repos-dialog.png` (87 759 B), `audit-repos.png` (69 753 B), `audit2-canvas-fit.png` (68 968 B), `audit2-metrics.png` (56 496 B), `audit2-report-counts.png` (514 426 B), `audit2-report-full.png` (532 536 B), `audit2-repositories.png` (51 016 B), `audit2-sidebar-collapsed.png` (39 941 B), `audit2-topology-fullscreen.png` (78 164 B), `final-report-page.png` (519 401 B), `report-1366x768.png` (657 771 B), `report-1920x1080.png` (692 352 B), `report-layout.png` (553 618 B).

---

## 6. RUN / DEPLOY SURFACE

### 6.1 Documented commands

**`RUN.md` §3 "Quick start" (three terminals):**
```powershell
# 3.1 database
docker compose up -d postgres          # RUN.md:44

# 3.2 backend
.venv\Scripts\python.exe -m pip install -e ".[db,dev]"          # RUN.md:54
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000   # RUN.md:55

# 3.3 frontend
cd frontend
npm install
npm run dev                           # RUN.md:70-72  → http://localhost:5173
```
Env file: `Copy-Item .env.example .env` (`RUN.md:28`).

**`RUN.md` §7 "Run the full stack with Docker":**
```powershell
docker compose build     # RUN.md:151
docker compose up        # RUN.md:152
```
Prod-style:
```powershell
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build          # RUN.md:171
docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm backend python scripts/load_seeds.py --no-embed   # RUN.md:172
docker compose -f docker-compose.yml -f docker-compose.prod.yml down                # RUN.md:173
```

**`README.md` §2:**
```bash
cp .env.example .env                                    # README.md:67
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build   # README.md:87
docker compose -f docker-compose.yml -f docker-compose.prod.yml ps              # README.md:99
docker compose -f docker-compose.yml -f docker-compose.prod.yml down            # README.md:125
```
and `README.md:141` `docker compose up -d --build` for the dev stack.

### 6.2 Ports and service URLs

`RUN.md:243-248`:

| Service | URL |
|---|---|
| Frontend (React dev) | http://localhost:5173 |
| Backend API | http://localhost:8000/api/v1 |
| Health probe | http://localhost:8000/api/v1/health |
| Swagger | http://localhost:8000/docs |

Compose port bindings:
- `postgres`: `${POSTGRES_PORT:-5432}:5432` (`docker-compose.yml:29`)
- `backend`: `${APP_PORT:-8000}:8000` (`docker-compose.yml:98`)
- `frontend` (dev): `5173:5173` (`docker-compose.yml:129`)
- `frontend` (prod): `${FRONTEND_PORT:-8080}:80` (`docker-compose.prod.yml:54-55`)

### 6.3 Required env vars

Backend (`.env.example`):
- `DATABASE_URL` (`:18`), `INVESTIGATION_REPOSITORY` (`:20`), `POSTGRES_*` (`:23-27`)
- `LLM_PROVIDER` (`:39`), `OPENROUTER_API_KEY` (`:40`), `OPENROUTER_MODEL` (`:41`)
- `SAMPLE_REPO_PATH` (`:85`) — **the single most important one for the demo**
- `BUGLENS_GRAPHIFY_DIR` (`:97`)
- `CORS_ALLOW_ORIGINS` (`:13`)
- `VITE_API_BASE_URL` (`:30`)

Frontend: only `VITE_API_BASE_URL` (root `.env.example:30`; `frontend/.env.example:1`). `frontend/.env` (local, git-ignored) additionally sets `VITE_MOCKED=false`.

### 6.4 Is `docker-compose.prod.yml` working?

It is a **valid override** and reads correctly:
- `backend`: `APP_ENV=production`, `DATABASE_URL` postgres, `INVESTIGATION_REPOSITORY: postgres`, `CORS_ALLOW_ORIGINS` default `http://localhost:8080,http://localhost:5173`, `SAMPLE_REPO_PATH: /app/sample_repo`, `BUGLENS_GRAPHIFY_DIR: /app/.buglens/graphify`, `PYTEST_ADDOPTS: "-p no:cacheprovider"` (`docker-compose.prod.yml:18-42`).
- `frontend`: builds `docker/frontend.prod.Dockerfile` with `VITE_API_BASE_URL: /api/v1` **baked at build time** (`:44-52`), `environment: []` (`:53`), port override `${FRONTEND_PORT:-8080}:80` (`:54-55`), nginx config bind-mounted (`:56-59`), healthcheck (`:60-65`).
- `docker/nginx-frontend.conf` proxies `/api/` → `http://backend:8000` with a 120 s read timeout, plus SPA fallback (`location / { try_files $uri $uri/ /index.html; }`).
- `docker/frontend.prod.Dockerfile` builds with `npm ci` (`:19`) — **see the lockfile-sync risk in §1.4**.
- `backend/tests/test_compose_config.py` pins this wiring as **static text assertions** (`:41-82`), including `assert "graphifyy" in DOCKERFILE` (`:67`) — and `docker/backend.Dockerfile:44` really does `pip install --no-cache-dir "graphifyy>=0.9.91,<0.10"`.

**Is the image actually built and running? UNVERIFIED** — I did not run Docker. `docs/IMPLEMENTATION_REPORT.md:221-223` records that at the time of that report the images *"could not be built in this environment because the Docker daemon (Docker Desktop) was not running"*, and `docs/IMPLEMENTATION_REPORT.md:263` repeats it. That report is dated **2026-10-14**; the compose files have changed since (commit `dd1bc94 fix(docker): run the stack on postgres with the sample repo mounted and graphify installed`). **No build verification exists for the current compose.**

### 6.5 What the prod stack actually runs

- **postgres**: `pgvector/pgvector:pg16` (`docker-compose.yml:21`), named volume `buglens_pgdata`, fresh volume auto-applies `database/schema.sql` via `/docker-entrypoint-initdb.d/00_schema.sql` (`:33`).
- **backend**: `docker/backend.Dockerfile`; runs `python scripts/migrate.py && uvicorn ... --workers 4` (`docker-compose.yml:116`); read-only bind mounts of `backend/ shared/ ai/ retrieval/ code_intelligence/ database/ scripts/` (`:100-108`) and **`./sample_repo:/app/sample_repo:ro`** (`:111`); `buglens_graphify` named volume for artifacts (`:113`).
- **frontend (prod)**: nginx serving the Vite build; `/api` same-origin proxied to the backend.
- **Graphify**: the real Graphify-Labs CLI is installed **inside the backend image** (`docker/backend.Dockerfile:44`), and artifacts land on the `buglens_graphify` named volume.
- **NOT in compose:** the test-execution sandbox container — explicitly stated at `docker-compose.yml:16-17`:
  > *"NOTE: the test sandbox is a separate, isolated container and is NOT part of these compose files (see code_intelligence/README.md)."*

### 6.6 What is missing for a cold `docker compose up` to work

| Gap | Evidence |
|---|---|
| **No seed data** — the stack ships schema only | `RUN.md:264`: *"The stack ships the **schema only** — no documents. Load a corpus: `docker compose run --rm backend python scripts/load_seeds.py`."* Without this, every report has `history_matches: []`. |
| **No `OPENROUTER_API_KEY`** ⇒ heuristic planner ⇒ hypotheses are template text | `.env.example:39-41`; `backend/app/core/config.py:34`; `RUN.md:267`. |
| **No `.env`** ⇒ `Settings()` falls back to `sqlite+aiosqlite:///./buglens_demo.db` + `investigation_repository="memory"` | `backend/app/core/config.py:27-30`; `.env` is git-ignored (`.gitignore:8`). The compose files override both to postgres, so Docker is safe; a **laptop `uvicorn`** run without `.env` silently runs in-memory and loses investigations on restart. |
| **`SAMPLE_REPO_PATH` must be set** or the graph stage is SKIPPED and tests are skipped | `backend/app/services/investigation_service.py:564-566` (`raise ValueError("SAMPLE_REPO_PATH is not set")`), `:377-378` (*"Test execution was skipped because SAMPLE_REPO_PATH is unset or unavailable."*) |
| **`npm ci` may fail** on the `package.json` ↔ lockfile mismatch | §1.4; `docker/frontend.Dockerfile:17`, `docker/frontend.prod.Dockerfile:19` |
| **The Graphify-Labs page needs internet** (loads its layout engine from unpkg.com) | `frontend/src/components/GraphView.tsx:16-17`; `frontend/src/pages/ReportPage.tsx:611` |
| **No CI** | `D:\BugLens\.github` does not exist |
| **Docker images not verified as built** in any recorded artifact | `docs/IMPLEMENTATION_REPORT.md:221-223, 263` (2026-10-14) |
| `RUN.md:99` documents `--seed data/processed/issues.csv`, but `data/processed/` **does not exist** | `RUN.md:99` vs `D:\BugLens\data` contents (`duplicate_pairs.yaml`, `README.md`, `sample_app.log`) |

### 6.7 CI

> **NO CI — not verified in CI.**

`Test-Path D:\BugLens\.github` → `False`. There is no `.github/` directory, no workflow file, no lint/type/test gate anywhere in the repo. `CONTRIBUTING.md:107-116` describes expectations, not automation. `docs/DEMO_REMAINING_WORK_PLAN.md:76` lists *"DB-backed tests in CI (Postgres)"* as **remaining** work with blocker *"CI setup"*.

---

## 7. SEEDED / DEMO DATA

### 7.1 Seed corpus on disk

`database/seeds/`:
| File | Size |
|---|---|
| `database/seeds/seed_documents.json` | 3 645 B |
| `database/seeds/seed_documents_full.json` | 324 608 B |
| `database/seeds/seed_minimal.csv` | 113 535 B |
| `database/seeds/001_example_synthetic_rca.sql` | 1 190 B |
| `database/seeds/README.md` | 1 592 B |

`scripts/load_seeds.py` — default seed is `database/seeds/seed_documents.json` (`:26`); idempotent; `--no-embed`, `--limit`, `--reembed`, `--json`, `--chunks` flags (`:31-55`); exits non-zero on failure (`:78`).

**Content of the default corpus** (`database/seeds/seed_documents.json:1-45`): synthetic records for a **"shop" domain** — `PAY-108 coupon and discount ordering` (`RCA`), `GH-221 Checkout crashes when an item price is missing` (`GITHUB_ISSUE`), `CHECKOUT-57 Incorrect tax rounding for multi-item orders` (`JIRA`), `INV-409 intermittent timeout in inventory lookup` (`RCA`), `PRICING-RULES Pricing and promotion application rules` (`CONFLUENCE`). Every one has `"synthetic": true` and `"affected_files": ["shop/pricing.py"]`, `["shop/cart.py","shop/models.py"]`, `["shop/tax.py"]`, `["shop/inventory.py"]`.

### 7.2 ⚠️ Seed corpus and sample repo describe different systems

`sample_repo/` contains:
```
sample_repo/src/tinyroute/{app,blueprints,config,context,errors,handlers,responses,routing,views}.py
sample_repo/tests/{test_blueprints,test_config,test_context,test_errors,test_requests,test_routing,test_unaffected,test_views}.py
sample_repo/{README.md,DESIGN_PLAN.md,IMPL_LOG.md,pyproject.toml}
sample_repo/reports/{evidence_report.schema.json,sample_evidence_report.json}
```
There is **no `shop/` directory anywhere in `sample_repo/`**. The seed history matches therefore point at `shop/pricing.py` etc., which do not exist in the analysed repository — i.e. the "historical evidence" a reviewer sees is about a *different codebase* than the "flagged source locations" they will see (`src/tinyroute/…`). This is not fabrication (the data is real, from the DB) but it is **incoherent for the demo narrative**.

The backend's test command is hardcoded to `pytest tests/test_blueprints.py -q` (`backend/app/services/investigation_service.py:370`) — which matches `sample_repo/tests/test_blueprints.py` (1 233 B). So the *test* half of the demo is coherent with `sample_repo`; the *retrieval* half is not.

### 7.3 `.buglens/` — locally generated Graphify artifacts

`D:\BugLens\.buglens\graphify\` contains **1 354 per-investigation directories** (2 169 files, **16 529 692 B ≈ 15.8 MB**), each named after an investigation UUID and containing some subset of `graphify.html`, `graph.html`, `graph.json`, `graphify-source.json`, `GRAPH_REPORT.md`, and (for the real-CLI runs) a `graphify-out/` tree with `manifest.json`, `.graphify_analysis.json` and an AST cache.

Representative sizes: `graphify.html` files range from **372 B** (a stub/empty page) to **61 KB+**; e.g. `dce61b09-…/graphify.html` 9 494 B, `02b78f71-…/graphify.html` 27 329 B, `02483e06-…/graphify.html` 393 B.

Root: `backend/app/services/investigation_service.py:52` — `_GRAPH_ROOT = Path(os.getenv("BUGLENS_GRAPHIFY_DIR", ".buglens/graphify")).resolve()`. Docker maps this to the named volume `buglens_graphify` (`docker-compose.yml:75,113`).

> **`.buglens/` is NOT in `.gitignore`** — it is untracked and would be committed by `git add -A`. It is machine-local state from 1 354 prior demo runs, **not** reproducible from a clean checkout.

### 7.4 What a fresh investigator sees

| Layer | Fresh-checkout state |
|---|---|
| Browser localStorage | empty → Repositories shows the 1 seeded synthetic card; Investigations/Reports show empty states |
| Backend DB | **schema only** until `scripts/load_seeds.py` runs → `history_matches: []`, "No similar historical reports found." |
| `.buglens/graphify/` | empty → graph stage SKIPPED on first request until the backend generates it (needs `SAMPLE_REPO_PATH` + network for the real CLI) |
| `sample_repo/.pytest_cache/` | present locally (untracked, git-ignored via `.gitignore` `sample_repo/.pytest_cache/`) — evidence of local pytest runs |

### 7.5 Reproducibility verdict

**NOT reproducible from a clean checkout without following RUN.md.** Required manual steps and the resulting degradation:

| Step | If skipped |
|---|---|
| `cp .env.example .env` | backend silently uses SQLite + **in-memory** repository (`config.py:27-30`); investigations vanish on restart |
| `docker compose up -d postgres` + `scripts/migrate.py` | DB unreachable → `GET /api/v1/health` returns **503** (`health.py:34-35`) |
| `scripts/load_seeds.py` | zero historical evidence in every report |
| `LLM_PROVIDER=openrouter` + key | hypotheses are the deterministic template; the report says so (`reportAggregation.ts:141-146`) |
| `SAMPLE_REPO_PATH` set | **tests skipped** and **graph stage SKIPPED** (`investigation_service.py:377-378`, `:564-566`) |
| internet access | the real Graphify-Labs page renders blank (it loads its layout engine from unpkg.com — `GraphView.tsx:16-17`) |

**Additional local-state dependencies (not in git):**
- The **root `.env`** is git-ignored (`.gitignore:8`) and locally contains `INVESTIGATION_REPOSITORY=memory`, `DATABASE_URL=sqlite:///./buglens_demo.db`, `SAMPLE_REPO_PATH=D:/BugLens/sample_repo/` (absolute Windows path with trailing slash) and `CORS_ALLOW_ORIGINS=…,http://localhost:65529` (a Playwright-MCP port). None of this is in `.env.example`.
- The **frontend `.env`** is git-ignored and locally sets `VITE_MOCKED=false` + `VITE_API_BASE_URL=http://localhost:8000/api/v1`.
- **No `buglens_demo.db` exists** at the repo root (searched `*.db`, `*.sqlite*`) → the memory/SQLite mode has no persisted state either.

### 7.6 Untracked files at the repo root (`git status --porcelain`)

Complete list (39 entries), classified:

**Demo artifacts / screenshots (should be git-ignored or moved to `docs/`):**
- `audit-canvas.png`, `audit-investigations.png`, `audit-report.png`, `audit-repos-dialog.png`, `audit-repos.png`, `audit2-canvas-fit.png`, `audit2-metrics.png`, `audit2-report-counts.png`, `audit2-report-full.png`, `audit2-repositories.png`, `audit2-sidebar-collapsed.png`, `audit2-topology-fullscreen.png`, `final-report-page.png`, `report-1366x768.png`, `report-1920x1080.png`, `report-layout.png` (16 PNGs, 39 KB–692 KB)
- `artifacts/` — 15 PNGs of the frontend rebuild (incl. `before/` with 14 older shots)
- `.playwright-mcp/` — ~40 console logs + ~95 page YAML snapshots (2026-10-16 → 2026-10-18)
- `.buglens/` — 1 354 Graphify artifact dirs, 15.8 MB
- `frontend/vitest-output.txt`, `frontend/playwright_output.txt`, `frontend/test-results/` — recorded test output

**Design/source material:**
- `frontend/design/stitch_buglens_ai_dashboard_prototype (2).zip` + `frontend/design/stitch_buglens_ai_dashboard_prototype/` (5 screens × `code.html` + `screen.png`, plus `bauhaus/DESIGN.md`)

**Docs / plans (should probably be committed):**
- `Demo_Last_stretch.md` (11 332 B), `docs/MASTER.md` (66 352 B), `docs/TECHNICAL_ARCHITECTURE.md` (27 247 B)

**Scratch files (should be deleted):**
- `move_hist.py` (1 503 B), `review_out.txt` (0 B)

**Also untracked but *ignored*** (so they don't appear in `git status`): `.env`, `frontend/.env`, `AGENTS.md`, `MEMBER4_DEV_LOG.md`, `oracle_reference/`, `verify_state.py`, `frontend/dist/`, `node_modules/`, `.venv/`, `buglens.egg-info/`, `BUglense/`, `buglens_bug_corpus/`, `data/` partial, `.pytest_cache/`, `.ruff_cache/`, `sample_repo/.pytest_cache/`.

> **Bottom line:** the demo's *committed* state is reproducible; the demo's *current on-disk* state is not. The reviewer-facing artefacts (screenshots, MCP snapshots, graphify artifacts, test logs) live only in untracked local files.

---

## 8. REPORT & EVIDENCE PRESENTATION

### 8.1 Evidence vs hypothesis vs unknown — the labelling code

Three distinct, separately-titled sections, all driven by real API fields:

| Concept | Section header | Source field | Code |
|---|---|---|---|
| **Verified fact** | `Verified Facts ({n})` | `report.facts[]` | `ReportPage.tsx:543-565` — green `CheckCheck` icon (`:559`), each fact in a bordered mono block (`:557-562`) |
| **Hypothesis** | `Root-Cause Hypotheses` | `report.hypotheses[]` | `ReportPage.tsx:408-446`; per-hypothesis status chip from `hypothesisStatusColors` (`:25-30`) + confidence bar (`:55-63`) |
| **Unknown** | `Remaining Unknowns ({n})` | `report.unknowns[]` | `ReportPage.tsx:566-588` — amber `HelpCircle` icon (`:581`) |
| **Evidence (history)** | `Historical Evidence Correlated` | `report.history_matches[]` | `ReportPage.tsx:703-758` — `SYNTHETIC SEED` (`:720-724`) / `LIVE RECORD` (`:725-729`) provenance tags |
| **Evidence (code)** | `Flagged Source Locations` | `report.code_locations[]` | `ReportPage.tsx:486-540` — `{n} FAULT LINES DETECTED` chip (`:492-494`) |
| **Evidence (tests)** | `Test Runs` | `report.test_runs[]` | `ReportPage.tsx:455-464`; real `command` / `exit:` / counts / stdout / stderr |
| **Caveats** | `Limitations & Caveats` | `report.limitations[]` | `ReportPage.tsx:467-481` — **always rendered** (red panel), with a named empty state *"No limitations reported."* (`:471`) |

Empty states are honest, not blank: *"No hypotheses were generated."* (`:438`), *"No confirmed facts."* (`:554`), *"No open questions."* (`:576`), *"No tests were run."* (`:458`), *"No code locations identified for this investigation."* (`:511`), *"No similar historical reports found."* (`:714`).

### 8.2 Does it show which reasoning source was used? — **YES**

`frontend/src/services/reportAggregation.ts:137-176` — `describeReasoningSource(llmCalls)`:

```ts
const LABEL_LLM = 'REASONED BY';                                        // :130
const LABEL_HEURISTIC = 'DETERMINISTIC TEMPLATE — NO LLM PLAN';         // :131
```

- No calls at all → `tone: 'heuristic'`, `label: LABEL_HEURISTIC`, detail:
  > `'No LLM call was recorded for this investigation, so the hypotheses are the deterministic template.'` (`:145`)
- Last call succeeded → `label: \`REASONED BY ${last.model}\`` (`:152`), detail:
  > `` `${last.provider}/${last.model} · ${formatLatency(last.latency_ms)} · ${last.prompt_tokens ?? 0}/${last.completion_tokens ?? 0} tokens` `` (`:153-155`)
- Last call failed → still `tone: 'heuristic'`, and the **reason is named** (`:161-174`):
  ```ts
  const cause =
    code === 'RATE_LIMITED' ? 'the provider rate limit was hit'
    : code === 'UPSTREAM_ERROR' ? 'the provider failed'
    : 'the model returned unusable output';
  ...
  detail: `${cause}${last.error ? `: ${last.error}` : ''}. The hypotheses below are the deterministic template, not model output.`
  ```

Rendered on the hypotheses card — `ReportPage.tsx:415-436`:
```tsx
<span className={cn('border-2 px-2 py-0.5 font-mono text-xs font-bold shadow-brutal-sm',
  reasoning.tone === 'llm' ? 'border-black bg-[#10b981] text-white'
                           : 'border-black bg-[#ffcc00] text-black')}>
  {reasoning.label}
</span>
...
<p className="font-body text-xs text-[#4a4a4a]">{reasoning.detail}</p>
{reasoning.tone === 'heuristic' && (
  <p className="border-2 border-black bg-[#f5f0e8] p-2.5 font-body text-xs text-black shadow-brutal-sm">
    These statements are the deterministic investigation template, not model
    output. No LLM call produced them for this investigation.
  </p>
)}
```

Covered by `frontend/src/tests/reportAggregation.test.ts:18,27,40,45` and `frontend/src/tests/ReportPage.test.tsx:94,118,141`.

### 8.3 Does it show whether a stage really ran? — **YES**

- **Per-stage in the canvas.** `stageMapping.ts:80`: `detail: step.summary ?? step.error ?? fallbackDetail` — the backend's own `step.summary` (e.g. `"3 historical matches · top score 1.00"`, per the contract docstring at `shared/api_contracts/models.py:101-105`) wins over any client-side guess. Fallbacks are explicit: `'No retrieval step reported.'` (`:119,122`), `'No localization step reported.'` (`:125,128`), `'Graph generation pending.'` (`:131`), `'Hypotheses pending.'` (`:145,150`), `'Not run.'` (`:154`), `'Report locked until ready.'` (`:170,176`).
- **Stage status comes from the backend** — `step.status` verbatim (`stageMapping.ts:80`); context-derived status is used only when the step is absent (`:109-177`).
- **Graph stage is probed, not assumed** — `InvestigationPage.tsx:276-300` fetches the artifact; `graphifyState` drives `DONE`/`PENDING`/`FAILED` (`stageMapping.ts:130-141`); a `graphify:` limitation in the report forces FAILED (`InvestigationPage.tsx:242-246`, `stageMapping.ts:135-137`).
- **Tests stage** — FAILED **only** when the runner itself errored (`stageMapping.ts:155-157`; `InvestigationPage.tsx:229` reads `report.test_runs.find(r => r.error)?.error`).
- **Plan stage** — DONE only when the report returned 200 *and* the status is terminal (`stageMapping.ts:143`).
- **Inspector evidence line** — `InvestigationPage.tsx:98-119` prefers `stage.detail`, else derives per stage, else `'No details available yet.'`.
- **Timeline** — deterministic from step timestamps only; events with no timestamp are **omitted, never invented** (`reportAggregation.ts:82-87`, `:88-108`).
- **Documentation of the rule** — `services/reportAggregation.ts:3-7`: *"Every value shown in the UI must come from these functions or API data — nothing here invents measurements."*

---

## 9. GRAPHIFY VIEW

### 9.1 Is the real Graphify page embedded? — **YES, as an iframe**

`frontend/src/components/GraphView.tsx:112-122`:
```tsx
<iframe
  src={src}
  title="Repository graph"
  className="w-full border-2 border-black bg-white shadow-brutal-sm"
  style={{ height: 560, display: loaded ? 'block' : 'none' }}
  onLoad={() => setLoaded(true)}
  // Least privilege: the artifact is third-party HTML. It may run scripts
  // (it is an interactive graph) but must not navigate, submit forms, or
  // open popups.
  sandbox="allow-scripts"
/>
```
`src` = `getGraphifyUrl(id)` = `` `${BASE_URL}/investigations/${id}/graphify` `` (`services/investigations.ts:72-74`), i.e. `GET {BASE_URL}/investigations/{id}/graphify`.

The iframe is **not** shown until a probe succeeds: `GraphView.tsx:25-56` fetches the URL and requires `res.ok && contentType.includes('text/html')` (`:38-42`); otherwise the *"Repository graph unavailable."* panel with a **Retry** button (`:70-87`). Used twice on the report page: inline (`:640`) and in the fullscreen overlay (`:695`).

### 9.2 Where is the page served from, and is it generated at runtime?

**Generated at runtime, per investigation, on demand.**

Backend (`backend/app/api/v1/investigations.py:75-85`):
```python
@router.get("/investigations/{investigation_id}/graphify", response_class=FileResponse)
def get_graphify(investigation_id: str, repository: ...):
    canonical_id = investigation_service.parse_investigation_id(investigation_id)
    if repository.get(canonical_id) is None:
        raise BugLensError(ErrorCode.NOT_FOUND, "Investigation not found.")
    artifact = investigation_service.graphify_artifact(canonical_id, repository)
    return FileResponse(artifact, media_type="text/html")
```

`graphify_artifact` (`backend/app/services/investigation_service.py:586-611`):
- path = `(_GRAPH_ROOT / investigation_id / "graphify.html").resolve()`, with a containment check (`:588-589`);
- if the file exists it is returned as-is (`:590-591`) — **cached across restarts** via the `buglens_graphify` named volume (`docker-compose.yml:75,113`);
- otherwise `_generate_graph(...)` runs, with a 120 s timeout (`:598-602`) and errors mapped to `SANDBOX_ERROR` (`:603-605`).

`_generate_graph` (`:541-583`) prefers the **real Graphify-Labs CLI**:
```python
reason = _try_real_graphify(root, target_dir)      # :568
if reason is None:
    _write_graph_source(target_dir, "graphify-labs", None)   # :570
    logger.info("Investigation %s graph rendered by Graphify-Labs.", investigation_id)
    return artifact
...
_render_builtin_graph(target_dir, artifact, root, locations, title)   # :579
_write_graph_source(target_dir, "buglens", reason)                     # :580
```
The CLI itself lives in the backend image: `docker/backend.Dockerfile:44` → `RUN pip install --no-cache-dir "graphifyy>=0.9.91,<0.10"`.

### 9.3 Does the backend say which renderer produced it? — **YES**

`GET /investigations/{id}/graphify/meta` → `GraphifyMetaResponse` (`shared/api_contracts/models.py:331-357`), whose docstring states the three origins:
- `graphify-labs` — the real Graphify-Labs CLI output (`nodes`/`links`)
- `buglens` — the built-in fallback renderer (`stats` object)
- `unknown` — an artifact written before the field existed

Backend implementation: `graphify_meta` (`investigation_service.py:614-660`) reads `graphify-source.json` via `_graph_source` (`:506-526`) and counts from `graph.json` (the fallback's `stats` at `:636-647`, the real CLI's `nodes`/`links` at `:649-659`) — so **meta and page can never disagree**.

Frontend rendering — `ReportPage.tsx:599-615`:
```tsx
<span className="border border-black bg-[#f5f0e8] px-2 py-0.5 font-mono text-xs font-bold">
  {graphifyMeta ? (graphifyMeta.available
      ? `${graphifyMeta.files} FILES · ${graphifyMeta.symbols} SYMBOLS · ${graphifyMeta.edges} EDGES`
      : 'GRAPH UNAVAILABLE')
    : 'GRAPH UNAVAILABLE'}
</span>
...
{graphifyMeta?.origin === 'graphify-labs'
  ? 'Rendered by Graphify-Labs; its layout engine loads from unpkg.com, so this page needs internet access.'
  : graphifyMeta?.origin === 'buglens'
    ? 'Rendered by the built-in fallback renderer because Graphify-Labs was unavailable.'
    : 'Repository graph, embedded from the investigation artifact.'}
```

### 9.4 The Graphify-Labs highlights panel

`GET /investigations/{id}/graphify/report` (`backend/app/api/v1/investigations.py:88-113`) returns Graphify's own `GRAPH_REPORT.md` as `text/markdown`, **404** with an explanatory message when the built-in renderer produced the page (`:107-112`).

Frontend (`ReportPage.tsx:646-670`) has three explicit states — `null` = loading, `undefined` = none exists, `string` = the text — with the comment at `:230-233`:
> *"Three states, because 'no report' and 'not asked yet' must not read as the same thing."*

And a two-state bug: when `graphifyReport === ''` the panel renders *"Graphify-Labs produced no highlights for this repository."* (`:653-656`) **and** the `{!graphifyReport && ...}` block at `:662-669` also renders, because `''` is falsy. Both messages appear simultaneously.

### 9.5 Not documented

`GET /api/v1/investigations/{id}/graphify` (the HTML endpoint the frontend iframes) has **no section** in `docs/api/API_CONTRACTS.md` — grep for `/graphify` in that file yields only lines 482 and 539. See §3.4.

---

## 10. KNOWN GAPS

### 10.1 TODO / FIXME / mock / hardcoded / stub in `frontend/src`

**There is no `TODO`, `FIXME`, `XXX`, or `HACK` anywhere in `frontend/src`** (exhaustive grep over all `.ts`/`.tsx`). The gaps are of a different kind — silent hardcoding:

| # | file:line | What it is |
|---|---|---|
| G1 | `frontend/src/services/apiClient.ts:4`, `:43-46` | `MOCK_DELAY_MS` + `VITE_MOCKED` latency simulation. **Delays only — no data mocking.** Inert unless `VITE_MOCKED=true`. |
| G2 | `frontend/src/services/repoStore.ts:32-46` | Hardcoded seed repository `BugLens demo corpus (demo)` / path `sample_repo` / `synthetic: true`. |
| G3 | `frontend/src/pages/SubmitBugPage.tsx:31-42` | Hardcoded `SAMPLE_DATA` — a `shop/` bug that does not match `sample_repo/`. |
| G4 | `frontend/src/pages/SettingsPage.tsx:83-86` | API-key presence **hardcoded** to `set: true` for OpenRouter / GitHub / Jira. |
| G5 | `frontend/src/pages/SettingsPage.tsx:147-154` | *"Not configured" / "Active (backend)" / "Active (Docker)"* — literal strings, not readings. |
| G6 | `frontend/src/pages/SettingsPage.tsx:168-179` | *"OpenRouter"*, *"BGE-M3"*, *"pgvector"*, *"v1"* — hardcoded, and factually wrong for the demo runtime. |
| G7 | `frontend/src/pages/SettingsPage.tsx:232-235` | "Save Changes" button has **no `onClick`** — a dead button. |
| G8 | `frontend/src/pages/SettingsPage.tsx:27-45,49-51,113-118` | All toggles are local `useState`; nothing persists, nothing is sent. |
| G9 | `frontend/src/pages/IntegrationsPage.tsx:11-54` | Static 6-entry integration catalogue (GitHub / Jira / Confluence / Slack / PagerDuty / Sentry). **Page not routed** (`routes.tsx:47`). |
| G10 | `frontend/src/pages/IntegrationsPage.tsx:86-94` | "Connect (unavailable)" button permanently `disabled`. |
| G11 | `frontend/src/pages/IntegrationsPage.tsx:68` | *"Not connected in demo"* — hardcoded status. |
| G12 | `frontend/src/pages/RepositoriesPage.tsx:46-51` | *"N Active Units"* — counts localStorage entries, not server repos. |
| G13 | `frontend/src/components/light/AppShell.tsx:109-112` | *"SYSTEM READY"* badge — hardcoded, no health check behind it (`getHealth` is never called). |
| G14 | `frontend/src/pages/InvestigationPage.tsx:372-379` | "Pause" button permanently `disabled` — *"Pause is not available in this demo build"*. |
| G15 | `frontend/src/components/light/StatusPill.tsx:3-14` | `toneClasses` has **no** entries for `PASSED`, `INCONCLUSIVE`, `NOT_RUN`, `NOT RUN`, `VERIFIED`, `NOT_VERIFIED`, `APPROVED`, `REJECTED`, `CHANGES_REQUESTED` ⇒ test-outcome / verification / review pills silently fall back to the `PENDING` style (`:21`). |
| G16 | `frontend/src/pages/ReportsPage.tsx:27` | The three summary numbers are computed from the **localStorage-tracked** subset, so they under-report the database. |
| G17 | `frontend/src/pages/IntegrationsPage.tsx`, `frontend/src/pages/TestVerificationPage.tsx` | Both are **unreachable** dead code (routes redirect at `routes.tsx:46-47`). |
| G18 | `frontend/src/components/Layout.tsx`, `frontend/src/components/EvidenceCard.tsx`, `frontend/src/components/SyntheticTag.tsx`, `frontend/src/components/bauhaus/*` | Unreferenced legacy components (~19 KB total). |
| G19 | `frontend/src/components/light/AppShell.tsx:96-106` | The global search box is wired only to `/investigations?search=…` (`:59`) — it does not search files or commands as the placeholder implies. |
| G20 | `frontend/src/pages/ReportPage.tsx:662-669` | Double-render of the "no Graphify report" message when the report is an empty string (see §9.4). |
| G21 | `frontend/index.html:9`, `:13` | Mojibake in the meta description and title: `BugLens �?" AI-Powered Bug Investigation` — the em dash is corrupted. Same pattern appears in `frontend/src/components/light/AppShell.tsx`? No — but it recurs in several `README.md`/`.env` files (`frontend/.env:1-2`, `backend/...`), suggesting an encoding round-trip damage. |
| G22 | `frontend/src/pages/SettingsPage.tsx:232` | Uses `bg-accent-green-dim` and `shadow-glow-green-sm` — **neither is defined** in `tailwind.config.js` (`accent` has `yellow / yellow-hover / yellow-active / red / blue / green` at `:24-31`; `boxShadow` has only the `brutal-*` / `card*` set at `:82-89`). The hover colour and the glow on the "Save Changes" button therefore **produce no CSS**. The same two undefined utilities appear in the dead `components/bauhaus/BrutalButton.tsx:9` and `components/Layout.tsx:68,77`. |

### 10.2 Frontend work the implementation plan describes as NOT done

`docs/frontend/buglens-demo-frontend-implementation-plan.md` (audit date 16 Oct 2026) — items marked IN DEMO that were **not** implemented as specified:

| Plan item | Plan line | Actual | Status |
|---|---|---|---|
| **"Fixed 7-stage pipeline canvas (read-only ReactFlow 11)"**; *"reactflow@11 installed; PipelineFlow.tsx does not exist yet — create."* | `:41`, `:92` | `src/components/PipelineFlow.tsx` **does not exist**. The canvas is `components/process/StageProcessView.tsx` — a vertical list of `<button>`s, no ReactFlow, no nodes/edges, no zoom/minimap. `reactflow@11.11.4` is installed but **never imported**. | **NOT DONE (replaced)** |
| **Design system: keep the existing dark system** (`bg #060a0a`, accent `#00ff88`); *"Do **not** import Bauhaus light theme (would clash with all 38 files)"* | `:83` | The app is now entirely the Bauhaus/Stitch **light** theme (`#f5f0e8` paper, `#ffcc00` yellow, `#0055ff` blue). Commit `69fcf66 feat(frontend): adopt Bauhaus design system…`. | **Deliberately inverted** |
| **"`/graph` becomes the pipeline-canvas view**": renders `PipelineFlow` for `?investigation=<id>`, else the most recent localStorage investigation, else an empty state | `:100-102` | `/graph` is a bare `<Navigate to="/investigations" replace />` (`routes.tsx:45`). No canvas host, no empty state. | **NOT DONE** |
| **`src/pages/CodeGraphPage.tsx` — "Remove hardcoded demo nodes (fabrication risk); repurpose as pipeline-canvas host OR redirect"** | `:96` | The file **does not exist** at all (no `CodeGraphPage.tsx` in `frontend/src/pages/`). | **NOT DONE / file absent** |
| **"`src/tests/` — extend minimally … keep 4 existing files green"**, plus `PipelineFlow.test.tsx` ("renders 7 nodes, click fires onSelect with id, failed node shows error styling hook") | `:98`; `Demo_Last_stretch.md:66` | **No `PipelineFlow.test.tsx` exists.** There is no test for the 7-stage canvas component at all (only `stageMapping.test.ts` for the pure mapping function). | **NOT DONE** |
| **Stage mapping by "stable keyword rules on `step.name`"** with **no index fallback** | `:57-71` | **Superseded by a better implementation**: keyed steps win (`stageMapping.ts:92-96`), with regex fallbacks `RETRIEVE_RE = /histor|similar reports/i` (`:48`) and `LOCALIZE_RE = /code location|associated|execution path/i` (`:49`) only when a step has **no** `key` (`:101-104`). Unknown steps are kept in `extras` (`:106`) — i.e. the plan's intent *is* honoured, with a better mechanism. | **DONE (improved)** |
| **Bounded polling: max 40 polls (~60 s) then a stalled banner** | `:54` | `useInvestigation.ts:23` uses `maxPolls: 120` (≈180 s), and the banner text still says *"not progressed in 60s"* (`InvestigationPage.tsx:394`). The plan's stated bound and the copy disagree. | **MISMATCH** |
| **`repoStore.ts` — `RepoEntry` with `status / indexed_files / total_files / last_sync / error`; `seedDemoRepos()` writes 5 entries; `listRepos()`, `removeRepo()`** | `Demo_Last_stretch.md:27-32`; plan `:89` | The implemented `RepoEntry` is a **strictly smaller** record: `{id,name,path,description,language,synthetic,createdAt}` (`repoStore.ts:3-11`). API is `loadRepos/saveRepos/clearRepos/createRepo` — **no `listRepos`, no `removeRepo`, no `seedDemoRepos`**, and it seeds **1** entry, not 5. | **Deliberately reduced (better)** — the plan's richer shape had no backend source |
| **NewRepoDialog: Name ≤80, Language select = Python/TypeScript/Go/Java** | `Demo_Last_stretch.md:36` | Implemented: Name ≤ **100** (`NewRepoDialog.tsx:36`), Path ≤ **500** (`:38`), Description ≤ **2000** (`:39`), Language select = 7 options incl. JavaScript/Rust/Other (`:13`). | **Deviated (more permissive)** |
| **GraphView: "Add fetch-probe before setting iframe `src`… (150s abort aligned with server 120s cap)"** | `:95` | **Done** — `GraphView.tsx:25-56` with `probeTimeoutMs = 150_000` (`:19`) and `sandbox="allow-scripts"` (`:121`). | **DONE** |
| **ReportPage: "add explicit `409` branch + auto-retry"** | `:94` | **Done** — `ReportPage.tsx:278-290` (retry ≤40 × 1.5 s), `:310-314`. | **DONE** |
| **RepositoriesPage: "drop the 'Preview only' banner once real localStorage entries render"** | `:39` | **Done** — replaced by the honest *"Local catalogue only — selecting a card does not change backend analysis…"* note (`RepositoriesPage.tsx:75-78`). | **DONE** |
| **`GET/POST /api/v1/repositories` (repo API)** | `Demo_Last_stretch.md:88-89` | **Not implemented** — no repositories router in `backend/app/api/v1/`. The frontend stays localStorage-only. | **NOT DONE (P1, by design)** |
| **Metrics / Settings actions / webhooks UI / auth / Monaco / MatchDiff → CUT** | plan `:46` | Metrics is **built** (real, `GET /metrics`); Settings is built but **fully static**; webhooks/auth/Monaco/MatchDiff are absent. `ReportsPage.tsx` still uses the pre-Bauhaus **component style** (`rounded-lg border border-border bg-bg-card`, no `shadow-brutal`), so the **Evidence Reports page looks different** from the rest of the app — but its Tailwind tokens (`text-text-primary`, `bg-bg-card`, `text-accent-green`) **do** resolve, because `tailwind.config.js:45` remaps the legacy names onto the light palette (*"Legacy names remapped onto the light system (removed as pages are rebuilt)"*). So: inconsistent visual style, **not** an unrendered dark theme. | **Partially done** |

### 10.3 Additional gaps not covered by the plan

| Gap | Evidence |
|---|---|
| **No list endpoint** ⇒ a fresh reviewer sees an empty Investigations list and an empty Evidence Reports list even with a full DB. The frontend says so honestly (`InvestigationsListPage.tsx:25`). | `backend/app/api/v1/` contains only `health / investigations / metrics / search / webhooks`. |
| **`frontend/README.md` is stale** — *"Status: **Spec complete, implementation pending.** … No components exist yet."* | `frontend/README.md:3-5` |
| **`docs/IMPLEMENTATION_REPORT.md` is stale** (dated 2026-10-14, branch `feature/retrieval-integrations`) — says *"No frontend code was written"* and *"Docker images were not built here"*. | `docs/IMPLEMENTATION_REPORT.md:9, 83-84, 221-223, 263` |
| **`docs/architecture/system_architecture.md` is stale** — *"Status: Scaffolded … only the folder layout and the `/api/v1/health` endpoint exist today."* | `docs/architecture/system_architecture.md:3-4` |
| **`docs/workflows/investigation_workflow.md` is stale** — *"Status: **Planned**."* | `docs/workflows/investigation_workflow.md:3` |
| **`docs/api/API_CONTRACTS.md` omits `GET .../graphify`** (the iframed HTML endpoint). | §3.4 |
| **`frontend/playwright_output.txt` is misnamed** — it is a Vitest failure log. A reviewer will read "playwright_output.txt" and assume E2E passed. | §5.2 |
| **`frontend/test-results/.last-run.json` says `"status": "failed"`** while `frontend/vitest-output.txt` says 56/56 passed — contradictory evidence sitting side by side. | §5.1, §5.3 |
| **`package.json` ↔ `package-lock.json` out of sync** (`reactflow`). | §1.4 |
| **The seed corpus domain (`shop/`) ≠ the sample repo domain (`tinyroute/`).** | §7.2 |
| **`RUN.md:99` documents a seed path (`data/processed/issues.csv`) that does not exist.** | §7.6 |
| **No `.github/workflows` ⇒ no CI.** | §6.7 |
| **`frontend/tests/`** contains only a README and is not in the Vitest include glob. | `frontend/vite.config.ts:22` |

---

## Appendix — files read (evidence base)

Frontend: `package.json`, `package-lock.json`, `vite.config.ts`, `tsconfig.json`, `tsconfig.node.json`, `eslint.config.js`, `tailwind.config.js`, `postcss.config.js`, `index.html`, `.env`, `.env.example`, `.dockerignore`, `README.md`, `dist/` (listing) — plus all of `frontend/src/**` (62 files) and `frontend/src/tests/**` (17 files) and `frontend/tests/README.md`.

Backend: `backend/app/main.py`, `backend/app/api/v1/{health,investigations,metrics,search,webhooks}.py`, `backend/app/core/config.py`, `backend/app/services/investigation_service.py` (relevant ranges), `backend/app/services/graphify_render.py` (listing), `backend/tests/test_compose_config.py`, `shared/api_contracts/models.py`, `shared/enums/status.py` (listing), `docker/backend.Dockerfile`, `docker/frontend.Dockerfile`, `docker/frontend.prod.Dockerfile`, `docker/nginx-frontend.conf`.

Docs: `README.md`, `RUN.md`, `CONTRIBUTING.md`, `Demo_Last_stretch.md`, `docs/README.md`, `docs/IMPLEMENTATION_REPORT.md`, `docs/DEMO_REMAINING_WORK_PLAN.md`, `docs/architecture/system_architecture.md`, `docs/workflows/investigation_workflow.md`, `docs/api/API_CONTRACTS.md`, `docs/frontend/buglens-demo-frontend-implementation-plan.md`, `docs/decisions/0006-demo-runtime.md`, `docs/superpowers/plans/2026-10-16-buglens-production-e2e-workflow.md`, `docs/superpowers/plans/2026-10-18-real-llm-graphify-canvas-docker.md` (headings), `docs/superpowers/specs/2026-10-17-report-canvas-graphify-design.md`, `frontend/FRONTEND_BUILD_SPEC.md` (listing), `frontend/src/**/README.md`.

Repo state: `git log --oneline -20`, `git branch -a`, `git status --porcelain`, `.gitignore`, `.env.example`, `.dockerignore`, `docker-compose.yml`, `docker-compose.prod.yml`, `database/seeds/*`, `scripts/load_seeds.py`, `sample_repo/` listing, `data/` listing, `.buglens/` listing, `artifacts/` listing, `.playwright-mcp/` listing, `frontend/vitest-output.txt`, `frontend/playwright_output.txt`, `frontend/test-results/.last-run.json`.

**Not read / not verified:** any Docker build or run; `npm install`/`npm test`/`npm run build`/`npm run lint`; `pytest`; the Postgres schema contents beyond `database/schema.sql` (listing only); `oracle_reference/` (git-ignored, not inspected); `BugLens_Complete_Project_Context.md`; `docs/MASTER.md`; `docs/TECHNICAL_ARCHITECTURE.md`; `frontend/FRONTEND_BUILD_SPEC.md` body; `backend/app/services/graphify_render.py` body.
