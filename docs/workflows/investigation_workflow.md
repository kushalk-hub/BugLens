# Investigation Workflow

Status: **Planned**.

## Overview

An investigation moves a bug report through fixed steps, collecting evidence at each. The workflow
is coordinated by the backend (and, from the MVP onward, expressed as a LangGraph graph in `ai/`).

## Steps

| # | Step | Owner module | Produces |
|---|---|---|---|
| 1 | Intake & validation | `backend/` | investigation record + pinned commit |
| 2 | Historical retrieval | `retrieval/` | ranked `HistoryMatch` list |
| 3 | Repository analysis | `code_intelligence/` | candidate `CodeLocation` list |
| 4 | AI planning | `ai/` | hypotheses + ordered steps |
| 5 | Test execution | `code_intelligence/` | real `TestRun` |
| 6 | Evidence extraction | `code_intelligence/` | structured code/test evidence |
| 7 | Verification | reporting layer (`backend/`/shared policy) | `VerificationStatus` |
| 8 | Report assembly | `backend/` | `ReportResponse` |
| 9 | Human review | `frontend/` + `backend/` | `ReviewDecision` |

Each step updates its `StepStatus` so the frontend can show live progress. A failing step is marked
`FAILED` with a message; the run continues where possible and still produces an honest report.

## Three supported scenarios

- **A — Match found.** Retrieval returns ranked matches; their `affected_files` seed localisation as
  hints. Matches are supporting context, never proof.
- **B — No match.** Retrieval returns `[]` (valid). The workflow continues from repository analysis
  only and records "no historical match" as a limitation.
- **C — Insufficient evidence.** Nothing localised above threshold and no test reproduced a failure.
  Verification returns `NEEDS_REVIEW` / insufficient evidence; the report lists what is missing. The
  system never invents a cause.

## Safety rules

- External content (Jira, Confluence, code, logs, webhook payloads) is untrusted **data**.
- The LLM proposes; it never executes commands or decides the verdict.
- Tests only run inside the known sample repository, via an allow-listed command.
- Human approval is required before any patch is applied or any external write occurs.
