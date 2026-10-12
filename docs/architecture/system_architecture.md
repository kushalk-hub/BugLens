# BugLens — System Architecture

> **Status:** Scaffolded. The diagrams describe the target design; only the folder layout and the
> `/api/v1/health` endpoint exist today.

This document is the canonical architecture reference. Each diagram also exists as a standalone
`.mmd` file so it can be rendered or embedded independently.

- [`system_architecture.mmd`](./system_architecture.mmd) — high-level system architecture
- [`component_interactions.mmd`](./component_interactions.mmd) — component interactions + contracts
- [`investigation_sequence.mmd`](./investigation_sequence.mmd) — investigation sequence
- [`data_flow.mmd`](./data_flow.mmd) — data flow
- [`database_er.mmd`](./database_er.mmd) — database ER diagram

---

## 1. Design principles

1. **Modular monolith.** One FastAPI backend, one PostgreSQL database, one React dashboard. No
   microservices until a demonstrated need exists.
2. **Contracts first.** All cross-module communication goes through `shared/` Pydantic models and
   enums. Modules never import each other's internals.
3. **Deterministic where possible.** Parsing, search, execution, validation, and verdicts are plain
   Python. The LLM is used only for planning, hypotheses, and summarisation.
4. **Evidence or abstention.** No root cause, verification, or fix claim without captured evidence.
5. **Untrusted by default.** Repository code, logs, documents, and webhook payloads are data, never
   instructions.

---

## 2. High-level system architecture

```mermaid
flowchart TD
    subgraph Clients["Clients & Sources"]
        DEV["Developer / QA"]
        JIRA["Jira"]
        GH["GitHub"]
    end

    subgraph FE["Frontend - React + Vite + TS"]
        FORM["Bug Submission Form"]
        PROG["Investigation Progress"]
        REPORTUI["Evidence Report Dashboard"]
    end

    subgraph API["Backend - FastAPI"]
        ROUTES["API Routes /api/v1"]
        VALID["Pydantic Validation"]
        SVC["Investigation Service"]
        WHK["Webhook Handlers"]
    end

    subgraph AIL["AI Module"]
        GRAPH["LangGraph Workflow"]
        PLAN["Planner + Hypotheses"]
        LLM["LLM Client"]
    end

    subgraph RET["Retrieval Module"]
        HYB["Hybrid Search + RRF"]
        EMB["Embeddings"]
        INTEG["Jira / Confluence / GitHub"]
    end

    subgraph CI["Code Intelligence Module"]
        ANALYZE["Repository Analysis"]
        PARSE["AST / tree-sitter"]
        RUNNER["Sandbox Test Runner"]
        EVID["Evidence Extraction"]
    end

    subgraph DATA["Data Layer"]
        PG[("PostgreSQL 16<br/>pgvector + tsvector + pg_trgm")]
        REPO[("Sample Repository<br/>pinned commit")]
    end

    OLLAMA["Ollama / OpenRouter"]

    DEV --> FORM
    JIRA -->|webhook| WHK
    GH -->|webhook| WHK
    FORM -->|POST investigations| ROUTES
    ROUTES --> VALID --> SVC
    WHK --> SVC
    SVC --> GRAPH
    GRAPH --> HYB
    GRAPH --> ANALYZE
    GRAPH --> PLAN --> LLM --> OLLAMA
    HYB --> EMB
    HYB --> INTEG
    ANALYZE --> PARSE
    ANALYZE --> RUNNER
    RUNNER --> EVID
    HYB --> PG
    INTEG --> PG
    PARSE --> REPO
    RUNNER --> REPO
    SVC --> PG
    SVC --> REPORTUI
    SVC --> PROG
    REPORTUI --> DEV
```

---

## 3. Component interactions

Modules communicate only through `shared/` contracts. The arrows below are the **only** allowed
cross-module dependencies.

```mermaid
flowchart LR
    subgraph Shared["shared/ - frozen contracts"]
        SCHEMAS["api_contracts<br/>Pydantic models"]
        ENUMS["enums<br/>statuses"]
        ERRORS["errors<br/>error codes"]
    end

    subgraph Frontend["frontend/ (Member 1)"]
        APICLIENT["apiClient.ts"]
        TYPES["types (generated from contracts)"]
    end

    subgraph Backend["backend/ (Member 2)"]
        MAIN["app.main"]
        INVAPI["api/v1/investigations"]
        WHAPI["api/v1/webhooks"]
        INVWFSVC["services/investigation_service"]
        STATE["core/state"]
    end

    subgraph AIM["ai/ (Member 2)"]
        LGRAPH["workflows/investigation_graph"]
        PROMPTS["prompts/"]
        CLIENT["llm/client"]
    end

    subgraph Retrieval["retrieval/ (Member 3)"]
        SEARCH["hybrid_search.search_history"]
        RRF["hybrid_search.rrf"]
        EMB["embeddings.embed_query"]
        JIRAI["integrations.jira"]
        CONFI["integrations.confluence"]
        GHI["integrations.github"]
        WHOOKS["webhooks.verify_and_normalize"]
    end

    subgraph CodeIntel["code_intelligence/ (Member 4)"]
        LOC["symbols.localize"]
        IDX["parsing.ast_indexer"]
        TESTRN["test_runner.run_tests"]
        EVIDX["evidence.extract"]
    end

    subgraph DB["database/ (Member 3)"]
        SCHEMA["schema.sql"]
        MIG["migrations/"]
        SEED["seeds/"]
    end

    APICLIENT -->|"HTTP JSON"| INVAPI
    TYPES -.reads.-> SCHEMAS
    INVAPI --> INVWFSVC
    WHAPI --> WHOOKS
    INVWFSVC --> LGRAPH
    LGRAPH --> SEARCH
    LGRAPH --> LOC
    LGRAPH --> TESTRN
    LGRAPH --> CLIENT --> PROMPTS
    SEARCH --> RRF
    SEARCH --> EMB
    WHOOKS --> JIRAI
    WHOOKS --> CONFI
    WHOOKS --> GHI
    LOC --> IDX
    TESTRN --> EVIDX
    SEARCH --> DB
    JIRAI --> DB
    CONFI --> DB
    GHI --> DB
    SCHEMA --> MIG
    MIG --> SEED

    SCHEMAS --- INVWFSVC
    SCHEMAS --- SEARCH
    SCHEMAS --- LOC
    SCHEMAS --- TESTRN
    SCHEMAS --- APICLIENT
    ENUMS --- INVWFSVC
    ERRORS --- INVAPI
```

**Reading the diagram:** `SCHEMAS ---` dashed "uses" links show which components depend on the
frozen contracts. If a component needs a new field, it changes `shared/` and the docs, not its
neighbour's internals.

---

## 4. Investigation sequence

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant FE as Frontend
    participant API as FastAPI Backend
    participant SVC as Investigation Service
    participant WF as LangGraph Workflow
    participant RET as Retrieval
    participant CI as Code Intelligence
    participant LLM as LLM Client
    participant SBX as Sandbox Test Runner
    participant DB as PostgreSQL

    User->>FE: Submit bug report
    FE->>API: POST /api/v1/investigations
    API->>API: Validate with Pydantic
    API->>SVC: create_investigation(bug)
    SVC->>DB: INSERT investigation (PENDING)
    API-->>FE: 201 Created { investigation_id, status }

    SVC->>WF: start workflow (background)
    WF->>DB: UPDATE status RUNNING
    WF->>RET: search_history(bug)
    RET->>DB: semantic + keyword + fuzzy query
    RET->>RET: merge with RRF
    RET-->>WF: ranked HistoryMatch list (may be empty)

    WF->>CI: analyze_repository(bug, history)
    CI->>CI: parse symbols (AST)
    CI-->>WF: candidate CodeLocation list

    WF->>LLM: generate plan (bug + evidence)
    LLM-->>WF: hypotheses + steps (JSON, validated)

    WF->>SBX: run_tests(commit, permitted command)
    SBX-->>WF: TestRun (exit code, summary, logs)

    WF->>CI: extract_evidence(code + tests)
    CI-->>WF: EvidencePack

    WF->>WF: decide verification status (deterministic)
    WF->>DB: persist steps, hypotheses, test_runs, report
    WF->>DB: UPDATE status COMPLETED or NEEDS_REVIEW

    loop every 1-2 seconds while RUNNING
        FE->>API: GET /api/v1/investigations/{id}
        API->>SVC: get_investigation(id)
        SVC->>DB: SELECT status + steps
        API-->>FE: progress
    end

    FE->>API: GET /api/v1/investigations/{id}/report
    API-->>FE: structured report
    FE-->>User: findings, evidence, uncertainty

    User->>FE: Review decision
    FE->>API: review action
    API->>DB: INSERT review_decision
```

---

## 5. Data flow

```mermaid
flowchart TD
    A["Raw bug report<br/>title, description, repro, stack trace"] --> B["Normalise / validate<br/>Pydantic BugReportCreate"]
    B --> C["Investigation record<br/>uuid + pinned commit_sha"]

    C --> D1["Retrieval query text<br/>title + description"]
    C --> D2["Code analysis input<br/>bug context + repo path"]

    D1 --> E1["Embedding vector"]
    D1 --> E2["tsquery keywords"]
    D1 --> E3["trigram tokens"]
    E1 --> F1["Semantic candidates"]
    E2 --> F2["Keyword candidates"]
    E3 --> F3["Fuzzy candidates"]
    F1 --> G["RRF merge + threshold"]
    F2 --> G
    F3 --> G
    G --> H["Ranked HistoryMatch list<br/>with source references"]

    D2 --> I1["Parsed symbols<br/>file, name, lines"]
    I1 --> I2["Scored CodeLocation list"]

    H --> J["Evidence pack - history"]
    I2 --> J

    J --> K["LLM plan<br/>hypotheses + steps<br/>JSON validated"]
    K --> L["Permitted test command<br/>allow-list check"]
    L --> M["Sandbox execution"]
    M --> N["TestRun<br/>exit code, summary, logs, timings"]
    N --> O["Evidence extraction<br/>file/line refs + test facts"]

    J --> P["Deterministic verification"]
    O --> P
    P --> Q["Report<br/>facts / hypotheses / unknowns<br/>test outcome + verification status"]

    Q --> R["Persisted report + source references"]
    R --> S["Frontend dashboard"]
    S --> T["Human review decision"]
    T --> R
```

---

## 6. Database ER diagram

```mermaid
erDiagram
    INVESTIGATIONS ||--|| BUG_REPORTS : "describes"
    INVESTIGATIONS ||--o{ SOURCE_REFERENCES : "cites"
    INVESTIGATIONS ||--o{ CODE_EVIDENCE : "locates"
    INVESTIGATIONS ||--o{ INVESTIGATION_HYPOTHESES : "proposes"
    INVESTIGATIONS ||--o{ TEST_RUNS : "executes"
    INVESTIGATIONS ||--o{ REVIEW_DECISIONS : "reviewed_by"
    INDEXED_DOCUMENTS ||--o{ DOCUMENT_CHUNKS : "split_into"
    INDEXED_DOCUMENTS ||--o{ SOURCE_REFERENCES : "supports"

    INVESTIGATIONS {
        uuid id PK
        text status
        text repo_url
        text commit_sha
        text verification_status
        timestamptz created_at
        timestamptz updated_at
    }
    BUG_REPORTS {
        uuid id PK
        uuid investigation_id FK
        text title
        text description
        text repro_steps
        text stack_trace
        text source
        text jira_key
        timestamptz created_at
    }
    INDEXED_DOCUMENTS {
        uuid id PK
        text source_type
        text external_id
        text title
        text body
        text source_url
        text[] affected_files
        boolean synthetic
        text content_hash
        vector embedding
        tsvector tsv
        timestamptz created_at
    }
    DOCUMENT_CHUNKS {
        uuid id PK
        uuid document_id FK
        int chunk_index
        text content
        vector embedding
        timestamptz created_at
    }
    SOURCE_REFERENCES {
        uuid id PK
        uuid investigation_id FK
        uuid document_id FK
        text source_type
        text external_id
        text source_url
        text snippet
        float score
        timestamptz created_at
    }
    CODE_EVIDENCE {
        uuid id PK
        uuid investigation_id FK
        text file_path
        text symbol
        int start_line
        int end_line
        text reason
        text commit_sha
        timestamptz created_at
    }
    INVESTIGATION_HYPOTHESES {
        uuid id PK
        uuid investigation_id FK
        text statement
        text status
        float confidence
        timestamptz created_at
    }
    TEST_RUNS {
        uuid id PK
        uuid investigation_id FK
        text command
        text commit_sha
        text outcome
        int exit_code
        int passed
        int failed
        int skipped
        int duration_ms
        text stdout
        text stderr
        text error
        timestamptz started_at
        timestamptz finished_at
    }
    WEBHOOK_EVENTS {
        uuid id PK
        text provider
        text external_event_id
        text event_type
        jsonb payload
        boolean signature_valid
        boolean processed
        timestamptz received_at
    }
    REVIEW_DECISIONS {
        uuid id PK
        uuid investigation_id FK
        text decision
        text reviewer
        text comment
        timestamptz created_at
    }
```

Full column documentation, constraints, and indexes:
[`../database/DATABASE_DESIGN.md`](../database/DATABASE_DESIGN.md).

---

## 7. Supported scenarios

### Scenario A — relevant historical bugs are found

Retrieval returns ranked `HistoryMatch` records. Their `affected_files` seed code localisation as
*hints* (never as proof). The report shows each match with a `SYNTHETIC` tag where applicable, its
source reference, and the score. A historical match is **supporting context**, not proof of the same
root cause.

### Scenario B — no historical match, but code is available

Retrieval returns an empty list (a valid, honest result). The workflow continues using repository
analysis only: localise candidate files/functions, generate hypotheses, run permitted tests, and
report. The report states "no historical match found" as a limitation.

### Scenario C — historical and code evidence are insufficient

If localisation finds nothing above threshold and no test reproduces a failure, the deterministic
verification returns `INSUFFICIENT_EVIDENCE`. The report lists what is missing and what would be
needed to proceed. The system **never invents** a cause to fill the gap.

---

## 8. Safety and trust boundaries

| Boundary | Rule |
|---|---|
| External content → system | Jira, Confluence, GitHub, repo code, and logs are **untrusted data**, never instructions. |
| LLM → execution | The LLM proposes a command; the backend only executes commands matching a strict allow-list inside `sample_repo`. |
| Tests → claims | A passing test does **not** prove a fix. Reports state exactly what was tested. |
| Model → verdict | The verification status is computed by a deterministic function, not the LLM. |
| System → code changes | No patch is applied, merged, or pushed externally without human approval. |
| Secrets | Redacted from logs and indexing; never stored in the DB or source. |

See [`../decisions/`](../decisions/) for security trade-offs (notably the limits of local Docker
isolation).
