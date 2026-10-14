# BugLens Frontend — Build Specification (for Antigravity)

> **Who this is for:** Member 1 builds the frontend, and will generate it with
> **Antigravity**. This document is the complete, self-contained spec to hand to
> Antigravity (and to humans). It restates the frozen API contract, the exact
> TypeScript types, the screens, the states, and the acceptance criteria.
>
> **Owner:** Member 1 (Frontend). **Collaborators:** Member 2 (API contract), Member 4 (report layout).

---

## 0. One-line brief (paste into Antigravity)

> Build the **BugLens** frontend: a **React + Vite + TypeScript + Tailwind** single-page app that is a
> thin client for the BugLens FastAPI backend. Three screens — submit a bug, watch investigation
> status (poll), read the evidence report. No business logic, no DB, no direct calls to Jira/
> GitHub/LLM. All data comes from `VITE_API_BASE_URL` (`GET`/`POST` JSON). Strict TypeScript, no `any`.
> Handle loading/empty/error states everywhere and the shared error envelope.

---

## 1. Tech stack & constraints

| Item | Decision |
|---|---|
| Framework | React 18 |
| Build tool | Vite |
| Language | TypeScript (strict) |
| Styling | Tailwind CSS |
| Routing | `react-router-dom` v6 |
| Data fetching | plain `fetch` wrapper (no required external lib); React hooks |
| Tests | Vitest + React Testing Library |
| Package manager | npm |

**Hard rules (do NOT violate):**

- The app is a **thin client**. It renders data and calls the FastAPI backend.
- It **must not** touch a database, run SQL, call Jira/Confluence/GitHub, call an LLM, or compute
  the verdict. The backend decides everything.
- It talks **only** to `/api/v1/*` over HTTP JSON.
- Mirror the contract types exactly (Section 5). Do not invent fields.
- Never hard-code an API host; read `VITE_API_BASE_URL`.

---

## 2. Environment & run

```
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

- `.env.example` in `frontend/` with the line above (committed). `.env.local` is git-ignored.
- Default fallback in code if the var is missing: `http://localhost:8000/api/v1`.

Scripts in `package.json`:

| Script | Purpose |
|---|---|
| `dev` | `vite` dev server on port `5173` (Docker runs it with `--host 0.0.0.0`). |
| `build` | `tsc -b && vite build` |
| `preview` | `vite preview` |
| `test` | `vitest run` |
| `lint` | `eslint .` (optional) |

**Docker:** `docker/frontend.Dockerfile` already exists (context `./frontend`). It runs
`npm run dev`. Make sure `package.json` and (ideally) `package-lock.json` exist so the image builds.

---

## 3. Directory structure to generate

```
frontend/
├─ package.json
├─ package-lock.json
├─ vite.config.ts
├─ tsconfig.json
├─ tsconfig.node.json
├─ tailwind.config.js
├─ postcss.config.js
├─ index.html
├─ .env.example
├─ src/
│  ├─ main.tsx
│  ├─ App.tsx
│  ├─ index.css
│  ├─ vite-env.d.ts
│  ├─ types/
│  │   ├─ index.ts
│  │   ├─ enums.ts
│  │   ├─ investigation.ts
│  │   └─ report.ts
│  ├─ services/
│  │   ├─ apiClient.ts
│  │   └─ investigations.ts
│  ├─ hooks/
│  │   ├─ useInvestigation.ts
│  │   └─ usePolling.ts
│  ├─ components/
│  │   ├─ Layout.tsx
│  │   ├─ StatusBadge.tsx
│  │   ├─ StepList.tsx
│  │   ├─ EvidenceCard.tsx
│  │   ├─ SyntheticTag.tsx
│  │   ├─ ErrorBanner.tsx
│  │   └─ Spinner.tsx
│  ├─ pages/
│  │   ├─ SubmitBugPage.tsx
│  │   ├─ InvestigationPage.tsx
│  │   └─ ReportPage.tsx
│  └─ tests/
│      ├─ apiClient.test.ts
│      ├─ SubmitBugPage.test.tsx
│      ├─ StepList.test.tsx
│      └─ ReportPage.test.tsx
```

---

## 4. Routing

| Path | Page | Notes |
|---|---|---|
| `/` | `SubmitBugPage` | Default. Bug form. On success → navigate to `/investigations/{id}`. |
| `/investigations/:id` | `InvestigationPage` | Polls status; shows step list; link to report. |
| `/investigations/:id/report` | `ReportPage` | Evidence report. |
| `*` | NotFound (simple) | Optional. |

`App.tsx` holds `BrowserRouter` + `Layout` (header with product name + nav to "New bug").

---

## 5. TypeScript types (mirror `shared/api_contracts/models.py` EXACTLY)

Put these in `src/types/`. Use `string` for enums defined as unions of literals.

### 5.1 Enums (`src/types/enums.ts`)

```ts
export type SourceType =
  | "MANUAL" | "JIRA" | "GITHUB_ISSUE" | "GITHUB_PR" | "CONFLUENCE" | "RCA";

export type InvestigationStatus =
  | "PENDING" | "RUNNING" | "COMPLETED" | "BLOCKED" | "FAILED" | "NEEDS_REVIEW";

export type StepStatus = "PENDING" | "RUNNING" | "DONE" | "FAILED" | "SKIPPED";

export type TestOutcome = "PASSED" | "FAILED" | "NOT_RUN" | "INCONCLUSIVE";

export type VerificationStatus = "VERIFIED" | "NOT_VERIFIED" | "NEEDS_REVIEW";

export type ReviewDecision = "PENDING" | "APPROVED" | "REJECTED" | "CHANGES_REQUESTED";

export type EvidenceType = "HISTORY" | "CODE" | "TEST" | "DOCUMENT";

type HypothesisStatus = "PROPOSED" | "SUPPORTED" | "CONTRADICTED" | "UNKNOWN";
```

> Note: enum **values are UPPERCASE** and must be matched case-sensitively.

---

## 6. API contract (frozen)

**Base:** `VITE_API_BASE_URL`. **Content-Type:** `application/json; charset=utf-8`.
**IDs:** UUID v4. **Timestamps:** ISO-8601, e.g. `2026-10-12T09:30:00Z`.

### 6.1 Error envelope (every non-2xx)

```json
{ "error": { "code": "VALIDATION_ERROR", "message": "…", "details": [ { "field": "title", "issue": "must not be empty" } ] } }
```

| HTTP | code | Meaning |
|---|---|---|
| 400 | `VALIDATION_ERROR` | Bad request / malformed UUID |
| 401 | `UNAUTHORIZED` | Missing/invalid credentials |
| 404 | `NOT_FOUND` | Unknown investigation id (or report not ready) |
| 409 | `CONFLICT` | Duplicate |
| 422 | `UNPROCESSABLE_ENTITY` | Semantically invalid |
| 429 | `RATE_LIMITED` | Quota exhausted |
| 502 | `UPSTREAM_ERROR` | Upstream failure |
| 503 | `SANDBOX_ERROR` | Sandbox unavailable |
| 500 | `INTERNAL_ERROR` | Unexpected |

### 6.2 `POST /investigations`

Request — `InvestigationCreateRequest`:

| Field | Type | Req | Validation |
|---|---|---|---|
| `title` | string | ✅ | 1–200 |
| `description` | string | ✅ | 1–10000 |
| `repro_steps` | string \| null | – | ≤ 5000 |
| `stack_trace` | string \| null | – | ≤ 20000 |
| `source` | `SourceType` | – | default `MANUAL` |
| `jira_key` | string \| null | – | pattern `^[A-Z][A-Z0-9]+-\d+$` |
| `repo_url` | string \| null | – | must start `http://` / `https://` |
| `commit_sha` | string \| null | – | 7–40 hex chars |

Response `201` — `InvestigationSummary`:

```json
{
  "id": "3f9c1e2a-7b4d-4e6f-9a10-2c3d4e5f6a7b",
  "status": "PENDING",
  "verification_status": null,
  "repo_url": "https://github.com/example/shop",
  "commit_sha": "a1b2c3d",
  "created_at": "2026-10-12T09:30:00Z",
  "updated_at": "2026-10-12T09:30:00Z"
}
```

Demo note: the backend plans **synchronously**, so the report is ready immediately after `201`, even
though `status` is `PENDING`.

### 6.3 `GET /investigations/{id}` (poll)

Response `200` — `InvestigationStatusResponse`:

```json
{
  "id": "3f9c1e2a-7b4d-4e6f-9a10-2c3d4e5f6a7b",
  "status": "RUNNING",
  "verification_status": null,
  "repo_url": "https://github.com/example/shop",
  "commit_sha": "a1b2c3d",
  "steps": [
    { "name": "Reproduce the reported behavior using the provided steps", "status": "PENDING", "started_at": null, "finished_at": null, "error": null }
  ],
  "created_at": "2026-10-12T09:30:00Z",
  "updated_at": "2026-10-12T09:30:06Z"
}
```

Errors: `400 VALIDATION_ERROR` (malformed UUID), `404 NOT_FOUND`.

### 6.4 `GET /investigations/{id}/report`

Response `200` — `ReportResponse`:  

```json
{
  "investigation_id": "3f9c1e2a-7b4d-4e6f-9a10-2c3d4e5f6a7b",
  "bug": { "title": "…", "description": "…" },
  "commit_sha": "a1b2c3d",
  "test_outcome": "NOT_RUN",
  "verification_status": "NEEDS_REVIEW",
  "review_decision": "PENDING",
  "facts": ["…"],
  "hypotheses": [ { "statement": "…", "status": "PROPOSED", "confidence": null } ],
  "unknowns": ["…"],
  "history_matches": [
    {
      "record_id": "9d2b…",
      "title": "PAY-108 coupon and discount ordering",
      "source_url": "confluence://RCA/PAY-108",
      "source_type": "RCA",
      "score": 0.83,
      "snippet": "…",
      "synthetic": true,
      "affected_files": ["shop/pricing.py"]
    }
  ],
  "code_locations": [],
  "test_runs": [],
  "limitations": ["…"],
  "policy_version": "v1",
  "generated_at": "2026-10-12T09:30:10Z"
}
```

Errors: `400 VALIDATION_ERROR`, `404 NOT_FOUND`.

---

## 7. Types (full definitions)

`src/types/enums.ts` — see Section 5.

`src/types/investigation.ts`:

```ts
import type { InvestigationStatus, SourceType, StepStatus, VerificationStatus } from "./enums";

export interface InvestigationCreateRequest {
  title: string;
  description: string;
  repro_steps?: string | null;
  stack_trace?: string | null;
  source?: SourceType;
  jira_key?: string | null;
  repo_url?: string | null;
  commit_sha?: string | null;
}

export interface InvestigationStep {
  name: string;
  status: StepStatus;
  started_at: string | null;
  finished_at: string | null;
  error: string | null;
}

export interface InvestigationSummary {
  id: string;
  status: InvestigationStatus;
  verification_status: VerificationStatus | null;
  repo_url: string | null;
  commit_sha: string | null;
  created_at: string;
  updated_at: string;
}

export interface InvestigationStatusResponse {
  id: string;
  status: InvestigationStatus;
  verification_status: VerificationStatus | null;
  repo_url: string | null;
  commit_sha: string | null;
  steps: InvestigationStep[];
  created_at: string;
  updated_at: string;
}
```

`src/types/report.ts`:

```ts
import type {
  HypothesisStatus, SourceType, TestOutcome, VerificationStatus, ReviewDecision,
} from "./enums";

export interface Hypothesis {
  statement: string;
  status: HypothesisStatus;
  confidence: number | null;
}

export interface HistoryMatch {
  record_id: string;
  title: string;
  source_url: string | null;
  source_type: SourceType;
  score: number;
  snippet: string;
  synthetic: boolean;
  affected_files: string[];
}

export interface CodeLocation {
  file_path: string;
  symbol: string | null;
  start_line: number | null;
  end_line: number | null;
  reason: string;
}

export interface TestRun {
  command: string;
  commit_sha: string;
  outcome: TestOutcome;
  exit_code: number | null;
  passed: number | null;
  failed: number | null;
  skipped: number | null;
  duration_ms: number | null;
  stdout: string | null;
  stderr: string | null;
  error: string | null;
  started_at: string | null;
  finished_at: string | null;
}

export interface ReportBugSummary { title: string; description: string; }

export interface ReportResponse {
  investigation_id: string;
  bug: ReportBugSummary;
  commit_sha: string | null;
  test_outcome: TestOutcome;
  verification_status: VerificationStatus;
  review_decision: ReviewDecision;
  facts: string[];
  hypotheses: Hypothesis[];
  unknowns: string[];
  history_matches: HistoryMatch[];
  code_locations: CodeLocation[];
  test_runs: TestRun[];
  limitations: string[];
  policy_version: string;
  generated_at: string;
}
```

`src/types/index.ts` re-exports the above.

---

## 8. API client (`src/services/`)

### `apiClient.ts`

- `const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1"`.
- `class ApiError extends Error { code: string; status: number; details: {field?: string|null; issue: string}[] }`.
- `async function request<T>(path, init?): Promise<T>`:
  - `fetch(`${BASE_URL}${path}`, { headers: { "Content-Type": "application/json", ...}, ...init })`.
  - If `res.ok` → `return res.status === 204 ? (undefined as T) : res.json()`.
  - Else parse the JSON body; if it matches the error envelope, throw
    `new ApiError(code, message, status, details)`; otherwise throw a generic `ApiError("INTERNAL_ERROR", "Unexpected error")`.
  - Network failure → throw `ApiError("NETWORK_ERROR", "Could not reach the server")`.
- Never throw raw strings; always `ApiError`.

### `investigations.ts`

```ts
export const createInvestigation = (body: InvestigationCreateRequest) =>
  request<InvestigationSummary>("/investigations", { method: "POST", body: JSON.stringify(body) });

export const getInvestigation = (id: string) =>
  request<InvestigationStatusResponse>(`/investigations/${id}`);

export const getReport = (id: string) =>
  request<ReportResponse>(`/investigations/${id}/report`);
```

---

## 9. Hooks

### `usePolling.ts`

Generic: `usePolling<T>(fn, { intervalMs, enabled, stopWhen })`.
- Calls `fn` immediately, then every `intervalMs` while `enabled`.
- Stops when `stopWhen(data)` is true (or `enabled` false).
- Cleans up on unmount (clear `setTimeout`; avoid overlapping requests).
- Exposes `{ data, error, loading, refresh }`.

### `useInvestigation.ts`

```ts
useInvestigation(id: string): { data, error, loading, refresh }
```
- Uses `usePolling` with `getInvestigation(id)`.
- `stopWhen: (d) => d.status !== "RUNNING" && d.status !== "PENDING"`.
- `intervalMs: 1500` (poll while running; stop when terminal).

---

## 10. Screens

### 10.1 `SubmitBugPage` (`/`)

- Form fields: **Title** (required, ≤200), **Description** (required textarea, ≤10000),
  **Repro steps** (optional textarea, ≤5000), **Stack trace** (optional textarea, ≤20000),
  **Jira key** (optional, must match `^[A-Z][A-Z0-9]+-\d+$`), **Repo URL** (optional, `http(s)://`),
  **Commit SHA** (optional, 7–40 hex).
- Client-side validation mirrors the table in 6.2; show inline field errors. Disable submit while in flight.
- On submit: `createInvestigation(body)` → on `201`, `navigate('/investigations/' + id)`.
- On `ApiError`: show an `ErrorBanner` with `error.message` and, for `VALIDATION_ERROR`, per-field
  messages from `error.details`.
- Provide a "Load sample" button that fills the form with the sample from 6.2 (developer convenience).

### 10.2 `InvestigationPage` (`/investigations/:id`)

- Uses `useInvestigation(id)`.
- Header: id (monospace, copyable), `StatusBadge` for `status`, commit/repo links when present.
- `StepList`: ordered list of `steps` with a status icon (PENDING ○ / RUNNING ◐ / DONE ● /
  FAILED ✕ / SKIPPED ⊘), name, and `error` when present.
- Loading: `Spinner`. Error: `ErrorBanner` (404 → "Investigation not found").
- Button/link: "View report" → `/investigations/{id}/report`.

### 10.3 `ReportPage` (`/investigations/:id/report`)

- Uses `getReport(id)` (fetch-on-mount; report is produced synchronously in the demo). If `404`,
  show an `ErrorBanner` "Report not ready" with a "Retry" button.
- Sections:
  1. **Header**: bug title + description; `verification_status`, `test_outcome`, `review_decision` badges; `commit_sha`.
  2. **History matches**: `EvidenceCard` per match — title, `source_type`, `score` (e.g. `0.83`),
     snippet, `affected_files`, `source_url` link, and a **`SYNTHETIC` tag** whenever `synthetic === true`.
  3. **Code locations**: file path, symbol, line range, reason (empty state: "No code locations (not integrated yet)").
  4. **Hypotheses**: statement + status + confidence (when not null).
  5. **Facts / Unknowns**: two lists.
  6. **Test runs**: command, outcome, counts, stdout/stderr in `<pre>` (empty state: "No tests were run").
  7. **Limitations**: prominent, muted style — must always render (honesty requirement).
- Always render `limitations`; never hide them.

---

## 11. Components

| Component | Responsibility |
|---|---|
| `Layout` | Header + nav + `<Outlet/>` + footer. |
| `StatusBadge` | Colored pill for `InvestigationStatus` / `StepStatus`. Map: PENDING gray, RUNNING blue, DONE/COMPLETED green, FAILED red, BLOCKED/NEEDS_REVIEW amber, SKIPPED gray. |
| `StepList` | Ordered step list with icons + optional error text. |
| `EvidenceCard` | One history match; includes `SyntheticTag`. |
| `SyntheticTag` | Small amber "SYNTHETIC" tag; rendered only when `synthetic` is true. |
| `ErrorBanner` | `ApiError` display (code + message + details). |
| `Spinner` | Loading indicator. |

Keep components presentational (props in, JSX out); no fetching inside components.

---

## 12. UX / states checklist (must all exist)

- [ ] Loading state for every async view.
- [ ] Empty states: no steps, no matches, no code locations, no tests.
- [ ] Error state for every async view (uses the error envelope).
- [ ] `409`/`404` handled gracefully ("report not ready" → Retry).
- [ ] SYNTHETIC tag visible on synthetic matches.
- [ ] Limitations always visible on the report.
- [ ] Long stack traces / stdout wrapped in scrollable `<pre>` (no layout break).
- [ ] Basic responsive layout (works at 360px and 1440px).

---

## 13. Testing (`frontend/src/tests/`, Vitest + RTL)

- `apiClient.test.ts`: success parses JSON; error envelope → `ApiError` with `code`/`details`; network failure → `ApiError`.
- `SubmitBugPage.test.tsx`: required-field validation blocks submit; successful submit navigates; API error shows banner.
- `StepList.test.tsx`: renders each status icon; shows `error` text when present.
- `ReportPage.test.tsx`: renders facts/hypotheses/unknowns; shows `SYNTHETIC` tag for `synthetic: true`; always shows limitations.

Mock `fetch` (or MSW). Do not call the real backend in tests.

---

## 14. Acceptance criteria

1. `npm install` then `npm run dev` serves the app at `http://localhost:5173`.
2. `npm run build` succeeds with **no TypeScript errors** (strict mode).
3. Submitting the form on `/` creates an investigation and navigates to its status page.
4. The status page polls and renders the step list.
5. The report page renders all sections and hides none of the honesty fields.
6. All non-2xx responses surface the error envelope's `message` to the user.
7. No database, LLM, or third-party API calls exist in `frontend/`.
8. `npm test` passes.

---

## 15. Out of scope (do not build)

- Authentication/login.
- Editing or approving reports (review decisions are read-only in this demo).
- Direct Jira/Confluence/GitHub or LLM calls.
- Computing verification status or any verdict.
