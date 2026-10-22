# BugLens AI — Master Specification

> **Canonical source of truth for BugLens architecture.** This file supersedes
> `BugLens_Full_Project_Blueprint (2).md`, `task_distribution.md`,
> `BugLens_Complete_Beginner_Guide (1).md`, and `research/MASTER_BugLens.md` where they disagree.
>
> **Date:** 2026-10-21 · **Status:** **Phase 2 — the evidence-backed fix loop.** The demo phase
> closed on 2026-10-16; the system is substantially built and verified. **§8 has been rewritten to
> reflect the verified state** — the previous "nothing is built yet" status was stale and misled
> every downstream reader.
>
> **The current phase** delivers patch generation, change-impact analysis, a graphical repository
> view, and a draft-PR human-review flow. The scope, the contracts and the acceptance demonstration
> are frozen in **[`docs/PHASE2_PM_DECISIONS.md`](PHASE2_PM_DECISIONS.md)**; the evidence behind
> them is in **[`docs/wayfinder/BUGLENS_NEXT_PHASE_WAYFINDER.md`](wayfinder/BUGLENS_NEXT_PHASE_WAYFINDER.md)**
> and its four research audits.
>
> **Derived from:** [`decisions/`](decisions/) · [`PHASE2_PM_DECISIONS.md`](PHASE2_PM_DECISIONS.md)
> · [`wayfinder/`](wayfinder/)
>
> ⚠️ **The `research/` evidence base referenced by earlier revisions of this document is not
> present in this repository.** The decisions it supported are preserved as the decision
> tables below and in the ADRs under [`decisions/`](decisions/). Where a claim below rests on
> a research document that no longer exists, it is marked as such rather than silently
> re-cited.

---

## 1. Project overview

BugLens is an AI-assisted **bug intelligence, testing, and bug-solving** system. It links a reported
defect to everything known about it — duplicates, prior fixes, affected code, relevant tests,
regressions — and hands a developer or coding agent a **verified, cited** context pack.

Two planes:

| Plane | What it does |
|---|---|
| **A — Bug Intelligence** | Ingests issues, finds duplicates and regressions, retrieves historical evidence, produces cited context packs |
| **B — Testing / Solving Intelligence** | Indexes the repository, localises the defect, generates and **executes** tests, delegates patch generation, validates |

BugLens **never replaces Jira and never replaces the coding agent.** It supplies history and judgment
around both, and it **never writes to production without a human approving it**.

---

## 2. Problem statement

1. Teams file the same defect twice because keyword search misses meaning.
2. Triage is slow — nobody knows the priority, component, or assignee.
3. Nobody can say what is risky in a given release.
4. Coding agents fix code without knowing past causes, duplicates, or regressions.
5. Defects recur because the fix shipped without a regression test that would have caught it.

---

## 3. Why this problem exists

Measured, not assumed. Full evidence in `research/sections/05a–05c`.

- Duplicate detection's best-controlled study found a **2011 IR method beat every recent deep-learning
  method by 22.3% RR@10**, and that the graph method's structural edges *hurt* its own text-only
  variant (`research/sections/39_40` §5.10).
- **70.35% of regression bugs require project-specific knowledge**; only 7.50% are understandable
  from programming knowledge alone (ICSE 2026, DOI `10.1145/3744916.3773182`).
- Removing the coverage-feedback loop from the best test-generation system costs **26.3 points** of
  coverage, 60.3% → 34.0% (CoverUp, DOI `10.1145/3729398`).
- Only **~42.2%** of GitHub issues carry a developer-entered link to the fixing commit — **and the
  absence is severity-biased: 15% of blockers vs 63% of minors**.

---

## 4. Target users

| User | Need |
|---|---|
| **QA engineer** | Is this a duplicate? Which previous defect is this? |
| **Triage / release manager** | What is risky in this release, and why? |
| **Developer mid-fix** | Has this been fixed before? What broke? Which tests cover this? |
| **Coding agent** (Rovo Dev, Codex, Claude Code) | Give me the history before I touch anything |
| **Engineering manager** | Which components keep regressing? |

---

## 5. System goals

1. **Cited evidence, structurally emitted.** The harness emits the identifier *it* retrieved. The
   model never authors an identifier.
2. **Deterministic facts beat model inference.** Anything computable is computed, not guessed.
3. **Every claim is traceable** to a Jira issue, a commit, a diff, or a coverage report.
4. **Suggest, never destroy.** Nothing consequential happens without human approval.
5. **Prove it with numbers.** Every capability ships with the measurement that justifies it.
6. **Smallest architecture that proves the value**, in that order.

---

## 6. Non-Goals

- Not a Jira replacement. Not a coding agent. Not an APM/observability product.
- No microservices, no Kubernetes, no message bus, no second database, no custom vector store.
- No fine-tuned model. No auto-closing issues. No auto-assigning people.
- No semantic knowledge graph, no GraphRAG, no LLM-extracted relationships. *(§12)*
- No autonomous merge or deploy. Ever. *(§19)*

---

## 7. Core product capabilities

### 7.1 Bug Intelligence
Duplicate detection · regression detection (fixed-then-reopened) · related-bug retrieval ·
historical-fix retrieval · release-risk scorecard with per-factor breakdown · log-signature-to-bug
matching · triage suggestion with an abstain path · evidence-cited Q&A · component suggestion.

### 7.2 Testing Intelligence
Repository index (tree-sitter) · bug→file/function localisation · affected-file ranking ·
coverage instrumentation · existing-test discovery · **missing-regression-test detection** ·
coverage-guided test generation · test execution · reproduction-test generation · test scoping.

### 7.3 Bug Solving / Fix Assistance
Fix-plan generation from **actual historical diffs**, not just resolution comments · candidate patch
via a **delegated** coding agent (never our own) · patch validation by executing the repo's own test
suite in a sandbox · **change-impact analysis** — which other modules the change touches, with
direct and transitive impact distinguished · regression warning from the fix→release→reopen chain ·
**draft PR for human review**, with the evidence attached.

> **Phase 2 delivers this chain end to end.** The workflow is: locate the defect in real code →
> assemble a cited context pack → hand it to a delegated agent in a sandbox → receive a candidate
> diff → validate it by executing the repository's own tests at a pinned revision → report the
> change's dependency impact → open a **draft** PR for human review. See
> [`PHASE2_PM_DECISIONS.md` §4](PHASE2_PM_DECISIONS.md).

### 7.4 Human Review
Review queue for every AI suggestion · accept/reject with a stored decision · decisions feed
threshold tuning · four mandatory approval boundaries (§19).

---

## 8. Current system status

> **Read this section before believing any other document.** This section was **verified against a
> live repository and a live server on 2026-10-20** at commit `69fcf66`. The previous version of
> this section (dated 2026-10-07) said *"Nothing in this system is built yet."* — that was true
> when written and **stale thereafter**. It misled every subsequent reader, including the agents
> that planned Phase 2. Treat the table below as authoritative over any older status claim.
>
> Full evidence, with `path:line` citations for every row, is in
> [`docs/wayfinder/BUGLENS_NEXT_PHASE_WAYFINDER.md`](wayfinder/BUGLENS_NEXT_PHASE_WAYFINDER.md) §3
> and its four research audits under `docs/wayfinder/research/`.

| Status | Meaning | Count |
|---|---|---|
| **Implemented and verified** | Working code, with observed evidence | **~14 subsystems** |
| **Implemented but unverified** | Code exists; behaviour not established (usually needs Postgres or Docker) | **4** |
| **Partially implemented** | Some required behaviour present; the missing parts are named | **6** |
| **Failing** | An existing check demonstrably fails | **6** |
| **Missing** | Required implementation has no supporting code | **12** |
| **Blocked** | Cannot be completed because of an identified dependency | **4 environmental gates** |
| **Proposed** | Designed and documented, not built | ~10 subsystems |
| **Future / declined** | Deliberately declined — see §26 | 4 items |

`D:\BugLens` is a **working modular monolith**: a git repository with a FastAPI backend, a React
frontend, a PostgreSQL schema with 12 tables and 5 migrations, **212 passing backend tests**, a
green frontend build, and a real end-to-end investigation that has been executed and inspected.

### 8.1 Verified working today

| Subsystem | Evidence |
|---|---|
| HTTP API — **10 operations** | verified from `openapi.json` on a live server: health · POST/GET investigations · report · graphify (html/meta/report) · metrics · search · webhooks |
| Investigation pipeline — **7 stages** | live run: `submit → retrieve → localize → plan → graph → tests → report`, each with a status and a summary |
| **Real test execution** | genuine `pytest` run captured: `pytest tests/test_blueprints.py -q`, exit 0, 2 passed, stdout, exit code, timestamps |
| **Graphify integration** | live run returned a **114 385-byte** HTML page; meta = `origin: graphify-labs`, 19 files / 118 symbols / 184 edges |
| **Deterministic localisation** | 5 `CodeLocation`s across 3 files, with real line ranges and matched-term reasons |
| **LLM provenance** | `llm_calls` recorded: provider, model, latency, prompt/completion tokens, success |
| **Model-vs-deterministic labelling** | steps report `source=llm · model · latency` vs `deterministic template · reason` |
| **Hybrid retrieval** | pgvector cosine ⊕ `ts_rank` ⊕ `pg_trgm` → weighted RRF (k=60) — real code, but Postgres was not running, so it is **unverified** |
| **Honest degradation** | `embedding_backend`, `reranker`, `origin`, per-retriever `failures` and `sources_unavailable` all distinguish "did not run" from "found nothing" |
| **Frontend** | `npm run build` → `tsc -b && vite build` clean; `npx vitest run` → **16 files / 69 tests** pass |
| **Backend suite** | `pytest backend/tests ai/tests retrieval/tests code_intelligence/tests shared/tests tests -q` → **212 tests, 0 failures, 5 skipped**, 17.6 s |

### 8.2 The defects that Phase 2 must fix

| # | Defect | Evidence |
|---|---|---|
| D1 | **The verdict cannot be anything but `NEEDS_REVIEW`.** `verification_status` is written `None` once at creation and never again; the report returns `record.verification_status or NEEDS_REVIEW`. `VERIFIED` and `NOT_VERIFIED` are **unreachable, and there is no verification function at all** | `backend/app/services/investigation_service.py:196, 758` |
| D2 | **Nothing is pinned to a revision.** `SAMPLE_REPO_COMMIT_SHA` is read by **zero** Python code; `commit_sha` is `""` on every run and `null` on every report | `backend/app/repositories/investigation_repository.py:428`; `shared/api_contracts/models.py:209` |
| D3 | **The fixture has no fixed revision.** `sample_repo` has one commit (`82d6feb buggy-baseline`); the BL-001 fix exists only as an **uncommitted working-tree diff** | `git -C sample_repo status --short`; `git -C sample_repo log --oneline` |
| D4 | **Retrieval is disabled by the project's own default.** The code is Postgres-only (`retrieval/db.py:65-71`) but `.env` sets `DATABASE_URL=sqlite://…`, so the plane is off — while the report says *"No historical matches found."* with `ok: true` | `.env`; `retrieval/db.py:65-71`; live `POST /api/v1/search` |
| D5 | **The corpus and the repository describe different applications.** 500 seeded documents are a "shop" domain; `sample_repo` is "tinyroute"; **0** overlapping file paths — so a historical match can never seed localisation of the analysed code | `database/seeds/seed_documents_full.json` |
| D6 | **Test execution has no isolation.** `env=os.environ.copy()` hands the analysed repository's code the orchestrator's API keys, as root, with unrestricted network. `docker/sandbox.Dockerfile` does not exist | `code_intelligence/test_runner/runner.py:54-61` |
| D7 | **The code graph is never persisted.** No `code_nodes`, `code_edges`, `coverage_map` or `graph_version`; Graphify's edges are never loaded into the database | `database/schema.sql` (12 tables) |
| D8 | **A test can be deleted, skipped or edited and the suite still exits 0** — so an exit-code verdict cannot distinguish "the fix works" from "the proof was removed" | `code_intelligence/test_runner/runner.py:42-46, 65-72` |
| D9 | **The citation contract is not enforced.** `facts`/`hypotheses`/`unknowns` are free-form `list[str]`, so a model can state a non-existent `file:line` and it is persisted and shown as a fact | `shared/api_contracts/models.py:199-204`; `backend/app/services/evidence_service.py` |
| D10 | **`ruff check .` fails with 102 errors**; there is **no CI**; the demo is **not reproducible from a clean checkout** (`.env` is git-ignored; 16.2 MB of Graphify output is untracked and not git-ignored) | `ruff check .`; `D:\BugLens\.github` does not exist |

### 8.3 Not built, and why that is a decision rather than an accident

| Subsystem | Status | Notes |
|---|---|---|
| Patch generation (`PatchAgent` + OpenHands SDK) | **Missing** | The seam is approved (§20.3.5) and the SDK is on PyPI, but it requires Python ≥3.12 and this project is on 3.11.7. **Phase 2 delivers it** |
| Change-impact / blast radius | **Missing** | The recursive SQL is already specified at `TECHNICAL_ARCHITECTURE.md:247-263`. **Phase 2 delivers it** |
| Draft PR to GitHub | **Missing** | No target remote exists. **Phase 2 delivers it**, gated on an approved fixture repository |
| Context pack artefact | **Missing** | The report is a *rendering*, not a versioned, citable artefact (§7.1 promises one) |
| Duplicate detection · regression detection · log-signature matching · triage-with-abstain · release-risk scorecard · citation verification | **Missing** | 7 of the 8 historical-intelligence capabilities of §7.1 do not exist. Deferred to a later phase behind the measurement programme |
| Coverage instrumentation → `coverage_map` | **Missing** | `MASTER.md` §20.3.6 calls it the first Plane-B build item. Deferred — it is an *input*, and it needs the coverage chain first |
| Missing-regression-test detection | **Missing** | The flagship capability of §7.2. Deferred behind coverage + history |
| `tree-sitter` parsing · personalised PageRank · structural chunking | **Missing** | Approved as FINAL in §20.3.3, but the implementation uses Python `ast`. Phase 2 restores them as P1 |
| LangGraph orchestration with checkpointing | **Missing** | The pipeline is a straight-line function on FastAPI `BackgroundTasks`. `DEC-015-langgraph.md`, cited at §29, does not exist. Deferred — with the alternative of amending this document to describe what exists |
| MCP read-only server | **Missing** | §10.1 |
| Global sensemaking over the full corpus | **Future** | Deliberately declined — see §26 |
| Semantic KG / GraphRAG | **Future / declined** | `research/knowledge-graph-feasibility.md` |
| Code structure graph beyond 1-hop | **Future** | `research/knowledge-graph-bug-testing-research.md` |
| Component dependency graph | **Future** | Requires build-graph extraction — a separate project |

---

## 9. End-to-end workflow

> **Phase 2 adds four stages to the pipeline: `propose` → `verify` → `impact` → `review`.** The
> seven demo stages (`submit → retrieve → localize → plan → graph → tests → report`) are preserved.
> The expanded workflow, with the evidence each stage consumes and produces, is in
> [`PHASE2_PM_DECISIONS.md` §4](PHASE2_PM_DECISIONS.md).

```mermaid
flowchart TD
  A[Bug reported] --> B{Plane A:<br/>Bug Intelligence}
  B --> C[Duplicate + regression<br/>+ similar bugs]
  B --> D[Historical fixes · commits · releases]
  C --> E[Evidence harness emits<br/>RETRIEVED identifiers]
  D --> E
  E --> F[Context Pack<br/>cited, versioned]
  F --> G{Plane B:<br/>Testing / Solving}
  G --> H[Repository index:<br/>tree-sitter + PageRank]
  H --> I[Localise: affected<br/>files + functions]
  I --> J[Coverage + existing tests]
  J --> K{Missing regression<br/>test?}
  K -- yes --> L[Generate test]
  K -- no --> M
  L --> N[SANDBOX:<br/>execute repo's own tests]
  N --> O[Deterministic verdict<br/>PASS/FAIL - never the LLM]
  O --> P[Fix plan from<br/>historical diffs]
  P --> Q[Delegate patch to<br/>coding-agent SDK]
  Q --> N
  O --> R{Human review queue}
  R -- accept --> S[Jira comment /<br/>draft PR]
  R -- reject --> T[Decision stored,<br/>threshold retuned]
  S --> U[Developer merges]

  subgraph Phase2["Phase 2 - the evidence-backed fix loop"]
    P1[Context Pack built<br/>from located code + evidence] --> P2[Delegated agent<br/>in a sandbox]
    P2 --> P3[Candidate DIFF<br/>agent never runs tests]
    P3 --> P4[Verify: re-run the SAME<br/>command at candidate revision]
    P4 --> P5[Test-integrity guard<br/>target test ran, passed,<br/>not skipped or modified]
    P5 --> P6[Change-impact report<br/>direct vs transitive]
    P6 --> P7[DRAFT PR<br/>evidence attached]
  end
```

---

## 10. Architecture

### 10.1 Overall

```mermaid
flowchart LR
  subgraph Sources
    J[Jira REST + webhooks]
    G[GitHub REST + git clone]
    L[Raw logs]
    R[Target repository]
  end

  subgraph Ingestion["Ingestion (deterministic)"]
    IJ[JiraClient]
    IG[GitHub client]
    IL[Log parser → signatures]
    IR[Repo indexer:<br/>tree-sitter + PageRank]
  end

  subgraph Store["PostgreSQL 16 — single source of truth"]
    REL[(relational tables)]
    VEC[(pgvector)]
    FTS[(tsvector + pg_trgm)]
    EDG[(issue_edges + code_edges<br/>provenance-carrying)]
    COV[(coverage_map)]
  end

  subgraph Retrieval["Retrieval — Plane A"]
    HY[Hybrid: vector ⊕ BM25 → RRF]
    RR[Cross-encoder rerank]
  end

  subgraph Localize["Localisation — Plane B"]
    PR[PageRank re-rank]
    LL[LLM: file + function]
  end

  subgraph Exec["Sandbox — trust boundary"]
    SB[Hardened container<br/>own test runner only]
  end

  subgraph Surface
    CP[Evidence harness<br/>→ Context Pack]
    AG[LangGraph agent]
    UI[Dashboard]
    MCP[MCP server — read-only]
  end

  J --> IJ --> REL
  G --> IG --> REL
  L --> IL --> REL
  R --> IR --> REL & EDG & COV
  REL & VEC & FTS --> HY --> RR
  EDG -.1-hop, cited.-> RR
  COV --> Localize
  HY --> PR --> LL
  RR & LL & COV --> CP
  CP --> AG
  CP --> UI
  AG --> SB
  SB --> CP
  CP --> MCP
  CP -->|human approves| J
```

### 10.2 Plane A — Bug Intelligence

```mermaid
flowchart LR
  N[New issue] --> C[Clean + embed]
  C --> H1[pgvector top-K]
  C --> H2[tsvector top-K]
  C --> H3[Stack-trace Jaccard boost]
  H1 & H2 --> RRF[RRF merge]
  RRF --> XR[Cross-encoder rerank<br/>top 20–30 only]
  H3 --> THR[Threshold decision]
  XR --> THR
  THR --> DUP[duplicate_suggestion]
  THR --> REG[Regression flag<br/>fixed→reopened]
  XR --> TRI[kNN vote → triage<br/>with abstain path]
  REG & DUP & TRI --> E[Evidence harness]
  E --> CP[(Context Pack)]
```

**Invariants:** rerank only the top 20–30 (latency). Threshold is a *versioned policy value*, and every
suggestion records the policy snapshot that produced it. `inferred_*` edges never enter a pack
without their evidence identifier.

### 10.3 Plane B — Testing / Solving

```mermaid
flowchart TD
  A[Clone repo @ SHA] --> B[tree-sitter parse<br/>defs + refs]
  B --> C{root_node.has_error?}
  C -- yes --> D[Warn + fall back to<br/>line-window chunking]
  C -- no --> E[Structural chunks<br/>cAST-style, 800–1200 tok]
  D --> F[Embed into pgvector]
  E --> F
  B --> G[File dependency graph]
  G --> H[Personalised PageRank<br/>seeded by ticket files]
  F & H --> I[Hybrid rank:<br/>semantic ∧ structural]
  I --> J[Affected files + functions]
  J --> K[Coverage map + existing tests]
  K --> L[Bug had a<br/>regression test?]
  L -- no --> M[Generate test]
  L -- yes --> N[Reuse pattern]
  M & N --> O[SANDBOX]
  O --> P[pytest/mvn/npm —<br/>the repo's own runner]
  P --> Q{PASS / FAIL}
  Q --> R[Deterministic result object]
  R --> S[Fix plan from prior diffs]
  S --> T[Delegate to agent SDK]
  T --> O
  R --> U[Human review]
```

**Invariants:** the test runner is the repo's own. The LLM never decides pass/fail. Node code that
writes to Postgres must be idempotent (LangGraph re-runs side effects on resume).

### 10.4 Repository context flow

```mermaid
sequenceDiagram
  participant I as Indexer
  participant TS as tree-sitter
  participant P as Postgres
  participant Q as Query
  I->>I: git clone @ pinned SHA
  I->>TS: parse each source file
  TS-->>I: defs, refs, byte offsets
  I->>I: build file dependency graph
  I->>I: personalised PageRank
  I->>P: code_nodes, code_edges,<br/>chunk embeddings, graph_version=SHA
  Q->>P: vector top-K + BM25
  Q->>P: PageRank prior for the same nodes
  Q->>Q: blend → top affected files/functions
  Q-->>Q: cite file:line as evidence_id
```

### 10.5 Agent loop

```mermaid
flowchart LR
  A[understand] --> B[retrieve]
  B --> C[localise]
  C --> D[generate]
  D --> E[verify — deterministic]
  E -- fail, budget left --> B
  E -- fail, budget spent --> F[report unverified]
  E -- pass --> G[package + cite]
  G --> H[(review queue)]
```

**Fixed nodes. Python decides the route; the model decides only content.** `recursion_limit` set low
(≈25). The `verify` node is pure Python over state, so it is unit-testable with no LLM call.

### 10.6 Sandbox boundary

```mermaid
flowchart TB
  subgraph Host["TRUST BOUNDARY — orchestrator host, no credentials"]
    API[FastAPI]
    LLM[LLM client — holds the key]
    ORCH[Job queue]
    POLICY[Policy engine:<br/>tool allowlist, limits, timeouts]
  end

  subgraph SBX["UNTRUSTED — sandbox host, disposable"]
    subgraph C["Hardened container"]
      RW[read-only base<br/>+ overlay upperdir]
      WORK["/workspace (rw copy)"]
      TMP[tmpfs /tmp]
      PY[python, pytest — untrusted]
      REPO[cloned repo — untrusted]
      EGRESS[internal net +<br/>domain allowlist]
    end
  end

  subgraph Out["External — egress-proxy allowlisted only"]
    PYPI[pypi.org · files.pythonhosted.org]
  end

  API --> ORCH --> POLICY
  LLM -.calls out, never into.-> ORCH
  POLICY -->|create 1 container per task| C
  C --> EGRESS --> PYPI
  C -.results only: stdout, exit code,<br/>coverage report.-> ORCH
  C -.NEVER.-> Host
  ORCH -->|human-approved only| GH[GitHub / Jira]
```

**The single most important property: long-lived credentials live in the orchestrator, never in the
sandbox.** The LLM is called from the orchestrator; sandboxed code cannot reach the key.

### 10.7 Human approval flow

```mermaid
stateDiagram-v2
  [*] --> AI_RECOMMENDATION
  AI_RECOMMENDATION --> VERIFIED_MACHINE: sandbox test run<br/>deterministic verdict
  VERIFIED_MACHINE --> HUMAN_REVIEW: packaged with citations
  HUMAN_REVIEW --> REJECTED: reviewer rejects
  HUMAN_REVIEW --> APPROVED: reviewer accepts
  REJECTED --> [*]: decision stored → threshold retuned
  APPROVED --> JIRA_WRITE: comment only
  APPROVED --> DRAFT_PR: patch + tests + results
  DRAFT_PR --> [*]: human merges — never automated
  JIRA_WRITE --> [*]
```

---

## 11. Repository intelligence

**Representation:** a set of provenance-carrying rows in the existing PostgreSQL database. No graph
database, no separate store.

| Node | Key | Source |
|---|---|---|
| `file` | `repo:path` | filesystem walk |
| `function` / `class` | `repo:path::symbol` + byte offsets | tree-sitter |
| `test` | `repo:path::test_name` | tree-sitter + test framework discovery |
| `commit` | `repo:sha` | `git log` |
| `pr` | `repo:pr#` | GitHub API |
| `release` | existing table | tag containment |

| Edge | Derivation | Tier |
|---|---|---|
| `commit modifies file` | `git diff --name-only` | **Observed** |
| `commit modifies function` | diff hunks → enclosing AST node | **Derived** |
| `test covers line` | coverage run | **Observed** |
| `bug fixed_by commit` | issue key in commit message | **Observed, partial** |
| `bug fixed_by pr` | `closed_by_pull_requests` | **Observed** |
| `commit authored_by developer` | git author | **Observed** |
| `def_use` | tree-sitter intra-procedural data flow | **Derived** (≈0.88 recall ceiling) |

**Explicitly not built:** full static call graphs (≈12% of real edges missed; CodexGraph OOM'd on
43/300 instances); component dependency graphs; LLM-extracted relationships.

**Build trigger:** full reindex after every merge/rebase/pull, plus a 24-hour staleness floor.
Renames and moves are what incremental schemes handle worst.

---

## 12. Knowledge graph / graph layer

> **Decision: a deterministic edge table. Not a semantic knowledge graph. Not a graph database.**

The two research documents behind this decision — and the ADR recording it
(`DEC-019-knowledge-graph.md`) — are **not present in this repository**. The decision itself stands,
and the reasoning is preserved in the limit table below: the measured findings (1-hop maximum,
≥2 hops measured harmful, no LLM-extracted edges) are the substance, and they are recorded here
rather than re-cited to a missing file.

**Its exact role:** supply *typed, cited facts* to the context pack.

**Its limits — all measured, not assumed:**

| Limit | Evidence |
|---|---|
| 1 hop maximum; ≥2 hops measured **harmful** | RepoGraph's own 2-hop ablation: **26.00% vs a 27.33% no-graph baseline** |
| Hard token budget (~2–3k) | 13k→50k context *lowered* resolve rate 1.96→1.22 |
| No semantic KG, ever | LLM triple hallucination 0.48–0.70 at 8B; relational claims P=0.092 |
| Not a graph database | 34B-node Neo4j ceiling is irrelevant at 10⁵; the cost is a second datastore for nothing |
| Not used for test selection | Google's measurement: proximity to a change is **anti-correlated** with breakage (peak at distance 5–10) |
| Not used to rank duplicate candidates | Best-controlled study found graph edges *hurt* |

**Two hard rules:**
1. **Provenance on every edge** — `source`, `observed_at`, `graph_version` (repo SHA), `confidence`,
   `evidence_id`.
2. **Coverage disclaimer on every graph-derived answer.** Absence of an edge is not evidence of
   absence. AetherLog's documented root-cause failure was the answer being *absent from the graph*.

---

## 13. Testing architecture

**Workflow:** `Understand → Localise → Find-or-Generate test → Execute → Observe → Report`

| Step | Owner | Mechanism |
|---|---|---|
| Understand | System | retrieved issue evidence |
| Localise | System | hybrid retrieval ∧ PageRank prior; LLM names file + function |
| Find existing tests | System | coverage map + tree-sitter test nodes |
| **Missing-test detection** | System | fix commit touched a test file? does that test cover the changed lines? (`none`/`partial`/`covered`) |
| Generate | **LLM** | coverage-guided: measure → select uncovered → prompt → re-measure |
| **Execute** | **Deterministic** | the repo's own runner (pytest/mvn/npm) in the sandbox |
| Observe | **Deterministic** | exit code, stdout, coverage delta, fail-before/pass-after |
| Report | System | cited result object |

**AI is used where it adds value** (code understanding, test authoring). **Deterministic tooling decides
everything measurable** (did it pass, did coverage move, did the bug reproduce).

**Missing-test detection is the flagship capability** — no published method exists and no base rate is
published. It is cheap, it is measurable, and it needs coverage + git, not a graph.

**Order of construction:** coverage instrumentation first (it is an input, not a feature) → missing-test
detection → coverage-guided generation → scoping.

---

## 14. Bug-solving architecture

| Level | Meaning | BugLens position |
|---|---|---|
| 1 | Diagnosis only | ✅ **Default.** Always available. **Working today** |
| 2 | Fix plan from historical diffs | ✅ **Target.** Cheap, high value |
| 3 | Candidate patch | ✅ **Delegated**, sandboxed, never merged by us. **Phase 2 delivers** |
| 4 | Patch + tests + executed validation | ✅ **Target.** Deterministic verdict. **Phase 2 delivers** — with the test-integrity guard that makes the verdict falsifiable |
| 5 | Draft PR for human review | ✅ **Phase 2 delivers.** Requires the approval gate, which Phase 2 also delivers |
| 6 | Autonomous merge / deploy | ❌ **Out of scope permanently** |

> **The boundary that matters:** level 4 is where the product's credibility is won or lost. A
> candidate patch that turns the suite green proves nothing if the test was deleted, skipped or
> edited. `VERIFIED` therefore requires **a specific test, at a specific revision, that actually
> ran and actually passed** — see
> [`PHASE2_PM_DECISIONS.md` §5.3](PHASE2_PM_DECISIONS.md).

**The bug-solver is not ours.** Patch generation is delegated to a first-party coding-agent SDK
(§20.2). BugLens supplies the context, runs the tests, and reports the verdict.

---

## 15. Agent architecture

| Role | Framework | Why |
|---|---|---|
| **Orchestration** | **LangGraph 1.2.12** (MIT) | Exact pin per `DEC-015`. Fixed nodes; Python decides the route. Checkpoints at super-step boundaries give demo-day crash recovery |
| **Retrieval / triage** | plain Python + pgvector | No framework needed |
| **Patch generation** | **PatchAgent protocol → OpenHands SDK** (MIT) | OSS harness with native Docker sandbox, REST API, active development. Python ≥3.12 required |

**Rules:** `recursion_limit` ≈ 25 · every Postgres-writing node is **idempotent** (LangGraph re-runs side
effects before a checkpoint on resume) · MCP tools are read-only · tools never accept ticket text as
instructions.

⚠️ **Python version:** OpenHands SDK requires Python ≥3.12. The project currently targets 3.11.
**Recommendation: upgrade to 3.12.** Fallback: `smolagents` (Python ≥3.10) if the upgrade is blocked.

---

## 16. Sandbox architecture

**The sandbox is a security boundary, not a convenience.** Untrusted code includes the cloned repo and
the generated patch.

| Tier | Posture |
|---|---|
| **Hackathon minimum** | Hardened Docker **on a throwaway host or dedicated VM** — never a laptop, never shared CI |
| **Production default** | **gVisor (`runsc`)** — one daemon line, one flag per container, second independent boundary |
| **Arbitrary third-party repos, live installs** | **Remote VM or Firecracker-class microVM** |

**Non-negotiable flags:** `--read-only` · `--user 65534:65534` · `--cap-drop=ALL` ·
`--security-opt=no-new-privileges:true` · `--security-opt=seccomp=builtin` · `--pids-limit=512` ·
`--memory=4g --memory-swap=4g` (equal ⇒ no swap) · `--cpus=2` · `--cgroupns=private` ·
`--init` · `--tmpfs /tmp:rw,noexec,nosuid,nodev,size=1g` · `--network=<internal>`

**Never:** `--privileged` · mount `/var/run/docker.sock` · `--pid/net/ipc/cgroupns=host` ·
`--cap-add=SYS_ADMIN` · `seccomp=unconfined`.

**Rules:** one container per task, **never reused after a timeout** · wall-clock kill enforced
**host-side** · overlay upperdir so the host checkout is never mutated · **no credentials in the
sandbox** · egress allowlist enforced at a proxy, with the metadata address blocked.

**Residual risk we accept:** a kernel exploit on a hardened-Docker host is still a host compromise.
This is exactly why the hackathon posture requires a disposable host, and why production moves to gVisor
or a VM.

---

## 17. Data model

### Existing (designed, not built)
`projects` · `releases` · `jira_issues` · `issue_comments` · `issue_embeddings` · `clusters` ·
`issue_clusters` · `duplicate_suggestions` · `triage_suggestions` · `error_signatures` · `log_events` ·
`alerts` · `code_links` · `risk_predictions` · `ml_models` · `settings` · `llm_cache` · `issue_search_view`

### New — plane A
```sql
CREATE TABLE issue_edges (
  src_issue_key text NOT NULL REFERENCES jira_issues(key),
  edge_type     text NOT NULL,   -- same_component | fixed_by | reopens | duplicate_of
  dst_ref       text NOT NULL,   -- issue key, commit sha, component, release, signature id
  source        text NOT NULL,   -- observed_jira | observed_git | derived_rules
  observed_at   timestamptz NOT NULL DEFAULT now(),
  extractor     text, confidence real,
  evidence_id   bigint,          -- FK to the retrieved chunk justifying an inferred edge
  PRIMARY KEY (src_issue_key, edge_type, dst_ref)
);
```

### New — plane B
```sql
CREATE TABLE code_nodes (
  id        bigserial PRIMARY KEY,
  repo      text NOT NULL,
  kind      text NOT NULL,   -- file|function|class|test|commit|pr|release
  key       text NOT NULL,
  loc       jsonb,           -- {start_byte,end_byte,start_line,end_line}
  UNIQUE (repo, kind, key)   -- duplicate-node prevention
);
CREATE TABLE code_edges (
  src_id bigint REFERENCES code_nodes(id),
  edge_type text NOT NULL,    -- modifies|def_use|covers|fixed_by|in_release|authored
  dst_id bigint REFERENCES code_nodes(id),
  source text NOT NULL,       -- observed_git|derived_ts|coverage_run
  graph_version text NOT NULL,-- git SHA of the indexed tree
  observed_at timestamptz NOT NULL DEFAULT now(),
  confidence real, evidence_id text,
  PRIMARY KEY (src_id, edge_type, dst_id)
);
CREATE TABLE coverage_map (
  test_node_id bigint REFERENCES code_nodes(id),
  repo text NOT NULL, run_id text NOT NULL,
  start_line int, end_line int, hits int,
  PRIMARY KEY (test_node_id, run_id, start_line, end_line)
);
CREATE TABLE sandbox_runs (
  run_id uuid PRIMARY KEY, task_id text NOT NULL,
  repo text NOT NULL, repo_sha text NOT NULL,
  image text NOT NULL, cmd text NOT NULL,
  exit_code int, timed_out bool NOT NULL DEFAULT false,
  stdout_tail text, coverage_delta jsonb,
  started_at timestamptz NOT NULL, finished_at timestamptz NOT NULL
);
```

`UNIQUE (repo, kind, key)` is the duplicate-node guard. `graph_version` makes staleness **detectable
rather than silent**. `sandbox_runs` is the audit trail proving what actually executed.

---

## 18. Evidence and provenance

**Two-part citation contract:**
1. The **retrieval harness** emits the identifier of the document *it* retrieved.
2. The **LLM never authors an identifier** — it selects from what it was given.

This is a generation-contract change, not a prompt tweak. Vanilla RAG citation precision is measured at
**2.0–19.8%** when the model is asked to cite.

| Claim type | Provenance carrier |
|---|---|
| Retrieval result | `evidence_id` → chunk / issue key / commit sha / coverage run |
| Graph edge | `source`, `confidence`, `graph_version`, `evidence_id` |
| Verdict | `sandbox_runs` — command, image, exit code, coverage delta |
| Policy | every decision records the **policy snapshot** that produced it |

**Report citation correctness and coverage together.** A system with 42% correctness at 75% coverage is
not "42% trustworthy" — it is wrong on 58% of what it covers.

---

## 19. Human-in-the-loop

The system distinguishes three things, and never conflates them:

| Class | Meaning | Example |
|---|---|---|
| **AI recommendation** | Model output, unverified | "This looks like a duplicate of PAY-1821" |
| **Verified machine result** | Produced by deterministic tooling | "The test suite failed with exit 1; these lines lost coverage" |
| **Human-approved action** | A person clicked accept | "Jira comment posted" / "draft PR opened" |

**Mandatory approval at exactly four boundaries:**

1. **Jira write-back** — comment only, never field mutation, never auto-close
2. **Creating test files** in the target repository
3. **Creating a patch or draft PR**
4. **Any merge** — and merge is never performed by BugLens at all

**Every rejection is stored** and feeds threshold retuning. An abstention is a first-class outcome, not
a failure — the triage module logs its flag rate.

---

## 20. Tech stack

### 20.1 Confirmed (already decided by this project's own documents)
Python 3.11 · FastAPI · Pydantic · PostgreSQL 16 · pgvector · `tsvector` + `pg_trgm` ·
sentence-transformers (multilingual) · cross-encoder rerank · RRF · Gemini/Claude via an `LLMClient`
wrapper · Jira REST v3 + webhooks · GitHub REST · Docker Compose · pytest ·
**LangGraph 1.2.12 + langchain 1.4.3** (`DEC-015`) · React + Vite + Tailwind · MCP (FastMCP) ·
Drain3/regex for logs · `similar_edges` → superseded by `issue_edges`

### 20.2 Recommended (chosen by this research)
| Component | Choice | Status | Reason |
|---|---|---|---|
| **Repo parsing** | **tree-sitter + `tree-sitter-language-pack`** | **FINAL** | 305–372 pre-compiled grammars, MIT, sub-ms/file. Every production system in the literature uses it; the one true-static-call-graph attempt OOM'd on 43/300 instances |
| **Structural ranking** | **networkx personalised PageRank**, reimplemented | **FINAL** | BSD-3. Reimplements aider's published repo-map method (~150 lines) using its Apache-2.0 `tags.scm` queries. No agent-CLI dependency on the critical path |
| **Chunking** | tree-sitter structural chunks where the parse succeeds; **sliding-window fallback on `ERROR` nodes** | **FINAL** | cAST's +4.3 Recall@5 is on code→code; on **NL→code** (our case) it is +0.7–1.1, and a 144-cell controlled study found sliding-window wins on aggregate. Measure both; ship structural, fall back on parse failure |
| **Patch generation** | **`PatchAgent` protocol → OpenHands SDK** (MIT) | **FINAL** | OSS harness with native Docker sandbox, REST API, active development. Python ≥3.12 required — recommend upgrading from 3.11 |
| **Patch agent (fallback)** | `smolagents` (MIT) | **CONDITIONAL** | Use only if the Python 3.12 upgrade is blocked. Python ≥3.10. Less turnkey for patch generation — requires custom tool wiring |
| **LLM provider** | OpenRouter (OpenAI-compatible) + Ollama (local) | **FINAL** | Provider-independent. OpenRouter for cloud, Ollama for air-gap. Both via LiteLLM or direct API |
| **Sandbox** | Hardened Docker → **gVisor** → **remote VM** | See §20.3.7 | Containers are not a security boundary, by Google/Microsoft/AWS's own statements |
| **Coverage** | repo-native (`pytest-cov` / `JaCoCo` / `c8`) | **FINAL** | The input to three capabilities; CoverUp's ablation puts 26.3 pts behind it. Never impose our own coverage tool |
| **Structural search** | `ast-grep-py` (MIT) | **CONDITIONAL** | Verification/refactor steps only, not indexing |
| **Model for edge extraction** | **None — zero LLM-extracted graph edges** | **FINAL** | 0.48–0.70 hallucination at 8B; relational claims as bad as P=0.092 |

### 20.3 Final system & technical decisions

#### 20.3.1 Decision principles

Applied in order. A later principle never overrides an earlier one; when two conflict, the earlier wins.

1. **Evidence before inference.** Anything computable is computed. No LLM-extracted relationships.
2. **Deterministic before agent.** The test runner decides pass/fail. The model decides content, never route.
3. **Reuse before rebuild.** A mature tool exists for it; use it.
4. **Smallest thing that proves the value.** One database, one agent loop, one sandbox.
5. **Isolation is operator-controlled.** The security boundary is a property of the deployment, never
   something an agent or end user can switch off.
6. **Cite what you retrieved.** The harness emits the identifier; the model never authors one.

#### 20.3.2 System architecture decisions

| # | Decision | Status | Rationale |
|---|---|---|---|
| A1 | **Modular monolith**: one FastAPI app, one PostgreSQL database, one browser UI, one MCP process, one separately-runnable evaluation workspace | **FINAL** | No second datastore has earned its cost. Splitting would add deployment for no measured gain |
| A2 | **Two planes over one store.** Plane A (Bug Intelligence) is MVP-CORE; Plane B (Testing/Solving) is HACKATHON-STRETCH | **FINAL** | Plane A is proven by the existing evidence base; Plane B is the new bet |
| A3 | **Evidence harness sits between retrieval and every consumer** — UI, MCP, agent | **FINAL** | Single place where identifiers are emitted and verified. Prevents citation drift across surfaces |
| A4 | **One shared `PatchAgent` protocol**; OpenHands SDK is the primary shipped implementation | **FINAL** | Removes an entire product surface while keeping the seam for a second provider |
| A5 | **Orchestrator and sandbox are physically separate hosts** | **FINAL** | An escape is survivable if the control plane and its keys are elsewhere |
| A6 | **Evaluation is a first-class workspace**, outside `tests/`, callable against a frozen policy + frozen corpus | **FINAL** | Without it, no capability claim is falsifiable |

#### 20.3.3 Repository intelligence decisions

`Choice → Status → Role → Why → Feasibility`

| Area | Choice | Status | Role | Why | Feasibility |
|---|---|---|---|---|---|
| Snapshot | **Full clone, pinned to a SHA** | **FINAL** | Source of all facts; SHA is `graph_version` | Reproducibility. A partial clone would forfeit the git history Plane A/B both need | Trivial; one command |
| Parsing | **tree-sitter + `tree-sitter-language-pack`** | **FINAL** | Defs, refs, byte offsets | 305–372 grammars, MIT, sub-ms/file, works on a broken repo | Trivial; `pip install` |
| Symbols | **`tags.scm`-style def + ref queries** | **FINAL** | File/function/class/test nodes | Aider's Apache-2.0 queries — legally reusable, no name-resolution needed | Low; harvest and adapt |
| Chunking | **Structural where parse succeeds; sliding-window on `ERROR`** | **FINAL** | Embedding units | NL→code gain from AST chunking is under 1 recall point; silent garbage on a broken parse is worse | Low; ~50 lines |
| Embeddings | **Existing sentence-transformers model into pgvector** | **FINAL** | Semantic recall over chunks | Already a project dependency; do not introduce a second model | Zero new work |
| Ranking | **Personalised PageRank over the file dependency graph** | **FINAL** | Structural prior, blended with semantic score | *"what is structurally central and connected"* is what text retrieval cannot express | Low; ~150 lines, networkx |
| Git history | **`git log --name-status` at index time** | **FINAL** | `commit→file`, authorship, release membership | Deterministic, complete, free | Trivial |
| Coverage | **Repo-native tool, normalized into `coverage_map`** | **FINAL** | `test→line` edges | Load-bearing for 3 capabilities. Imposing our own tool would fail on non-Python repos | Low; read the XML/JSON report |
| Dependencies | **None** | **REJECTED** | — | Requires build-graph extraction. Facebook rejected it for scale; a separate project | Infeasible here |
| Call graph | **Not built** | **REJECTED** | — | ~12% of real edges missed (static analysis is 0.88-recall); CodexGraph OOM'd on 43/300 | Disproportionate cost |
| LSP / pyright | **Deferred, flag-gated** | **POST-HACKATHON** | Binding-resolved find-references | Localisation needs *ranking*, not *resolution*. Crawls the workspace, needs Node | Deferred behind a timeout |

#### 20.3.4 Graph / Graphify decisions

> **Are we actually using a graph? Yes — but only as two relational tables with provenance columns.
> Not a knowledge graph. Not a graph database. Not Graphify.**

| Question | Answer |
|---|---|
| What graph? | `issue_edges` (plane A) and `code_nodes` + `code_edges` (plane B) — ordinary rows with a `kind` discriminator |
| Entities | `issue` (existing table), `component`, `release`, `commit`, `pr`, `file`, `function`, `class`, `test` |
| Edges | `modifies` · `def_use` · `covers` · `fixed_by` · `in_release` · `authored` · `same_component` · `reopens` · `duplicate_of` |
| Stored where | **PostgreSQL.** No new store |
| Who produces edges | Deterministic jobs: git, tree-sitter, coverage. **No LLM** |
| Who consumes | Evidence harness (appends cited edges to the context pack); PageRank ranking |
| **What it influences** | Context-pack evidence · structural ranking prior · missing-test detection · fix-plan retrieval |
| **What it does NOT influence** | Duplicate ranking · test selection · merge decisions · any human-approval gate |

**Graphify — CONDITIONAL for change-impact analysis.** `Graphify-Labs/graphify` is real (Apache-2.0,
v0.9.80, active, ~125k stars). It provides deterministic AST-derived code edges (`--code-only`),
reverse traversal via `query`/`explain`/MCP BFS/DFS, a Python API, and an MCP server. **Two gaps must
be filled:** (1) no native test-to-code edges — build a post-processing step using `calls` edges + path
conventions; (2) no git SHA recording — wrap indexing to capture `git rev-parse HEAD`. **Status:
CONDITIONAL for change-impact / blast-radius analysis only.** NOT the system of record — our PostgreSQL
`code_nodes`/`code_edges` tables remain canonical. Graphify feeds into our tables; it does not replace them.

**No graph database.** Neo4j CE's 34-billion-node ceiling is ~5 orders of magnitude above our workload,
so the usual "too small" argument does not apply — and we still do not need one, because traversal at
10⁵–10⁶ edges over a B-tree-indexed adjacency table is microseconds. The argument is not scale; it is
that a second datastore would cost a JVM, a second backup/restore story, and a cross-database
consistency problem **in exchange for nothing**.

#### 20.3.5 Agent decisions

> **BugLens orchestration ≠ Coding agent ≠ Test runner ≠ Human decision.** Four different things.

| Role | Owned by | Status | Boundary |
|---|---|---|---|
| Orchestration | **A straight-line Python pipeline** on FastAPI `BackgroundTasks` — *not* LangGraph | **AMENDED — see §8.2 and §28** | LangGraph with checkpointing is deferred; the current pipeline completes and is honest. `DEC-015-langgraph.md` does not exist |
| Retrieval & triage | Plain Python + pgvector | **FINAL** | No agent framework involved |
| **Patch generation** | **`PatchAgent` protocol → OpenHands SDK** (MIT) | **FINAL — Phase 2 delivers it** | OSS harness with native Docker sandbox. Python ≥3.12, or `smolagents` (≥3.10) as the fallback (§20.3.5) |
| **Test execution** | The repo's own runner | **FINAL / invariant** | The only producer of pass/fail |
| **Change impact** | Reverse traversal over `code_edges` | **FINAL — Phase 2 delivers it** | For the *reviewer*. Never for test selection (§20.3.6) |
| Decision | A human | **FINAL** | Four approval boundaries (§20.3.9) |

**Where the external coding agent begins and ends:** it receives a workspace path, a bug statement, and
the cited context pack. It returns a diff. **It never runs tests** (we do, deterministically, and feed
the verdict back), **never touches Jira**, **never commits or pushes**, and **never merges**. Its
output is a candidate patch subject to human review.

**Verified SDK reality (checked against PyPI, 2026-10-21):**

| Package | Version | `requires-python` | Role |
|---|---|---|---|
| `openhands-sdk` | **1.57.0** | **`>=3.12`** | The approved primary implementation |
| `smolagents` | **1.26.0** | `>=3.10` | The approved fallback — works on this project's Python 3.11.7 with no upgrade |
| `openhands` (CLI) | 1.16.0 | `>=3.12.*` | The CLI, not the SDK |
| `opencode` | — | — | **Not a Python package.** Not a candidate for a `PatchAgent` implementation |
| ~~"PyAgent"~~ | — | — | **Not on PyPI at all.** Rejected — see §20.3.12 |

**Verified OpenHands SDK surface (2026-10-21):** `DockerWorkspace(server_image=..., platform=...)` is
a context-managed container; `Conversation(agent=..., workspace=..., callbacks=[...])` →
`.send_message(text)` → `.run()` → `.close()`; `workspace.execute_command(cmd)` returns
`.exit_code` and `.stdout`; **`RemoteWorkspace.gitDiff(path)` is the patch output channel**;
`ApplyPatchTool` is bound to the workspace root and rejects absolute and path-escaping references —
a built-in safety property worth citing rather than re-implementing.

**Why OpenHands SDK over the alternatives** — the deciding factor is that it is the only OSS harness
combining a clean Python library API, native Docker sandboxing, a REST server for remote invocation,
active development, and proven SWE-bench performance:

| | OpenHands SDK | smolagents | Pydantic AI | mini-swe-agent |
|---|---|---|---|---|
| Licence | MIT | MIT | MIT | MIT |
| Python | ≥3.12 | ≥3.10 | ≥3.11 | ≥3.10 |
| Docker sandbox | **Native** (`DockerWorkspace`) | Yes (`executor_type`) | Via workspace | Via Docker |
| Library API | **Yes** (Python + REST) | Yes | Yes | Partial (CLI-first) |
| Patch fit | **Excellent** | Good | Good | Moderate |
| Stars | ~1.2k | ~13k | ~10k | ~6.9k |

- `smolagents` → **CONDITIONAL**: use only if the Python 3.12 upgrade is blocked. Less turnkey for
  patch generation — requires custom tool wiring. **Verified available on Python ≥3.10, so it is the
  no-upgrade path (U7).**
- ~~**PyAgent**~~ → **NOT IDENTIFIABLE — and not on PyPI.** Fragmented across 10+ unrelated
  projects; no single identifiable coding agent harness; the PyPI artefact is a 1 KB dead stub. The
  name resolves to an SNMP client, a test framework and a task-runner, none of which is a coding
  agent. **Do not build on this name.** The approved agent is the **OpenHands SDK**.
- ~~**Open Code SDK**~~ → **NOT A PYTHON PACKAGE.** `opencode` does not exist on PyPI (verified
  2026-10-21); it is a TypeScript/Node CLI, not a `PatchAgent` implementation. It is a *harness this
  agent session happens to run inside*, not a library BugLens can embed. **Do not try to install it
  as a dependency.**

#### 20.3.6 Testing decisions

**Repository-native verification harness** — not "pytest as the architecture." The harness has five
layers, each using the repo's own tooling:

| Layer | Tool | Produces |
|---|---|---|
| 1. Existing tests | repo's own runner (pytest/mvn/npm) | pass/fail **per test**, via the runner's own report format (JUnit XML for pytest) |
| 2. Build / typecheck | repo's own build (tsc/mypy/gradle) | build success/failure |
| 3. Agent-generated tests | LLM-generated, labeled `agent_generated_test` | new test files (lower-trust) |
| 4. Coverage | repo-native tool (`pytest-cov`/`JaCoCo`/`c8`) | `coverage_map` rows |
| 5. Frozen / hidden evaluation | frozen policy + frozen corpus | evaluation metrics |
| **6. Test integrity** | the same runner + a content hash of each target test file at the baseline revision | **whether the proof itself still exists** — did the target test run, pass, and go unmodified? |

**The repo's own runner is the only producer of pass/fail.** The LLM never decides pass/fail.

> **Layer 6 is new in Phase 2, and it is what makes layer 1's verdict falsifiable.** A suite that
> exits 0 is not evidence that a fix works: `pytest` also exits 0 when the target test was
> **deleted**, **skipped**, or **edited to always pass**. A verdict derived from the exit code alone
> therefore cannot distinguish "the fix works" from "the proof was removed". `VERIFIED` must
> therefore require a **specific test, at a specific revision, that actually ran and actually
> passed** — the full contract is in
> [`PHASE2_PM_DECISIONS.md` §5.3](PHASE2_PM_DECISIONS.md), and it is the acceptance test for the
> phase.

| Capability | Owner | Status | Note |
|---|---|---|---|
| **Test discovery** | System | **FINAL** | Coverage map + tree-sitter test nodes |
| **Coverage measurement** | System (repo-native tool) | **FINAL** | Normalized into `coverage_map`. **The first Plane-B build item** — it is an input, not a feature |
| **Missing regression-test detection** | System | **FINAL — flagship** | Did the fix commit touch a test file? Does that test cover the changed lines? `none`/`partial`/`covered`. No published method or base rate exists |
| **Test generation** | **LLM**, coverage-guided | **FINAL** | Measure coverage → select uncovered → prompt → re-measure. 26.3 pts of the reference result sit behind this loop |
| **Test execution** | **Deterministic** | **FINAL / invariant** | Repository-native verification harness (5 layers above). `sandbox_runs` records command, image, exit code, coverage delta |
| **Test evaluation** | **Deterministic** | **FINAL / invariant** | **The LLM is never the final judge.** Fail-before/pass-after is measured, not asserted |
| **Test selection / prioritisation** | **System** | **REJECTED as graph-driven** | Google's own data: proximity to a change is **anti-correlated** with breakage (peak at distance 5–10); a shared-directory heuristic performed indistinguishably from random. Coverage + execution history is the correct basis |
| **Patch validation** | System | **FINAL** | Re-run the same suite against the patched tree; compare fail-before/pass-after |

#### 20.3.7 Sandbox decisions

**These are not the same, and pretending otherwise would be the actual error.**

| Boundary | On-ground | Production | Status |
|---|---|---|---|
| **Runtime** | Hardened Docker | **gVisor (`runsc`)** | **FINAL → FINAL** |
| **Host** | **Disposable VM** | Dedicated node, no credentials, no SSH keys | **FINAL → FINAL** |
| **Filesystem** | `--read-only` base + overlay upperdir; `/workspace` writable copy; `tmpfs /tmp` | Same | **FINAL → FINAL** |
| **Network** | Internal Docker network + egress-proxy domain allowlist; metadata address blocked | Same + resolver-level allowlist (defeats DNS exfiltration) | **FINAL → FINAL** |
| **Credentials** | **None in the sandbox.** The LLM is called from the orchestrator | Same, enforced at the egress proxy | **FINAL → FINAL** |
| **Resources** | `--memory=4g --memory-swap=4g --cpus=2 --pids-limit=512 --ulimit nofile=1024` | Same, plus cgroup monitoring | **FINAL → FINAL** |
| **Lifetime** | Host-side wall-clock kill; **one container per task, never reused after a timeout** | Same | **FINAL → FINAL** |
| **Cleanup** | Container removed with `force=True`; overlay discarded wholesale | Same + periodic reaper | **FINAL → FINAL** |
| **Result transfer** | stdout tail, exit code, coverage report, diff — **nothing else crosses back** | Same | **FINAL → FINAL** |
| **Audit log** | `sandbox_runs` row per execution: repo, SHA, image, command, exit code, timeout flag, timings | Same + alert on escape/kill events | **FINAL → FINAL** |
| **Isolation tier** | Hardened Docker = one boundary | **gVisor = two independent boundaries** | **FINAL → FINAL** |
| **Arbitrary third-party repos with live installs** | Not attempted | **Remote VM / microVM class** | **POST-HACKATHON** |

**Never:** `--privileged` · mount `/var/run/docker.sock` · `--pid/net/ipc/cgroupns=host` ·
`--cap-add=SYS_ADMIN` · `seccomp=unconfined` · `--oom-kill-disable`.
**Accepted residual risk:** on the on-ground host a kernel exploit is still a host compromise. That is
precisely why the on-ground posture requires a disposable VM, and why production moves to gVisor.

#### 20.3.8 Data architecture decisions

| Data | Store | Status | Note |
|---|---|---|---|
| Issues, comments, releases, settings, alerts | Relational tables | **FINAL** | |
| Vector embeddings | **pgvector** | **FINAL** | No separate vector database |
| Full-text / lexical | `tsvector` + `pg_trgm` | **FINAL** | BM25-class baseline that must be beaten |
| Issue relationships | `issue_edges` | **FINAL** | Provenance on every row |
| Repository nodes | `code_nodes` | **FINAL** | `UNIQUE(repo, kind, key)` is the duplicate guard |
| Repository relationships | `code_edges` | **FINAL** | `graph_version` = repo SHA makes staleness detectable |
| Tests | `code_nodes` where `kind='test'` | **FINAL** | No separate test table |
| Coverage | `coverage_map` | **FINAL** | Keyed by `run_id` so coverage history accumulates |
| Sandbox executions | `sandbox_runs` | **FINAL** | The audit trail proving what actually ran |
| Evaluation data | Frozen corpus + policy snapshot | **FINAL** | Not mixed with production tables |
| **Graph database** | — | **REJECTED** | See §20.3.4 |
| **Second database of any kind** | — | **REJECTED** | No architectural need has emerged |

#### 20.3.9 Human approval decisions

The three categories are never blended:

> **AI recommendation → Verified machine result → Human-approved action**

| Action | Category produced | Approval |
|---|---|---|
| Duplicate suggestion | AI recommendation | Review queue. Write-back is a **comment only** |
| Triage (component / priority / assignee) | AI recommendation | Review queue. **Abstain is a first-class outcome**; flag rate is logged |
| Release-risk score | AI recommendation | Advisory only |
| Test execution result | **Verified machine result** | None — but it cannot be overridden by the model |
| Sandbox verdict | **Verified machine result** | None |
| Jira comment | Human-approved action | **Mandatory** |
| Creating test files in the target repo | Human-approved action | **Mandatory** |
| Creating a patch | Human-approved action | **Mandatory** |
| Opening a draft PR | Human-approved action | **Mandatory** |
| **Merge / deploy** | — | **Out of scope permanently. BugLens never merges.** |

Every rejection is stored and feeds threshold retuning. An abstention is a first-class outcome, not a
failure.

#### 20.3.10 Final technology selection matrix

| Area | Candidate | Final decision | Status | Feasibility | Reason |
|---|---|---|---|---|---|
| Orchestration | **LangGraph 1.2.12** | LangGraph, exact pin | **FINAL / MVP-CORE** | High — already decided in `DEC-015`; checkpointed super-steps give crash recovery | Fixed-node deterministic pipeline is its exact design. `recursion_limit` ≈25; writes must be idempotent |
| Repo parsing | **tree-sitter + `tree-sitter-language-pack`** | tree-sitter | **FINAL / ON-GROUND** | High — `pip install` | 305–372 MIT grammars, sub-ms/file, survives a broken repo |
| Symbol extraction | aider `tags.scm` | Harvest + adapt | **FINAL / ON-GROUND** | High — ~150 lines | Apache-2.0, legally reusable, no name resolution needed |
| Chunking | cAST vs sliding window | **Structural, sliding-window fallback** | **FINAL / ON-GROUND** | High — ~50 lines | AST gain is <1 recall point on NL→code; garbage on a failed parse is worse |
| Structural ranking | **Personalised PageRank (networkx)** | PageRank prior blended with semantic score | **FINAL / ON-GROUND** | High — ~150 lines | Expresses "structurally central and connected", which text retrieval cannot |
| Graph (plane A) | Semantic KG vs edge table | **`issue_edges`** | **FINAL / MVP-CORE** | High — one table | Every valuable edge is a git or Jira fact |
| Graph (plane B) | Code graph vs none | **`code_nodes` + `code_edges`, 1-hop** | **FINAL / ON-GROUND** | High | ~+15 abs Line R@1 from data-flow edges; ~+2 on repair. Worth it for localisation only |
| **Graphify** | `Graphify-Labs/graphify` | **Conditional for change-impact analysis** | **CONDITIONAL / ON-GROUND** | Medium | Deterministic AST edges (`--code-only`); no native test-to-code edges; no git SHA. Feeds into our tables, not a replacement |
| **Graph DB** | Neo4j / Apache AGE | **None** | **REJECTED** | — | Microseconds on an indexed adjacency table; AGE's graph features mid-rewrite; CodexGraph OOM'd on 43/300 |
| GraphRAG | Community summaries | **None** | **REJECTED** | — | 77× tokens; de-biased wins reverse; destroys per-fact provenance; 95.4% organic leakage |
| LLM-extracted edges | Any | **Zero** | **REJECTED** | — | 0.48–0.70 hallucination; relational claims P=0.092 |
| Patch agent | `claude-agent-sdk` vs `openai-codex` vs OSS | **`PatchAgent` protocol → OpenHands SDK** (MIT) | **FINAL / ON-GROUND** | High — OSS harness with native Docker sandbox | Python ≥3.12 required; recommend upgrading from 3.11 |
| Patch agent (fallback) | `smolagents` (MIT) | Use only if Python 3.12 upgrade blocked | **CONDITIONAL** | Medium | Less turnkey; requires custom tool wiring |
| LLM provider | OpenRouter / Ollama | Provider-independent | **FINAL** | High | OpenRouter for cloud, Ollama for air-gap |
| Testing | Own runner vs agent claim | **Repo's own runner** | **FINAL / MVP invariant** | High | The only producer of a trustworthy verdict |
| Coverage | Repo-native tool | `pytest-cov` / `JaCoCo` / `c8` → `coverage_map` | **FINAL / PRE-GROUND** | High | 26.3 pts of the reference result sit behind it. An input, not a feature |
| Missing-test detection | Graph vs coverage+git | **Coverage + git** | **FINAL / ON-GROUND** | High | Empirically unoccupied; needs no graph |
| Test selection | Graph proximity | **Coverage + execution history** | **REJECTED (graph-driven)** | — | Proximity is anti-correlated with breakage |
| Sandbox | Docker / gVisor / VM | **Hardened Docker → gVisor → remote VM** | **FINAL / FINAL → FINAL** | High on-ground; medium in production | Containers are not a security boundary, by the vendors' own statements |
| Database | PostgreSQL / graph DB / vector DB | **PostgreSQL 16 + pgvector** | **FINAL / MVP-CORE** | High | Already the project's store |
| Frontend | React / Streamlit | **React 19 + Vite 8 + Tailwind v4** | **FINAL / MVP-CORE** | High — `DEC-017` | Streamlit is the fallback if the team is not fast in React |
| Evaluation | Inline vs workspace | **Separate frozen-policy workspace** | **FINAL / PRE-GROUND** | High | Otherwise no claim is falsifiable |

#### 20.3.11 Feasibility classification

A **capability boundary, not a schedule.**

| Component | MVP | Pre-Ground | On-Ground 24-Hour | Post-Hackathon |
|---|:--:|:--:|:--:|:--:|
| Hybrid retrieval (vector ⊕ BM25 → RRF → rerank) | ✓ | ✓ | ✓ | ✓ |
| Duplicate detection + review queue | ✓ | ✓ | ✓ | ✓ |
| Cited context pack + evidence harness | ✓ | ✓ | ✓ | ✓ |
| Regression flag · triage · release-risk scorecard | ✓ | ✓ | ✓ | ✓ |
| Evaluation workspace + 3-way benchmark | | ✓ | ✓ | ✓ |
| `issue_edges` deterministic edge table | ✓ | | ✓ | ✓ |
| Repository index (tree-sitter + chunks + PageRank) | | ✓ | ✓ | ✓ |
| Coverage instrumentation → `coverage_map` | | ✓ | ✓ | ✓ |
| Sandbox (hardened Docker on a disposable host) | | prepared | ✓ | stronger |
| Missing regression-test detection | | | ✓ | ✓ |
| Delegated patch + executed validation | | | ✓ | ✓ |
| Graph visualisations | | | ✓ | ✓ |
| gVisor isolation | | | | ✓ |
| Remote VM / microVM tier for third-party repos | | | | ✓ |
| Air-gap-capable OSS patch agent | | | | ✓ |
| LSP enrichment · test-selection ranking · global sensemaking | | | | ✓ |

**Pre-Ground** = what must already exist when the event starts (schema, seeded data, embeddings, the
evaluation harness, the sandbox image). These are *assets*, not tasks on a calendar.

#### 20.3.12 Rejected alternatives

Recorded because each was seriously considered and could be proposed again.

| Rejected | Category | Reason |
|---|---|---|
| **Neo4j / Apache AGE / any graph DB** | Data | Unjustified at every BugLens scale; AGE's graph features mid-rewrite; CodexGraph's Neo4j static analysis OOM'd on 43/300 instances |
| **GraphRAG / community summaries** | Retrieval | 77× tokens; de-biased win rates reverse; destroys per-fact provenance; 95.4% organic cross-tenant leakage |
| **Semantic KG (LLM-extracted triples)** | Data | 0.48–0.70 hallucination at 8B; relational claims P=0.092; unrecoverable when wrong |
| **"Graphify" as architecture** | Tooling | **CONDITIONAL for change-impact analysis only.** Deterministic AST edges (`--code-only`), Python API, MCP server. Two gaps: no native test-to-code edges, no git SHA. Feeds into our tables, not a replacement |
| **"PyAgent"** | Tooling | **NOT IDENTIFIABLE.** Fragmented across 10+ unrelated projects. PyPI artefact is a 1 KB dead stub. Top GitHub match is an SNMP client. **Do not build on this name** |
| **SWE-agent** | Agent | Self-declared maintenance-only, superseded by mini-SWE-agent; PyPI stuck at 0.0.1 |
| **CrewAI / smolagents** | Agent | Wrong abstraction for a fixed-node pipeline; local Python execution is not a sandbox |
| **Building our own patch generator** | Agent | Zero differentiation; an entire product surface (edit formats, diff generation, failure recovery) |
| **Static call-graph construction** | Repo intel | ~12% of real edges missed; the one full attempt OOM'd on 14% of its dataset |
| **LSP / pyright for the core** | Repo intel | Crawls the workspace, needs Node, stalls without request-reply. Localisation needs ranking, not resolution |
| **Component dependency graph** | Repo intel | Requires build-graph extraction; rejected by Facebook for scale. A separate project |
| **Graph-driven test selection** | Testing | Google's own measurement: proximity is anti-correlated with breakage; a directory heuristic performed indistinguishably from random |
| **Sourcegraph Cody** | Repo intel | Official docs: *"no public-facing Cody API"* |
| **Plain Docker as a security boundary** | Security | Every vendor states otherwise; documented escapes CVE-2019-5736, CVE-2024-21626, CVE-2022-0492 |
| **XGBoost release risk** | Analytics | ~30 releases cannot train it; the transparent scorecard is the right instrument |
| **Auto-close / auto-assign / LLM-as-sole-judge** | Safety | Project's own measured avoid list, with published backing |

#### 20.3.13 Open decisions

| # | Item | Status | Blocks |
|---|---|---|---|
| **U1** | **What fraction of our own bugs are locator-free?** KGCompass's 89.7% result depends on it. BugLens issues often carry stack traces | **OPEN DECISION** | Whether plane-B localisation work pays. Cheap to measure; must be measured before building |
| **U2** | Base rate of test-adding bug-fix commits — **no published figure exists** | **OPEN DECISION** | Sizes the missing-test-detection claim |
| **U3** | runc advisories from Nov 2025 (CVE-2025-31133/52565/52881) — seen only in a third-party threat model, not upstream | **OPEN DECISION — verify before the on-ground build** | Sandbox hardening baseline |
| **U4** | ~~`claude-agent-sdk` v0.1.0 dropped the Claude Code system prompt from the default~~ | **CLOSED — superseded** | We are moving to OpenHands SDK. No longer relevant |
| **U5** | `langgraph==1.2.12` not confirmed on PyPI (1.2.11 current as of Sept 2026) | **OPEN DECISION — verify at install** | Nothing; pin and check |
| **U6** | `astchunk` upstream licence unverified | **RESOLVED — reimplement, do not depend** | Closed |
| **U7** | OpenHands SDK requires Python ≥3.12; project targets 3.11 | **OPEN DECISION — Phase 2.** Verified 2026-10-21: `openhands-sdk` **1.57.0** requires `>=3.12`; `smolagents` **1.26.0** requires `>=3.10` and is the authorised fallback (§20.3.5). Phase 2 either upgrades the floor or adopts `smolagents` | The patch agent |
| **U8** | **Can 400–600 synthetic bugs support any localisation measurement at all?** | **OPEN DECISION — Phase 2.** The evaluation *strategy* is now dataset-agnostic (a real Kaggle dataset is being obtained); the corpus selection follows its inspection | The entire measurement programme for plane B |
| **U9** | DEC-018 test infrastructure is still **Draft — research not done** | **OPEN DECISION.** No such file exists in the repository | Test strategy for the project itself |
| **U10** | **Which patch-agent SDK — OpenHands (`>=3.12`) or `smolagents` (`>=3.10`)?** | **OPEN DECISION — Phase 2** (project owner) | The `PatchAgent` implementation |
| **U11** | **Is Docker available?** Verified 2026-10-21: **Docker is NOT installed** on the development machine, contradicting ADR-0007's context. No `DockerWorkspace`, no `docker compose up` for PostgreSQL, no hardened test sandbox | **BLOCKER — Phase 2.** The owner must install/start Docker or accept a disclosed degraded posture | The sandboxed patch agent, the target isolation posture, the PostgreSQL runtime |
| **U12** | **Which target repository receives the draft PR?** `sample_repo` has no git remote | **OPEN DECISION — Phase 2** (project owner). A private fixture repository under the authenticated account is proposed | The whole PR flow |
| **U13** | **What exactly does `VERIFIED` assert?** | **OPEN DECISION — Phase 2** (project owner). The candidate rule is in [`PHASE2_PM_DECISIONS.md` §5.3](PHASE2_PM_DECISIONS.md) | The verdict function, the report text, the review gate |

> **None of these blocks the architecture.** U1 and U8 bound *how much we may claim*, not *what we
> build*. U3 and U4 are integration checks to perform, not design questions.
> **U11, U12 and U13 are different in kind: they are environmental or product decisions that only
> the project owner can make, and they gate the Phase 2 delivery.**

---

## 21. Evaluation

**Evaluation is a first-class module, not a phase.** It lives outside `tests/` with its own data and
entry points, callable against a frozen policy and frozen corpus.

### Plane A
| Metric | Gate |
|---|---|
| Top-5 accuracy on labelled duplicate pairs | Primary success bar |
| Precision / recall / F1, vector-only vs hybrid vs hybrid+rerank | The credibility chart |
| MRR, Recall@K | Retrieval quality |
| Citation correctness **and coverage** | Both, or you report the flattering half |
| False-positive rate on unrelated queries | The discrimination test — most important single test |
| Latency p50/p95 | Per stage |

### Plane B
| Metric | Why |
|---|---|
| **Localisation R@1 / R@5** at file and function | The metric that actually moves with a code graph |
| **Missing-test-detection base rate** | Nobody has published one — this is a contribution |
| **Issue reproduction rate** | Whether a generated test actually reproduces the bug |
| **Coverage delta**, line + branch | Deterministic, comparable |
| **Fail-before / pass-after** | The only credible proof a test guards the bug |
| Sandbox escapes, timeouts, resource kills | Safety, counted not assumed |
| Human approval / rejection rate | Tells us whether the suggestions are worth anything |

### Mandatory measurement hygiene
1. **De-bias the LLM judge.** Position bias alone is worth up to **80 points**; a 25-token length
   difference moves win rate by **>50 points**. Randomise candidate order, align lengths, multiple trials.
2. **Realistic candidate distributions.** ~1,530 negatives per query, not 99. This artifact inflated
   every pre-2026 issue-commit number.
3. **De-duplicate eval against train by text.** 58.7% of DeepLink's training links had the issue title
   copied into the commit message.
4. **Strong baselines as mandatory companions:** logistic regression on text+categorical beside kNN
   triage; BM25-only beside hybrid.
5. **Stratify duplicate metrics by textual dissimilarity.** Performance on dissimilar duplicates is
   significantly worse and currently invisible to us.

---

## 22. Security and safety

| Threat | Control |
|---|---|
| **Prompt injection via ticket text or log lines** | Treat all retrieved content as **data, never instructions**. Tools are read-only. MCP allowlist |
| **Untrusted code execution** | Sandbox (§16). This is the hard boundary |
| **Credential theft from the sandbox** | Keys live in the orchestrator. Never inject long-lived credentials into a container |
| **Poisoned retrieval corpus** | Jira is writable by anyone in the org. Cited evidence limits blast radius; detection of poisoning is **Future** |
| **Cross-tenant leakage** | **Not applicable** — single-tenant by design. Any graph expansion would require per-hop authorisation |
| **Jira credential exposure** | `.env` on the server only; never in frontend or repo |
| **Sensitive data in logs** | Mask emails, tokens, card numbers, IPs **before** storing or sending to any model |
| **LLM-extracted relationships** | **Not permitted.** Observed edges only |

---

## 23. Deployment / runtime architecture

```
One host, two zones:

  ┌─ ORCHESTRATOR ZONE ────────────────────────────────────────┐
  │ FastAPI + LangGraph · Postgres 16 (pgvector/FTS) ·         │
  │ LLM client (holds keys) · review queue · dashboard · MCP   │
  │ NO untrusted execution                                    │
  └───────────────────────────────────────────────────────────┘
                        │ job queue, no shared filesystem
  ┌─ SANDBOX ZONE (disposable VM) ─────────────────────────────┐
  │ gVisor (prod) or hardened Docker (demo)                    │
  │ one container per task · internal network · egress proxy   │
  │ no credentials · overlay upperdir · host-side wall clock   │
  └───────────────────────────────────────────────────────────┘
```

**Single deployable for the API; a physically separate, disposable host for execution.** No
microservices, no Kubernetes, no message bus, no second database.

---

## 24. Phase 2 scope — the evidence-backed fix loop

> **Superseded the original hackathon tiering (2026-10-07), which was written for a system with
> zero implemented subsystems.** The demo phase is closed. Phase 2 is scoped in
> [`PHASE2_PM_DECISIONS.md`](PHASE2_PM_DECISIONS.md) and verified in
> [`docs/wayfinder/BUGLENS_NEXT_PHASE_WAYFINDER.md`](wayfinder/BUGLENS_NEXT_PHASE_WAYFINDER.md).

**P0 — must ship (the demonstration spine)**

1. `sample_repo` with **two clean revisions** — a buggy baseline whose target test fails, and a
   fixed revision whose same test passes.
2. **Pinned revision end to end** — the investigation, every evidence row, every run record and
   the report name the SHA.
3. **Per-test outcome capture** (JUnit XML), not just counts.
4. **The test-integrity guard** — a deleted, skipped or modified target test must yield
   `NEEDS_REVIEW`, never `VERIFIED`.
5. **A deterministic verdict function** with a versioned policy snapshot. `VERIFIED`,
   `NOT_VERIFIED`, `NEEDS_REVIEW` and `BLOCKED` all reachable.
6. **Baseline vs candidate comparison** under the same declared command and policy.
7. **`PatchAgent` + a delegated agent in a sandbox** → a candidate diff. The agent never runs the
   tests.
8. **Change-impact analysis** — direct and transitive impact from persisted `code_edges`, with
   provenance.
9. **A persisted code graph** — `code_nodes` + `code_edges`, `graph_version` = repo SHA — which is
   also what the graphical view draws from.
10. **A draft PR** to a target repository, carrying the evidence, never merged.
11. **A review-queue write path** against the already-declared `review_decisions` table.
12. **Honest retrieval** — "the store was unavailable" ≠ "no historical match found"; and a
    historical match whose `affected_files` name files that exist in the analysed repository.
13. **A dataset-agnostic evaluation harness** with a reproducible baseline.
14. **A reproducible clean-checkout path**, CI, and `ruff check .` green.

**P1 — ship if the critical path is safe:** tree-sitter parsing · personalised PageRank (only if it
demonstrably beats the current ranking on the frozen benchmark) · structural chunking with a
sliding-window fallback.

**P2 — deferred to a later phase:** coverage instrumentation → `coverage_map` → missing-regression-test
detection → coverage-guided generation · duplicate / regression / triage / release-risk detection ·
live Jira / Confluence / GitHub ingestion · LangGraph orchestration with checkpointing · MCP server.

**Never sacrifice:** the two revisions and the pinned SHA · the per-test outcome table · **the
test-integrity guard and its tamper demonstration** · the deterministic verdict and the policy
snapshot · the draft-PR gate and the stored review decision · the honest limitations section · the
requirement that the patch agent does not run the tests.

**Cut order if behind:** P1 items (PageRank first) → transitive impact depth (keep depth 1) → PR
body richness → the patch agent's sandbox tier (degrade to a local workspace **with a disclosure**) ·
the Graphify re-render (reuse the artefact).

---

## 25. Post-hackathon architecture

- Real Jira integration at real volume, with real duplicate labels
- Coverage instrumentation wired into CI → missing-test detection at scale
- gVisor, then a remote VM tier for third-party repositories
- Human-labelled gold set for the localisation and reproduction metrics
- Global sensemaking via a **RAPTOR-shaped summarisation tree** (not GraphRAG) if global questions prove
  important — 97× cheaper and it retains source citations
- Optional: **Graphify as a developer-exploration view over our own index** — never as the system of record

---

## 26. Limitations

1. **Evaluation runs on synthetic data.** State this in every presentation.
2. **~42.2% issue→commit coverage, severity-biased.** The bug graph inherits this ceiling. Absence of an
   edge is not absence of a link.
3. **Static analysis is ~88% sound.** Fine for ranking, never for gating.
4. **Global sensemaking is weak by design.** "What are our recurring root causes this quarter?" is not
   answered well. We declined GraphRAG because of cost, provenance loss, and reversed de-biased results.
5. **Triage ceilings around 75–80% at partial coverage** in the industrial literature, and deployed
   recommenders showed no measurable influence on developer choices. We ship suggestions with an abstain
   path.
6. **No auto-fix for race, performance, security, design, infra, or brand-new bugs.**
7. **Does not replace Jira, Rovo, or the coding agent.**
8. **Sandbox residual risk** (§16).
9. **Reindex is a routine operational cost**, triggered on every merge.

---

## 27. Future extensions

- Multi-project / cross-repo entity resolution
- Commit-author expertise as a first-class suggestion channel
- Change-risk prediction from co-change blast radius — **speculative, no measured baseline**
- Test-selection ranking once coverage history accumulates — **not** graph proximity (§20.3)
- Drift detection on ingestion pipelines
- A localisation benchmark on the project's own corpus, which the literature lacks

---

## 28. Architecture decisions

| # | Decision | Reason | Evidence |
|---|---|---|---|
| D1 | No semantic KG, no GraphRAG | 77× cost, reversed de-biased wins, destroys per-fact provenance | arXiv:2506.06331, 2404.16130, 2602.08668 |
| D2 | No graph database | Microseconds at our scale on an indexed adjacency table; AGE immature | `knowledge-graph-feasibility.md` |
| D3 | Deterministic `issue_edges` + `code_edges`, provenance on every row | Every valuable edge is git or coverage | arXiv:2603.01341, KALLM 2024 |
| D4 | tree-sitter + PageRank, reimplemented from aider | ~150 lines, permissive licences, no agent-CLI dependency | aider repo-map docs |
| D5 | 1-hop + ≤2–3k token budget on all graph context | 2-hop measured below no-graph baseline | arXiv:2410.14684 Table 4 |
| D6 | Delegate patch generation via PatchAgent protocol → OpenHands SDK | Removes an entire product surface; OSS-first per brief | OpenHands SDK docs, 2026-10-09 |
| D7 | Keep LangGraph 1.2.12; `recursion_limit` ≈ 25; idempotent writes | Designed for fixed-node pipelines; side effects re-run on resume | langgraph docs, `DEC-015` |
| D8 | Hardened Docker → gVisor → remote VM | Containers are not a security boundary | gVisor README, Microsoft Learn, OpenHands |
| D9 | Coverage before any test feature | 26.3 pts of the generation result sit behind it | DOI 10.1145/3729398 |
| D10 | The repo's own test runner decides pass/fail; never the LLM | Principle 3 | SWT-Bench F→P mechanism |
| D11 | Human approval at four boundaries; never autonomous merge | Project's own hard rule | `MASTER_BugLens.md:36,41` |
| D12 | Harness emits citations; the model never authors one | Prompted citation measures 2.0–19.8% | Self-RAG Table 2 |
| D13 | Reject "PyAgent"; accept "Graphify" conditionally for change-impact | PyAgent is NOT IDENTIFIABLE (10+ unrelated projects); Graphify has deterministic AST edges but no test-to-code or git SHA | PyPI + GitHub API + Graphify docs, 2026-10-09 |

**Open decisions / needs validation:**

| # | Item |
|---|---|
| U1 | What fraction of our own bugs are **locator-free**? KGCompass's 89.7% depends on it. **Highest-impact open question.** |
| U2 | Base rate of test-adding bug-fix commits — no published figure |
| U3 | runc advisories from Nov 2025 (CVE-2025-31133/52565/52881) — seen only in a third-party threat model |
| U4 | ~~Claude Agent SDK `system_prompt` default~~ — **CLOSED**: superseded by OpenHands SDK |
| U5 | `langgraph==1.2.12` not confirmed on PyPI (1.2.11 confirmed Sept 2026) — verify at install |
| U6 | OpenHands SDK requires Python ≥3.12; project targets 3.11 — **recommend upgrading to 3.12** |
| U7 | `astchunk` upstream licence unverified — we reimplement rather than depend |
| U8 | Can 400–600 synthetic bugs support *any* localisation measurement? **The binding constraint on all of Plane B.** |

---

## 29. References

### Project documents
> ⚠️ **The `research/` evidence base and two of the referenced ADRs are absent from this
> repository.** They are listed here for traceability, marked accordingly, so nobody re-cites a
> file that is not there.

| Document | Status |
|---|---|
| `research/architecture-decision-report.md` — this spec's evidence base | **absent from this repository** |
| `research/knowledge-graph-feasibility.md` — platform-wide KG investigation | **absent** |
| `research/knowledge-graph-bug-testing-research.md` — code/test-side KG investigation | **absent** |
| `research/sections/` — 41-file evidence base, ~2.4 MB | **absent** |
| `decisions/DEC-019-knowledge-graph.md` — edge table decision | **absent** (the decision is preserved in §12) |
| `decisions/DEC-015-langgraph.md` — LangGraph pin and fixed-node design | **absent** (and LangGraph is **not** the orchestrator — see §8.2 and §20.3.5) |
| [`decisions/0006-demo-runtime.md`](decisions/0006-demo-runtime.md) — demo runtime | **present** |
| [`decisions/0007-embeddings-pgvector.md`](decisions/0007-embeddings-pgvector.md) — retrieval runtime | **present** |
| [`PHASE2_PM_DECISIONS.md`](PHASE2_PM_DECISIONS.md) — the current phase's frozen scope | **present** |
| [`wayfinder/BUGLENS_NEXT_PHASE_WAYFINDER.md`](wayfinder/BUGLENS_NEXT_PHASE_WAYFINDER.md) — the evidence behind the Phase 2 scope | **present** |
| [`wayfinder/research/`](wayfinder/research/) — four verified codebase audits | **present** |

### Key external evidence
| Topic | Source |
|---|---|
| GraphRAG win rates are judge artifacts | arXiv:2506.06331 |
| GraphRAG's own graph-free baseline is equal | arXiv:2404.16130 |
| Graph expansion leaks cross-tenant; better retrieval leaks more | arXiv:2602.08668 |
| Graph edges hurt duplicate detection | ACM TOSEM 2023, DOI 10.1145/3576042 |
| Code graph worth +2–5 pts vs +27-pt retrieval ceiling | arXiv:2410.14684, 2605.03117, 2406.14497 |
| 2-hop graph is worse than no graph | arXiv:2410.14684 Table 4 |
| Coverage feedback is worth 26.3 pts | DOI 10.1145/3729398 |
| Test selection needs history, not proximity | ICSE-SEIP 2017 / 2019 |
| Containers are not a security boundary | google/gvisor README; Microsoft Learn; AWS Lambda docs |
| repo-map method (tree-sitter + PageRank) | aider.chat/2023/10/22/repomap.html |
| Patch delegation | claude-agent-sdk docs; openai-codex (Apache-2.0) |

---

*This file is canonical. Where it disagrees with any other document in this repository, this document
wins. If you find a contradiction, fix this file first.*