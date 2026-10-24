# frontend/ — React + Vite + TypeScript + Tailwind

Status: **Spec complete, implementation pending.** See
[`FRONTEND_BUILD_SPEC.md`](./FRONTEND_BUILD_SPEC.md) for the full build specification to generate the
app (used with Antigravity). No components exist yet.

## Project workstreams (demo scope)

The demo is split into four workstreams; this folder is the primary home for the one(s) marked for
Member 1. Single source of truth: [`../docs/team/README.md`](../docs/team/README.md).

| # | Workstream | Lead | Co-lead / support | Primary folders |
|---|---|---|---|---|
| 1 | **Core Architecture** — end-to-end workflow design with FastAPI + React | Member 2 (API) | Member 1 (UI) | `backend/`, `frontend/` |
| 2 | **Data & Retrieval Setup** — PostgreSQL + pgvector and hybrid search approach | Member 3 | Member 2 | `database/`, `retrieval/` |
| 3 | **Basic Investigation Workflow** — analyse bug reports and identify relevant code files | Member 4 | Member 2 | `code_intelligence/`, `ai/` |
| 4 | **Evidence-Based Report** — investigation summaries with code context and findings | Member 2 (assembly) | Member 1 (UI), Member 4 (evidence) | `ai/`, `backend/`, `frontend/` |

**Your focus (Member 1):** the **React side of Workstream 1** (bug form, dashboard, status polling,
routing, API client) and the **report interface in Workstream 4**. You build against the Workstream 1
API contract; do not implement backend/data logic.

## A. Purpose

The single browser-facing application for BugLens. It lets a developer submit a bug report, watch an
investigation progress, and read the evidence-based report. It is a **thin client**: it renders data
and calls the FastAPI backend. It never touches the database or external APIs directly.

## B. Responsibilities

- Bug submission form (title, description, repro steps, stack trace, optional Jira key).
- Investigation dashboard: list and open investigations.
- Live investigation status (polling `GET /api/v1/investigations/{id}`).
- Evidence report interface (verdict, history matches with SYNTHETIC tag, code locations,
  hypotheses, test output, facts/hypotheses/unknowns, limitations).
- API client and frontend TypeScript types mirrored from `shared/api_contracts/`.
- Loading, empty, and error states for every async view.

## C. Folder-by-folder explanation

| Folder | What belongs here |
|---|---|
| `src/components/` | Reusable presentational pieces (e.g. `StatusBadge.tsx`, `StepList.tsx`, `EvidenceCard.tsx`). No data fetching. |
| `src/pages/` | Route-level views (e.g. `SubmitBugPage.tsx`, `InvestigationPage.tsx`, `ReportPage.tsx`). |
| `src/services/` | API client and endpoint wrappers (e.g. `apiClient.ts`, `investigations.ts`). |
| `src/hooks/` | Reusable data hooks (e.g. `useInvestigation.ts`, `usePolling.ts`). |
| `src/types/` | TypeScript interfaces mirroring the shared contracts (e.g. `investigation.ts`, `report.ts`). |
| `tests/` | Component and hook tests. |
| `src/App.tsx` | Root component and routing. *(to be created)* |

## D. Files to create

| Suggested file | Contains |
|---|---|
| `package.json` | Vite + React + TS + Tailwind deps and scripts (`dev`, `build`, `test`). |
| `vite.config.ts` | Vite config; dev proxy or `VITE_API_BASE_URL`. |
| `tsconfig.json` | TypeScript strict config. |
| `tailwind.config.js`, `src/index.css` | Tailwind setup. |
| `src/main.tsx` | React entry point. |
| `src/App.tsx` | Routing/layout. |
| `src/services/apiClient.ts` | Base fetch wrapper: base URL, JSON, error envelope parsing. |
| `src/services/investigations.ts` | `createInvestigation`, `getInvestigation`, `getReport`. |
| `src/hooks/useInvestigation.ts` | Fetch + poll an investigation. |
| `src/pages/SubmitBugPage.tsx` | Bug form. |
| `src/pages/InvestigationPage.tsx` | Status + step list. |
| `src/pages/ReportPage.tsx` | Evidence report. |
| `src/types/*.ts` | Types mirrored from `shared/api_contracts/`. |

## E. Inputs

- User keyboard/form input on the submit page.
- JSON responses from the FastAPI backend (`/api/v1/*`).

## F. Outputs

- `POST /api/v1/investigations` with an `InvestigationCreateRequest` body.
- Rendered dashboard, progress, and report views for the user.
- (Later) review decisions via the API.

## G. Module interfaces

- Talks **only** to the backend over HTTP JSON. Base URL from `VITE_API_BASE_URL`.
- Consumes the exact shapes in `docs/api/API_CONTRACTS.md`; mirrors them in `src/types/`.
- Handles the shared error envelope (`{ "error": { code, message, details } }`).

## H. Dependencies

- Runtime: React, Vite, TypeScript, Tailwind CSS.
- Contract: `shared/api_contracts/models.py` (as documentation for `src/types/`).
- Backend: running FastAPI service.

## I. Testing responsibilities

- Bug form validation and submit success/error.
- Status polling updates the step list; stops when not `RUNNING`.
- Report renders facts/hypotheses/unknowns and shows the SYNTHETIC tag.
- Loading and error states render (including `409` "report not ready").

## J. Do not implement here

- No database access, no SQL, no ORM.
- No direct Jira/Confluence/GitHub calls.
- No LLM calls, no embeddings, no code parsing.
- No business rules (e.g. do not compute the verdict — the backend does).

## K. Team ownership

- **Primary owner:** Member 1 (Frontend).
- **Collaborators:** Member 2 (API contract changes), Member 4 (report layout).
