# BugLens — Four Member Responsibilities (one file)

Four members, four ownership areas, one shared contract layer. This is the **single reference file**
for who owns what. Read with [`TEAM_WORKFLOW.md`](TEAM_WORKFLOW.md) and
[`../../CONTRIBUTING.md`](../../CONTRIBUTING.md).

---

## 1. Quick reference

| Member | Role | Primary folders | Branch |
|---|---|---|---|
| **1** | Frontend Developer | `frontend/` | `feature/frontend` |
| **2** | Backend & AI Workflow | `backend/`, `ai/` | `feature/backend-ai` |
| **3** | Retrieval, Database & Integrations | `retrieval/`, `database/` | `feature/retrieval-integrations` |
| **4** | Code Intelligence & Testing | `code_intelligence/`, `tests/` | `feature/code-intelligence` |

**Shared folders** (`shared/`, `docs/`, `tests/`, root config) require coordination — see section 6.

## 2. Responsibility table

| Member | Role | Main deliverables | Depends on | Shared files to coordinate |
|---|---|---|---|---|
| **1** | Frontend Developer | Bug form, dashboard, status view, report UI, API client, TS types | Backend API + contracts | `shared/api_contracts`, `docs/api/API_CONTRACTS.md` |
| **2** | Backend & AI Workflow | FastAPI endpoints, validation, coordinator, workflow, prompts, LLM client, report assembly | Retrieval + code intelligence outputs | `shared/`, `docker-compose.yml`, `.env.example` |
| **3** | Retrieval, Database & Integrations | Schema, embeddings, hybrid search + RRF, Jira/Confluence/GitHub, webhooks | Sample repo file names (from M4) | `database/schema.sql`, `shared/enums` |
| **4** | Code Intelligence & Testing | Repo analysis, parsing, localisation, test execution, evidence, e2e tests | Sample repo + default test command | `sample_repo/` (own repo), `tests/` |

## 3. Demo workstreams

The demo is split into four workstreams. Each has one **lead** (accountable) and **co-leads/support**
(named contacts for the shared edges). The same table appears in each member folder's README.

| # | Workstream | Lead | Co-lead / support | Primary folders |
|---|---|---|---|---|
| 1 | **Core Architecture** — end-to-end workflow design with FastAPI + React | Member 2 (API) | Member 1 (UI) | `backend/`, `frontend/` |
| 2 | **Data & Retrieval Setup** — PostgreSQL + pgvector (product) / SQLite + FTS5 (demo), hybrid search | Member 3 | Member 2 | `database/`, `retrieval/` |
| 3 | **Basic Investigation Workflow** — analyse bug reports and identify relevant code files | Member 4 | Member 2 | `code_intelligence/`, `ai/` |
| 4 | **Evidence-Based Report** — investigation summaries with code context and findings | Member 2 (assembly) | Member 1 (UI), Member 4 (evidence) | `ai/`, `backend/`, `frontend/` |

**How the four workstreams connect (the demo flow):**

```
[1] Core Architecture           (Member 2 API + Member 1 UI)
        │  submit bug, poll status, render report
        ▼
[2] Data & Retrieval Setup      (Member 3)   ──► historical matches + affected_files
        ▼
[3] Basic Investigation Workflow (Member 4)  ──► relevant code files + test evidence
        ▼
[4] Evidence-Based Report       (Member 2 assembly + Member 1 UI + Member 4 evidence)
```

**Per-member workstream focus**

| Member | Leads | Supports |
|---|---|---|
| 1 | Workstream 1 (React UI), Workstream 4 (report UI) | — |
| 2 | Workstream 1 (FastAPI), Workstream 4 (assembly) | Workstream 3 (AI orchestration) |
| 3 | Workstream 2 (data + retrieval) | Workstream 1 (data access), Workstream 3 (`affected_files`) |
| 4 | Workstream 3 (analysis + tests) | Workstream 4 (code/test evidence) |

---

## 4. Member 1 — Frontend

**Owns:** `frontend/`

**Responsible for**
- Bug submission form.
- Investigation dashboard.
- Investigation status display (polling).
- Evidence report interface.
- API client and frontend types.
- Loading and error states.

**Boundary:** the frontend communicates **only** with FastAPI. It must never connect directly to
PostgreSQL, call Jira/GitHub with private credentials, or hold backend secrets.

**Detailed README:** [`../../frontend/README.md`](../../frontend/README.md).

---

## 5. Member 2 — Backend & AI Workflow

**Owns:** `backend/`, `ai/`

**Responsible for**
- FastAPI endpoints.
- Request validation and response models.
- Investigation coordination.
- LangGraph workflow.
- AI prompt management and LLM calls (heuristic default; OpenRouter optional).
- Report assembly and error handling.

**Boundary:** the backend coordinates modules but does not duplicate their internal implementation.
It calls their public functions and uses `shared/` models.

**Detailed READMEs:** [`../../backend/README.md`](../../backend/README.md),
[`../../ai/README.md`](../../ai/README.md).

---

## 6. Member 3 — Retrieval, Database & Integrations

**Owns:** `retrieval/`, `database/`

**Responsible for**
- PostgreSQL data model documentation and schema (SQLite demo adaptor, ADR-0006).
- Embedding and indexing workflows.
- Hybrid search.
- Historical bug retrieval.
- Jira integration and webhooks.
- Confluence retrieval.
- GitHub integration and webhooks.

**Boundary:** returns ranked historical evidence with source references; never presents similarity
as proof, and never renders reports or parses code.

**Detailed READMEs:** [`../../retrieval/README.md`](../../retrieval/README.md),
[`../../database/README.md`](../../database/README.md).

---

## 7. Member 4 — Code Intelligence & Testing

**Owns:** `code_intelligence/`, `tests/`

**Responsible for**
- Repository discovery.
- Source-code parsing.
- Function and class identification.
- Relevant code localisation.
- Test discovery and execution.
- Collection of test results.
- Structured code evidence.
- Cross-module / end-to-end tests.

**Boundary:** captures real evidence; never runs arbitrary/LLM-supplied commands and never decides
the verdict.

**Detailed READMEs:** [`../../code_intelligence/README.md`](../../code_intelligence/README.md),
[`../../tests/README.md`](../../tests/README.md).

---

## 8. Shared ownership

| Area | Owner of record | Change rule |
|---|---|---|
| `shared/` contracts | everyone | update model + `docs/api/API_CONTRACTS.md`, notify team |
| `database/schema.sql` | Member 3 | migration + `docs/database/DATABASE_DESIGN.md` + review |
| `docker-compose.yml`, `.env.example` | Member 2 | proposal via PR |
| `docs/` | everyone | update the doc matching your change |
| `README.md`, `CONTRIBUTING.md` | everyone | small edits via PR |

## 9. Conflict prevention

1. Never change a contract field without updating the contract docs.
2. Never add a DB column without a migration and a design-doc update.
3. Never import another module's internal file — use its documented public surface.
4. If a change touches two owners, pair on it in one PR.
5. Blocker lasting more than 30 minutes → say so in the team channel.