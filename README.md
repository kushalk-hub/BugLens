# BugLens

**AI-powered defect investigation and fix verification platform.**

BugLens turns a bug report into an **evidence-backed investigation**: it gathers historical defects,
RCAs, and issue context; analyses the current repository; coordinates an AI investigation plan;
executes permitted tests; and produces a structured report that separates **confirmed evidence**,
**hypotheses**, and **unknowns**. A human always makes the final decision.

> **Status legend:** **Planned** · **Scaffolded** · **In Progress** · **Implemented**.
> **As of this README, BugLens is Scaffolded/Planned.** Folders and documentation exist; the only
> technical artifact is a first-draft shared contract layer and database schema. Nothing is claimed
> to work until it is run and tested.
>
> **Demo target (decided):** a 4-person, 4-day vertical slice that runs **on this laptop, no Docker
> required**. Runtime choices (see [`docs/decisions/0006-demo-runtime.md`](docs/decisions/0006-demo-runtime.md)):
> - **SQLite + FTS5 + in-process TF-IDF/RRF** instead of PostgreSQL + pgvector (same tables/enums).
> - **Deterministic heuristic planner** by default; a **real LLM via OpenRouter free tier** (no credit
>   card, ~20 req/min, 50 req/day) can be enabled with `LLM_PROVIDER=openrouter` + a key. Missing key
>   or offline → automatic fallback to the heuristic. No torch, no Ollama, no heavy installs.
> - **RCA + simulated Confluence** search from synthetic seeds (tagged SYNTHETIC); real Confluence
>   REST only if credentials are supplied.

---

## 1. Project overview

Given a bug report, BugLens is meant to:

1. Receive the bug (UI, API, or a Jira/GitHub webhook).
2. Retrieve similar historical defects, RCAs, and related context.
3. Identify the code locations most likely to be relevant.
4. Coordinate an investigation plan with an LLM (ranked hypotheses + ordered steps).
5. Execute **only permitted** analysis and test operations.
6. Collect real test results and supporting evidence.
7. Produce a structured investigation report.
8. Keep a **human reviewer in control** of anything that changes code.

## 2. Problem statement and target users

Bug investigation is slow and fragmented:

- **Hidden history** — a similar bug may already have been fixed, but the knowledge is buried in
  Jira, Confluence, PRs, or logs.
- **Reports don't point to code** — a bug description rarely names the responsible file or function.
- **LLMs can sound right while being wrong** — an AI root cause or patch can be convincing and wrong.
- **Proof needs execution** — reproducing a defect and checking a fix means running the right tests.
- **Reviewers need traceability** — every claim needs evidence attached.

**Target users:** developers investigating defects, QA/test engineers, engineering leads reviewing
recurring bugs, and evaluators/judges assessing a research-engineering prototype.

## 3. Project objectives and key features

**Objectives**

- One complete **vertical slice**: submit → investigate → test → evidence report.
- Never fabricate results; abstain honestly when evidence is missing.
- Keep a **human in the loop** for any code change or external write.
- Prefer **deterministic** code over LLM calls where possible.

**Key features** (all **Planned** unless noted)

| Feature | Description |
|---|---|
| Bug intake API | Validate and create an investigation from a bug report |
| Historical retrieval | Keyword + fuzzy + TF-IDF merged with RRF (SQLite FTS5 in the demo) |
| Repository analysis | Identify relevant files/symbols/tests (AST first) |
| AI investigation planner | Heuristic planner by default; real LLM optional (OpenRouter free tier) |
| Controlled test execution | Permitted `pytest` runs (subprocess + allow-list in the demo) |
| Structured report | Facts / hypotheses / unknowns + verification status |
| Integrations | RCA + simulated Confluence search; Jira/GitHub webhooks |
| Human review | Approval before any external write |

## 4. High-level architecture

BugLens is a **modular monolith** with a separately deployable React frontend.

```mermaid
flowchart LR
    U[User / Jira / GitHub] --> FE[React Frontend]
    FE -->|REST /api/v1| BE[FastAPI Backend]
    BE --> WF[Investigation Workflow<br/>ai/]
    WF --> RET[retrieval/]
    WF --> CI[code_intelligence/]
    WF --> AI[Planner<br/>heuristic or LLM]
    RET --> DB[(DB<br/>prod: PostgreSQL 16 + pgvector<br/>demo: SQLite + FTS5 + TF-IDF)]
    CI --> SBX[Test execution<br/>prod: Docker sandbox<br/>demo: subprocess + allow-list]
    CI --> REPO[(Sample Repository)]
    BE --> DB
    BE --> FE
```

> **Demo deviation:** for the on-laptop demo the database box is SQLite (FTS5 + TF-IDF scoring, same
> tables/enums) and the planner box is a **deterministic heuristic** (a real LLM can be switched in
> behind the same interface). See [`docs/decisions/0006-demo-runtime.md`](docs/decisions/0006-demo-runtime.md).

Full diagrams and the narrative live in [`docs/architecture/`](docs/architecture/README.md).

## 5. Technology stack

| Category | Technology |
|---|---|
| Frontend | React + Vite + TypeScript + Tailwind CSS |
| Backend | Python + FastAPI + Pydantic |
| AI workflow | LangGraph (product) — heuristic planner in the demo |
| LLM | OpenRouter (free tier) or Ollama — optional; not required for the demo |
| Embeddings | sentence-transformers (product) — TF-IDF in the demo |
| Database | PostgreSQL 16 + pgvector (product) — SQLite + FTS5 in the demo |
| Search | semantic + full-text + fuzzy + RRF (product) — FTS5 + TF-IDF + RRF in the demo |
| Code analysis | Python `ast`, tree-sitter where needed |
| Testing | pytest |
| Integrations | Jira, Confluence, GitHub (REST + webhooks); RCA + simulated Confluence in the demo |
| Execution | Docker sandbox (product) — subprocess + allow-list in the demo |

**Demo runtime on this laptop (decided): SQLite + FTS5 + TF-IDF scoring, deterministic heuristic
planner, RCA + simulated Confluence search. No Docker, no PostgreSQL, no Ollama, no torch.**
Rationale: [`docs/decisions/0006-demo-runtime.md`](docs/decisions/0006-demo-runtime.md).

## 6. Folder structure

```
BugLens/
├── README.md                 # this file
├── CONTRIBUTING.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── frontend/                 # Member 1 — React UI
├── backend/                  # Member 2 — FastAPI API + coordinator
├── ai/                       # Member 2 — LangGraph workflow, prompts, LLM client
├── retrieval/                # Member 3 — embeddings, hybrid search, integrations, webhooks
├── code_intelligence/        # Member 4 — repo analysis, parsing, test runner, evidence
├── database/                 # Member 3 — schema, migrations, seeds
├── shared/                   # ALL — contracts, enums, errors, examples
├── docs/                     # architecture, api, database, workflows, team, decisions
├── scripts/                  # developer utility scripts
├── tests/                    # cross-module / end-to-end tests
└── docker/                   # container definitions
```

See [`docs/architecture/README.md`](docs/architecture/README.md) for the design.

## 7. Responsibilities of all four team members

| Member | Role | Primary folders | Branch |
|---|---|---|---|
| **1** | Frontend Developer | `frontend/` | `feature/frontend` |
| **2** | Backend & AI Workflow | `backend/`, `ai/` | `feature/backend-ai` |
| **3** | Retrieval, Database & Integrations | `retrieval/`, `database/` | `feature/retrieval-integrations` |
| **4** | Code Intelligence & Testing | `code_intelligence/`, `tests/` | `feature/code-intelligence` |

**Demo workstreams (one lead each):**

| # | Workstream | Lead | Co-lead / support | Primary folders |
|---|---|---|---|---|
| 1 | Core Architecture — end-to-end workflow with FastAPI + React | Member 2 (API) | Member 1 (UI) | `backend/`, `frontend/` |
| 2 | Data & Retrieval Setup — hybrid search (Postgres+pgvector prod / SQLite+FTS5 demo) | Member 3 | Member 2 | `database/`, `retrieval/` |
| 3 | Basic Investigation Workflow — analyse bugs & identify code files | Member 4 | Member 2 | `code_intelligence/`, `ai/` |
| 4 | Evidence-Based Report — summaries with code context & findings | Member 2 (assembly) | Member 1 (UI), Member 4 (evidence) | `ai/`, `backend/`, `frontend/` |

The same table appears in each member folder's README.
Full details: [`docs/team/README.md`](docs/team/README.md) (single responsibilities file).

## 8. How the modules communicate

- The **frontend** talks only to the **backend** over HTTP JSON (`/api/v1/*`).
- The **backend** coordinates `retrieval`, `code_intelligence`, and `ai` by calling their **public
  functions** — never their internals.
- Every cross-module payload is a model from [`shared/api_contracts/`](shared/api_contracts/).
- `retrieval` owns the database; `code_intelligence` owns code/test evidence; `ai` owns the
  workflow and prompts; the backend assembles the report.

Conceptual interfaces and the workflow: [`docs/architecture/README.md`](docs/architecture/README.md)
and [`docs/workflows/investigation_workflow.md`](docs/workflows/investigation_workflow.md).

## 9. Development workflow

- `main` is protected and always runnable; work happens on feature branches.
- Conventional commits; one focused PR at a time; one peer review.
- Integrate one module at a time and run the full flow after each swap.
- Full process: [`docs/team/TEAM_WORKFLOW.md`](docs/team/TEAM_WORKFLOW.md) and
  [`CONTRIBUTING.md`](CONTRIBUTING.md).

## 10. Rules for adding new files

1. **Put code in the owning module's folder.** Don't create a new top-level folder without agreeing
   with the team (and documenting why in `docs/decisions/`).
2. **Cross-module types go in `shared/`**, not in a module.
3. **New endpoint** → `backend/app/api/` + a contract in `shared/api_contracts/` +
   `docs/api/API_CONTRACTS.md`.
4. **New table/column** → `database/schema.sql` + a migration + `docs/database/DATABASE_DESIGN.md`.
5. **New status/constant** → `shared/enums/status.py` first.
6. **Empty folders** hold a short `README.md` explaining their purpose.
7. Changing a shared contract or schema requires updating the docs **and** notifying the team.

## 11. Module READMEs

- [frontend/README.md](frontend/README.md)
- [backend/README.md](backend/README.md)
- [ai/README.md](ai/README.md)
- [retrieval/README.md](retrieval/README.md)
- [code_intelligence/README.md](code_intelligence/README.md)
- [database/README.md](database/README.md)
- [shared/README.md](shared/README.md)
- [docs/README.md](docs/README.md)

## 12. Current implementation status

| Area | Status | Notes |
|---|---|---|
| Folder structure | Implemented | All module folders and purpose READMEs exist |
| Documentation | Implemented | Architecture, API, DB, team, workflow docs written |
| `shared/` contracts | Scaffolded | Pydantic models + enums + errors as the frozen interface |
| `database/schema.sql` | Implemented | PostgreSQL schema + migrations (`0001`–`0004`); pgvector |
| Backend endpoints | Implemented (MVP) | Health, investigations, report |
| Frontend UI | Planned | Bug form → status → report |
| Retrieval | Implemented | pgvector + TF-IDF + pg_trgm + RRF; RCA + Confluence |
| AI planner | Implemented (offline) | Deterministic heuristic; real LLM optional |
| Code intelligence | Planned | AST index, `localize`, pytest run with allow-list |
| Test execution | Planned | Subprocess + allow-list (demo); Docker sandbox (product) |

> Retrieval, the database schema/migrations, and the backend MVP are implemented and verified
> against a live PostgreSQL + pgvector instance (32,758 ingested documents; vector index partially
> populated). See each module README for its own status.
