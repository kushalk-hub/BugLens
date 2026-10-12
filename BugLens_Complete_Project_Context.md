# BugLens --- Complete Project Context

**Purpose:** A portable, self-contained project brief that can be shared
with teammates or pasted into another LLM (ChatGPT, Claude, Gemini,
etc.) so it understands BugLens without needing the original
conversation.

**Document date:** 10 October 2026\
**Project status:** Architecture and implementation plan; do not assume
the system is already built. Treat every feature as *planned* unless the
team later confirms it is implemented and tested.

------------------------------------------------------------------------

## 1. Project at a glance

**BugLens** is an **evidence-driven defect-intelligence and
fix-verification platform**, designed around Jira as the system of
record.

It aims to help developers move from a bug report to a defensible
investigation: 1. Receive a bug report or Jira issue. 2. Retrieve
relevant historical defects, root-cause analyses, logs, code, tests, and
pull-request context. 3. Identify likely relevant code locations. 4.
Build a structured investigation plan. 5. Reproduce or test the failure
in a controlled environment. 6. Optionally propose a candidate patch. 7.
Verify the candidate against explicit test and policy criteria. 8.
Produce an explainable report containing evidence, test results,
uncertainty, and next steps. 9. Keep a human reviewer in control of
accepting changes.

**Core principle:** An LLM's explanation is not proof. Conclusions
should be grounded in source-code references, retrieved records, logs,
and actual test outcomes. If evidence is insufficient, BugLens should
say so rather than inventing a root cause.

### Short pitch

> BugLens turns Jira defects into evidence-backed investigations by
> connecting historical bug knowledge, code intelligence, controlled
> test execution, and explainable fix verification.

### Intended users

-   Developers investigating defects
-   QA and test engineers
-   Engineering leads reviewing recurring bugs and release risk
-   College project evaluators / hackathon judges assessing a working
    research-engineering prototype

------------------------------------------------------------------------

## 2. The problem BugLens addresses

Bug investigations can be slow and fragmented: - Similar defects may
have been fixed before, but the knowledge is buried in Jira tickets,
pull requests, logs, or documents. - Bug descriptions do not directly
identify the responsible functions or files. - LLM-generated root causes
and patches can sound convincing without being correct. - Reproducing a
defect and proving a fix requires running relevant tests. - Reviewers
need to know exactly what evidence supports a recommendation.

BugLens is intended to connect these disconnected steps into a traceable
workflow.

## 3. Product positioning and differentiation

### Positioning

**Evidence-Driven Defect Intelligence and Fix Verification Platform.**

Jira remains the system of record. BugLens adds intelligence around
defects rather than trying to replace Jira.

### Intended differentiators

1.  **Evidence-backed explanations:** Link findings to code locations,
    test output, historical issues, and PRs.
2.  **Verification readiness and differential testing:** Define what
    should be tested, compare pre-fix and candidate-fix behaviour, and
    record results.
3.  **Explicit uncertainty and abstention:** Report missing evidence or
    blocked tests rather than asserting unsupported root causes.
4.  **Deterministic verdicts:** Separate model-generated hypotheses from
    policy-based decisions derived from validated facts.
5.  **Traceability:** Preserve the relationship between a Jira issue,
    repository commit, relevant code, tests, candidate patch, and
    verification report.

Products such as Sentry Seer, Atlassian Rovo, and GitHub Copilot agents
operate in adjacent spaces. Do not claim BugLens is the first tool of
its kind. Its differentiation must be demonstrated through a concrete
evaluation: evidence quality, reproducible verification, clear
uncertainty handling, and measurable investigation-time reduction.

------------------------------------------------------------------------

## 4. Scope and delivery milestones

Dates below are the development targets discussed for the prototype, not
proof of a completed implementation.

### Milestone A --- 16 October 2026: convincing working demo

Demonstrate one complete vertical slice: 1. Submit one sample bug
through the UI or API. 2. Analyse a known sample repository and identify
relevant files/functions. 3. Generate a structured investigation plan
with an LLM. 4. Run a real test or reproduce a known failure. 5. Display
real test output and produce a report with evidence and limitations.

**Success criterion:** Someone can submit a bug and watch the workflow
progress from input to a useful, evidence-backed report. A UI that only
displays fabricated results or AI-generated text is not sufficient.

### Milestone B --- 24 October 2026: stronger end-to-end MVP

Add: - Historical issue / RCA retrieval using seeded sample data. -
Hybrid retrieval (semantic + keyword/fuzzy search). - A LangGraph
workflow that tracks investigation steps and statuses. - Controlled test
execution and stored test evidence. - Clear reporting of uncertainty and
verification criteria. - Three demonstrable cases: 1. A historical match
is found. 2. No historical match is found, so current-code investigation
continues. 3. Evidence is insufficient or a test is blocked, so the
system reports that honestly.

### Recommended implementation order

1.  FastAPI API and a small React UI.
2.  One repository ingestion/indexing path.
3.  Deterministic code search and code-location references.
4.  One LLM provider for investigation planning.
5.  Real pytest execution on a safe, known sample repository.
6.  Structured report and workflow statuses.
7.  PostgreSQL-backed historical retrieval and hybrid search.
8.  LangGraph orchestration and additional integrations.
9.  Optional patch proposal and stronger sandboxing only after the core
    workflow is reliable.

### Defer until the core flow works

-   Five or more autonomous agents
-   Supporting every programming language
-   Complex code-graph/PageRank functionality before basic code
    localisation works
-   Full Jira/Confluence synchronisation infrastructure
-   Multiple LLM providers at once
-   Fully autonomous production code modification
-   Expensive always-on infrastructure

------------------------------------------------------------------------

## 5. System architecture

### High-level flow

``` mermaid
flowchart TD
    A[Developer / Jira Issue] --> B[React Dashboard or Jira Webhook]
    B --> C[FastAPI + Pydantic]
    C --> D[Normalize Issue and Create Investigation]
    D --> E[Retrieval Layer]
    D --> F[Repository / Code Intelligence]
    E --> E1[Historical Jira Issues, RCA, PRs]
    E1 --> E2[PostgreSQL + pgvector + tsvector + pg_trgm]
    F --> F1[Git Repository at a Known Commit]
    F1 --> F2[tree-sitter + Search + Tests]
    E2 --> G[Evidence and Context Pack]
    F2 --> G
    G --> H[Policy / Safety Gate]
    H --> I[LLM + LangGraph Investigation Planner]
    I --> J[Ordered Investigation Actions]
    J --> K[Controlled Test Runner]
    K --> L[Capture Logs, Exit Codes, Test Results]
    L --> M[Deterministic Verification / Verdict]
    M --> N[Evidence-backed Report]
    N --> O[Developer Review Queue]
    O --> P[Human Decision]
    P -->|Optional approved path| Q[Candidate Patch / Pull Request]
    Q --> R[Re-run Verification]
    R --> N
```

### Detailed stages

#### 1. Intake

-   Input: bug title, description, reproduction steps, stack trace,
    environment, optional Jira issue ID.
-   FastAPI validates and normalizes the request with Pydantic.
-   Create an investigation record and track status.
-   Potential endpoints:
    -   `POST /bugs`
    -   `POST /investigations`
    -   `GET /investigations/{id}`
    -   `GET /investigations/{id}/report`

These are proposed endpoint examples, not confirmed implemented routes.

#### 2. Historical retrieval

Search previous Jira issues, root-cause analyses, PR descriptions,
commit messages, and available logs. - Semantic retrieval finds
conceptually similar issues. - Keyword search catches exact error
strings and technical terms. - Fuzzy matching helps with slightly
different error text or naming. - Ranking can combine results through
Reciprocal Rank Fusion (RRF) and optionally a cross-encoder reranker. -
Historical records are supporting context, not automatic proof that the
current defect has the same cause.

#### 3. Repository ingestion and code intelligence

-   Work against a known repository and commit so results are
    reproducible.
-   Index file paths, symbols, functions/classes, and relevant test
    locations.
-   Use `tree-sitter` to parse supported source languages and obtain
    syntactic structure.
-   Use deterministic search and ranking to identify candidate
    files/functions.
-   Optional later enhancement: call graph or graph ranking, such as
    PageRank, if basic localisation needs improvement.
-   `tree-sitter` parses code structure; it does not independently
    determine the root cause.

#### 4. Evidence/context pack

Build a bounded, structured context pack containing: - Bug report and
reproduction steps - Relevant code excerpts with file paths and line
ranges - Similar historical issues and their provenance - Relevant tests
and previous test results - Commit / branch / repository identifiers -
Known limitations and missing information

Keep evidence references attached to claims so the final report is
auditable.

#### 5. Policy gate

Before model calls or code execution, validate: - Repository and commit
identity - Allowed actions and paths - Context size and secrets
handling - Whether execution is permitted - Whether the task requires
human approval

Treat issue descriptions, repository files, comments, and logs as
untrusted input. They must not be allowed to override system policy or
safety controls.

#### 6. AI investigation planner

Use an LLM to: - Interpret the bug report - Propose hypotheses clearly
labelled as hypotheses - Select relevant evidence to inspect - Generate
an ordered investigation plan - Suggest tests or a regression test -
Summarize evidence and remaining uncertainty

Use a structured output schema. A suggested plan might include: 1.
Inspect `calculate_total()`. 2. Inspect coupon/discount combination
logic. 3. Run the relevant existing tests. 4. Reproduce the failure. 5.
Add or propose a regression test. 6. Evaluate a candidate fix. 7.
Generate the report.

The example function and bug are illustrative only.

#### 7. Controlled test execution

-   Use `pytest` for Python projects; other repositories may use their
    own test commands.
-   Run tests in a restricted container or sandbox.
-   Capture exact command, commit, environment, exit code,
    stdout/stderr, test counts, and timestamps.
-   Apply resource limits, restricted permissions, and network
    restrictions as appropriate.
-   Docker is useful for reproducible environments but should not be
    treated as a complete security boundary for hostile code. Stronger
    isolation such as gVisor may be considered for production.
-   Never claim that tests passed unless they actually ran and the
    captured result supports the claim.

#### 8. Deterministic verification and verdict

Keep the final verdict separate from the LLM's opinion. A pure
deterministic function such as `decide(facts, policy)` can evaluate
validated facts against explicit rules.

For a fix-verification workflow, a proposed differential sequence is: -
`BASE′`: pre-fix code with the PR's relevant tests applied, where
technically feasible. - `HEAD`: candidate/fix commit with the same
defined test suite. - Compare validated results against a declared
verification policy.

The exact comparison protocol must be engineered carefully for the
repository and test framework. A green test suite alone does not prove
that every defect is gone.

Possible statuses: - `PENDING` - `RUNNING` - `COMPLETED` - `BLOCKED` -
`FAILED` - `NEEDS_REVIEW`

Use consistent, documented definitions for each status.

#### 9. Optional Patch Agent

Only after evidence gathering and verification work: 1. Propose a
candidate patch. 2. Restrict modifications to allowed files/paths. 3.
Run relevant tests in isolation. 4. Capture a diff and verification
evidence. 5. Create a branch or PR only when configured and authorised.
6. Require human review before merge.

The model must not silently modify production code or merge its own
changes.

#### 10. Report and feedback

The final report should include: - Bug summary - Repository and commit
examined - Relevant files/functions and line references - Historical
matches, if any - Hypotheses and evidence supporting/contradicting
them - Investigation steps and statuses - Exact tests run and their
results - Candidate fix/diff, if one exists - Verification verdict and
the policy used - Remaining risks, missing information, and blocked
actions - Human-review status

Store useful human feedback to improve future retrieval and evaluation,
subject to data-access and retention policies.

------------------------------------------------------------------------

## 6. Proposed technology stack

  -------------------------------------------------------------------------------
  Category                Technology          Role              Cost approach
  ----------------------- ------------------- ----------------- -----------------
  Language                Python 3.11/3.12    Backend,          Open source
                                              indexing,         
                                              workflow          
                                              utilities         

  Frontend                React + Vite +      Dashboard and     Open source
                          Tailwind CSS        investigation UI  

  Backend API             FastAPI + Pydantic  Request handling, Open source
                                              validation,       
                                              report APIs       

  Workflow                LangGraph           Stateful,         Open source
                                              traceable         library; model
                                              investigation     usage may cost
                                              workflow          

  LLM access              OpenRouter **or**   Planning,         Free tiers /
                          Gemini; Ollama for  hypotheses,       usage-based /
                          local models        summarisation     local hardware

  Embeddings              Sentence            Vector            Local inference
                          Transformers;       representations   can avoid
                          consider BGE-M3     for retrieval     per-request API
                                                                charges

  Database                PostgreSQL          Issues, runs,     Local or hosted
                                              metadata,         
                                              evidence          
                                              references        

  Vector search           pgvector            Semantic          PostgreSQL
                                              similarity search extension

  Keyword search          PostgreSQL          Full-text search  Included
                          `tsvector`                            PostgreSQL
                                                                capability

  Fuzzy search            `pg_trgm`           Similar strings   PostgreSQL
                                              and error         extension
                                              messages          

  Ranking                 RRF; optional       Combine and       Local CPU/GPU or
                          cross-encoder       rerank retrieval  hosted compute
                          reranker            results           

  Code parsing            tree-sitter         Syntax-aware      Open source
                                              symbol and code   
                                              structure         
                                              extraction        

  Optional graph ranking  NetworkX / PageRank Prioritise        Open source
                                              connected code    
                                              entities if       
                                              needed            

  Test execution          pytest or           Reproduce and     Open source /
                          repository-native   verify behaviour  existing repo
                          test tools                            tools

  Isolation               Docker; consider    Reproducible,     Depends on
                          gVisor for stronger restricted        hosting and
                          isolation           execution         deployment

  Integrations            Jira REST           Issue intake and  API plans,
                          API/webhooks,       context retrieval quotas, and
                          GitHub API,                           hosting may apply
                          optionally                            
                          Confluence                            

  Version control         Git + GitHub        Repository and PR Free options
                                              context           available

  Observability/testing   Python logging,     Debugging,        Mostly open
                          pytest, API tests   auditability,     source
                                              regression checks 
  -------------------------------------------------------------------------------

**Important:** `pgvector`, `tsvector`, and `pg_trgm` are not three
separate databases. They provide different search capabilities around
PostgreSQL.

### Architecture choice

Start with a **modular monolith**: - One FastAPI backend - One
PostgreSQL database - One React dashboard - Clear internal modules for
intake, retrieval, code analysis, planning, execution, verification, and
reporting

Avoid microservices until a demonstrated need exists.

------------------------------------------------------------------------

## 7. LLM request limits and a low-cost strategy

Free Gemini/OpenRouter request limits can vary by model, account,
region, and current provider policy. Do not hard-code assumptions such
as "15 Gemini requests" or "50 OpenRouter requests" as guaranteed
quotas; verify the current account dashboard and model-specific rate
limits.

### Keep LLM calls low

Do not call an LLM for every step. Prefer deterministic code for: -
Input validation - Repository walking and file filtering - Parsing
symbols with tree-sitter - Keyword/fuzzy search - Database operations -
Test execution and exit-code capture - Status transitions - Report
formatting - Verification-policy decisions

Use an LLM selectively for: - Turning a bug report into a structured
plan - Interpreting complex evidence - Summarising results and
uncertainty - Proposing a patch, only if in scope

### Example low-call flow

1.  User submits a bug.
2.  Python validates it and searches the repository.
3.  PostgreSQL retrieves historical matches.
4.  Code assembles a compact evidence pack.
5.  One LLM call produces a structured investigation plan.
6.  Python runs the approved tests and captures actual output.
7.  Deterministic logic evaluates the defined criteria.
8.  A template produces the report; an optional LLM call can summarise
    it if needed.

Cache repeated model results where safe, set token/context limits, log
model usage, and provide a clear fallback if the API quota is exhausted.

### Local model option

Ollama can host compatible local models, depending on hardware. Local
inference may reduce API charges but uses RAM/VRAM, power, and time; it
is not automatically faster or free in total cost. Keep the LLM
interface provider-agnostic so the app can use a hosted provider or a
local model.

------------------------------------------------------------------------

## 8. Cost model

All figures here are planning estimates, not live price quotes. Actual
cost depends on usage, model choice, hosting region, database size,
retention, and whether the app is local or public.

### Software / infrastructure categories

-   Open-source libraries: typically no licence charge for this
    prototype, subject to each project's licence.
-   Local development: can be near ₹0 incremental cost if suitable
    hardware is already available.
-   Hosted LLM API: free tier if available, otherwise usage-based.
-   Hosted PostgreSQL/vector database: local/free-tier options may
    suffice initially; paid tiers vary.
-   Application hosting: local demo or free tier first; paid hosting
    later.
-   Domain: optional; typically a separate annual cost.
-   Engineering labour, hardware purchase, and taxes are excluded from
    the operating estimate.

### Planning bands

  ------------------------------------------------------------------------
  Deployment mode                  Planning estimate Notes
  --------------------- ---------------------------- ---------------------
  Local prototype         ₹0--₹500/month incremental Assumes existing
                              software/service spend computer, local
                                                     database, and low/no
                                                     paid API use

  Small online MVP              ₹1,000--₹5,000/month Illustrative
                                                     allowance, not a
                                                     quote; monitor API
                                                     and hosting use

  Higher usage /              ₹5,000--₹10,000+/month Can rise with model
  stronger deployment                                tokens, compute,
                                                     storage, and stronger
                                                     isolation

  Custom domain            Roughly ₹800--₹1,500/year Illustrative only;
                                                     registrar and domain
                                                     extension affect
                                                     price
  ------------------------------------------------------------------------

**Recommendation:** Do not buy a paid plan just to start. First build
the local vertical slice and measure actual token usage and runtime.
Revisit cost once the prototype has real usage data.

------------------------------------------------------------------------

## 9. Data model (initial proposal)

A simple first version could include these entities/tables:

-   `bugs`: title, description, source, Jira key, priority, timestamps.
-   `investigations`: bug ID, repository, commit SHA, status, start/end
    time.
-   `evidence_items`: source type, source ID/path, line range, content
    hash, provenance.
-   `historical_records`: Jira issue/RCA/PR metadata and searchable
    text.
-   `code_symbols`: repository/commit, file path, symbol name/type,
    start/end lines.
-   `retrieval_runs`: query, retrieval method, candidates, ranking
    metadata.
-   `investigation_steps`: sequence number, action, status, output
    reference.
-   `test_runs`: command, commit, environment, exit code, logs, test
    counts.
-   `verification_results`: policy version, validated facts, verdict,
    explanation.
-   `candidate_patches`: branch/PR/diff references, test status, review
    status.
-   `human_feedback`: reviewer decision and feedback, with access and
    retention controls.

This is a starting proposal, not a final schema. Keep the schema as
small as possible for the first demo.

------------------------------------------------------------------------

## 10. Example user journey

**Illustrative bug:** "Payment total is incorrect when coupon and
discount are combined."

1.  Developer submits the report.
2.  BugLens records the investigation and identifies the repository
    commit.
3.  Historical search checks similar payment issues, RCA documents, and
    PRs.
4.  Code intelligence finds likely functions and related tests.
5.  The evidence pack is passed to the planner.
6.  The planner proposes an ordered plan with explicit hypotheses.
7.  The runner executes relevant tests in a controlled environment.
8.  BugLens stores actual outputs and compares them with declared
    criteria.
9.  The report distinguishes confirmed facts, hypotheses, and unknowns.
10. If in scope, a candidate patch is proposed and re-tested.
11. A human reviews the report and any PR before accepting changes.

Do not present example results as real results. A demonstration must
show actual command output from the code that was run.

------------------------------------------------------------------------

## 11. Evaluation plan

To show that BugLens provides value, evaluate it on a small, clearly
documented set of known defects.

Suggested metrics: - **Code localisation:** Did the system identify the
known affected file/function? - **Historical retrieval:** Was the
relevant prior issue among the top-k results? - **Reproduction:** Did
the defined test reproduce the known failure? - **Verification
integrity:** Were results derived from actual test output and the
declared policy? - **Evidence coverage:** What proportion of factual
report claims have traceable evidence? - **Abstention quality:** Does
the system correctly report insufficient evidence? - **Latency and
cost:** Time and model/API spend per investigation. - **Developer
usefulness:** Reviewer rating and time saved versus a baseline workflow.

Use a fixed evaluation set and report failures as well as successes. Do
not claim that the tool reduces debugging time until measured.

------------------------------------------------------------------------

## 12. Risks and guardrails

-   **Hallucinated root cause:** Label hypotheses and require supporting
    evidence.
-   **False confidence from passing tests:** State exactly what was
    tested and what remains unverified.
-   **Prompt injection in repository/Jira content:** Treat all external
    content as untrusted data.
-   **Unsafe code execution:** Use least privilege, resource limits,
    restricted networking, and an appropriate sandbox.
-   **Secret leakage:** Redact credentials/tokens and restrict log
    access.
-   **Wrong repository/commit:** Record immutable commit identifiers for
    investigations.
-   **API quota exhaustion:** Minimise calls, cache results, show quota
    errors, and support local/fallback modes.
-   **Poor retrieval:** Preserve provenance, evaluate top-k results, and
    avoid presenting similarity as proof.
-   **Autonomous unsafe edits:** Require approval before opening or
    merging changes as configured; always require human review before
    merge.
-   **Scope creep:** Get the end-to-end vertical slice working before
    adding optional features.

------------------------------------------------------------------------

## 13. Presentation-ready summary

### Three major points

1.  **Defect Intelligence:** Connect Jira defects with historical
    issues, code, logs, tests, and PR context.
2.  **Evidence-Driven Investigation:** Use code intelligence and an
    AI-planned workflow to produce traceable hypotheses and
    investigation steps.
3.  **Verified Fixes:** Run controlled tests, evaluate explicit
    verification criteria, and deliver an explainable report with human
    review.

### One-sentence tech stack

**Python + FastAPI \| React + Vite + Tailwind \| PostgreSQL + pgvector +
full-text/fuzzy search \| LangGraph + Gemini/OpenRouter/Ollama \|
Sentence Transformers \| tree-sitter \| pytest \| Docker \| Jira/GitHub
APIs**

### Short architecture explanation for a presentation

"BugLens receives a bug from the developer or Jira, retrieves related
historical knowledge, and analyses the current repository to find
relevant code. An LLM-assisted planner proposes the investigation steps,
while controlled test execution provides real evidence. A deterministic
verification layer evaluates the results and the system produces a
report that separates confirmed facts from hypotheses and sends changes
for human review."

------------------------------------------------------------------------

## 14. Instructions for another LLM

When this file is pasted into another LLM, follow these rules:

1.  Treat this file as the canonical project context unless the user
    provides a newer correction.
2.  Do not mix BugLens with the user's unrelated projects.
3.  Do not claim a feature is implemented, deployed, or tested unless
    the user supplies evidence.
4.  Clearly label statements as **Implemented**, **In Progress**,
    **Planned**, or **Illustrative** when status matters. Based on this
    document alone, the architecture is planned and implementation
    status is unconfirmed.
5.  Keep recommendations aligned with the 16 October demo and 24 October
    MVP milestones when those dates are still relevant.
6.  Prioritise a minimal end-to-end vertical slice over extra agents or
    infrastructure.
7.  Do not invent test results, cost quotes, provider quotas, or
    competitor capabilities.
8.  Use LLMs selectively; favour deterministic Python for parsing,
    search, execution, validation, and reporting.
9.  Make conclusions evidence-backed, state uncertainty, and require
    human review for code changes.
10. When the user asks for code, provide complete runnable code where
    feasible, include file paths and setup instructions, and clearly
    state assumptions.

------------------------------------------------------------------------

## 15. Open decisions to settle during implementation

-   Which single LLM provider/model is used for the first demo?
-   Which sample repository and known defect will be used?
-   Which language/test framework does the first repository use?
-   What minimum evidence is required before a root-cause claim is
    displayed?
-   What exact policy determines a verification pass/fail/blocked
    verdict?
-   Which historical sources are seeded first: Jira export, RCA notes,
    PRs, or a curated dataset?
-   Does the first MVP only recommend a patch, or can it create a draft
    branch/PR?
-   Where will the MVP run: local machine, college demo machine, or
    hosted service?
-   What data may be stored, for how long, and who can access it?

**End of BugLens project context.**
