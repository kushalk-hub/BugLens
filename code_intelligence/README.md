# code_intelligence/ — Repository analysis, code parsing & test execution

Status: **Planned**. No analysis code exists yet.

## Project workstreams (demo scope)

The demo is split into four workstreams; this folder is the primary home for the one(s) marked for
Member 4. Single source of truth: [`../docs/team/README.md`](../docs/team/README.md).

| # | Workstream | Lead | Co-lead / support | Primary folders |
|---|---|---|---|---|
| 1 | **Core Architecture** — end-to-end workflow design with FastAPI + React | Member 2 (API) | Member 1 (UI) | `backend/`, `frontend/` |
| 2 | **Data & Retrieval Setup** — PostgreSQL + pgvector and hybrid search approach | Member 3 | Member 2 | `database/`, `retrieval/` |
| 3 | **Basic Investigation Workflow** — analyse bug reports and identify relevant code files | Member 4 | Member 2 | `code_intelligence/`, `ai/` |
| 4 | **Evidence-Based Report** — investigation summaries with code context and findings | Member 2 (assembly) | Member 1 (UI), Member 4 (evidence) | `ai/`, `backend/`, `frontend/` |

**Your focus (Member 4):** **Workstream 3** — repository analysis, parsing/symbols, `localize`
(identify the relevant code files), controlled test execution, and structured code evidence; plus the
cross-module demo tests in `../tests/`.

## A. Purpose

Connects a bug report to the repository: it discovers the repository, parses source code into
symbols, localises the files/functions most likely involved, finds and runs permitted tests, and
extracts structured **code evidence** and **test evidence** for the report.

## B. Responsibilities

- Repository discovery and checkout at a pinned commit.
- Source parsing and symbol extraction (Python `ast` first; tree-sitter later).
- Relevant file/function/test identification (`localize`).
- Test discovery and **controlled execution** with a real captured result.
- Exit-code, summary, timing, and error capture.
- Structured `CodeLocation`, `TestRun`, and `CodeEvidence` outputs.

## C. Folder-by-folder explanation

| Folder | What belongs here |
|---|---|
| `repository/` | Repo discovery, commit verification, safe file walking/filtering. |
| `parsing/` | Language parsers; `ast_indexer` (Python) and later tree-sitter adapters. |
| `symbols/` | Symbol model, scoring, and `localize(...)`. |
| `test_runner/` | Discover tests, build the permitted command, run in the sandbox, capture results. |
| `evidence/` | Assemble code + test evidence; attach file/line references. |
| `tests/` | Tests for parsing, localisation, and the runner (with a fake sandbox). |

## D. Files to create

| Suggested file | Contains |
|---|---|
| `repository/repo.py` | `open_repository(path)`, `verify_commit(sha)`, file walking/ignore rules. |
| `parsing/ast_indexer.py` | `index_symbols(path) -> list[Symbol]` using Python `ast`. |
| `symbols/localize.py` | `localize(bug, history) -> list[CodeLocation]` (deterministic scoring). |
| `symbols/model.py` | The internal `Symbol` dataclass/model. |
| `test_runner/runner.py` | `run_tests(commit_sha, command) -> TestRun` (allow-list + sandbox). |
| `test_runner/allowlist.py` | Validates a permitted test command before running it. |
| `evidence/extract.py` | `extract_evidence(...) -> CodeEvidence` with file/line refs. |
| `tests/test_localize.py`, `tests/test_runner.py` | Tests. |

## E. Inputs

- Repository path + pinned commit SHA.
- Bug context (`title`, `description`, `repro_steps`, `stack_trace`).
- Optional `affected_files` hints from `HistoryMatch` records.
- An approved, allow-listed test command.

## F. Outputs

- `list[CodeLocation]` — candidate files/functions with a `reason` (never "root cause").
- `TestRun` — exact command, commit, exit code, passed/failed counts, stdout/stderr, timings.
- `CodeEvidence` — structured references for the report.

## G. Module interfaces

- **Exposes:** `localize(bug, history)`, `run_tests(commit_sha, command)`,
  `extract_evidence(...)`.
- **Consumes:** `shared/api_contracts.models` (`CodeLocation`, `TestRun`).
- **Consumed by:** the backend/`ai/` workflow; the report builder uses its evidence.

## H. Dependencies

- Runtime: Python `ast` (stdlib), `subprocess`, pytest (invoked in `sample_repo`).
- Infra: Docker sandbox for controlled execution.
- Env: `SAMPLE_REPO_PATH`, `SAMPLE_REPO_COMMIT_SHA`, `TEST_TIMEOUT_SECONDS`, `SANDBOX_*`.

## I. Testing responsibilities

- `localize(bug)` returns the planted function in the top results with correct line numbers.
- `localize` returns `[]` when evidence is below threshold.
- `run_tests` captures real output (exit code 0 pass, 1 fail); timeout → error, not a crash.
- The allow-list rejects any command that is not a permitted `pytest` invocation.

## J. Do not implement here

- No HTTP routes or report rendering (that is `backend/`).
- No embeddings/search (that is `retrieval/`).
- No LLM prompts (that is `ai/`).
- No verdict decisions.

## K. Team ownership

- **Primary owner:** Member 4 (Code Intelligence & Testing).
- **Collaborators:** Member 3 (`affected_files` hints), Member 2 (return-type contracts), Member 1
  (how code locations are shown in the report).
