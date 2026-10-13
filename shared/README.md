# shared/ — Frozen contracts, enums & errors

Status: **Scaffolded**. The models and enums exist; treat them as the frozen interface for all
modules.

## A. Purpose

`shared/` is the single source of truth for the data shapes and constants that cross module
boundaries. It exists so four developers can build in parallel without inventing conflicting request
formats, response fields, or status strings.

## B. Responsibilities

- Request/response **Pydantic models** for the API.
- Shared workflow models, including the AI planner's `InvestigationPlan`.
- **Enums** for every status/type used anywhere.
- **Error codes** and the common exception.
- **JSON examples** for documentation, tests, and onboarding.

## C. Folder-by-folder explanation

| Folder | What belongs here |
|---|---|
| `api_contracts/` | Pydantic request/response models (`models.py`) and their public re-exports. |
| `enums/` | `status.py` — all `StrEnum`s (investigation, step, test, verification, review, source, evidence, hypothesis, webhook). |
| `errors/` | `codes.py` (error codes + HTTP mapping), `exceptions.py` (`BugLensError`). |
| `examples/` | Canonical JSON payloads and their README. |
| `tests/` | Contract smoke tests. |

## D. Files to create

Already present: `api_contracts/models.py`, `enums/status.py`, `errors/codes.py`,
`errors/exceptions.py`, `examples/*.json`, `tests/test_contracts.py`.

Suggested additions (only if needed):
- `api_contracts/validators.py` — shared reusable validators.
- `examples/investigation_status.json` — an example status response.

## E. Inputs

- Nothing at runtime — these are type definitions imported by other modules.

## F. Outputs

- The models other modules import to validate/build data.

## G. Module interfaces

Define once, import everywhere:

```python
from shared.api_contracts.models import (
    InvestigationCreateRequest, InvestigationSummary, InvestigationStatusResponse,
    HistoryMatch, CodeLocation, Hypothesis, InvestigationPlan, TestRun, ReportResponse,
    WebhookAcceptedResponse, HealthResponse, ErrorEnvelope,
)
from shared.enums.status import (
    SourceType, InvestigationStatus, StepStatus, TestOutcome,
    VerificationStatus, ReviewDecision, EvidenceType, HypothesisStatus, WebhookProvider,
)
from shared.errors import ErrorCode, ERROR_HTTP_STATUS, BugLensError
```

## H. Dependencies

- Runtime: `pydantic>=2.6`.
- No dependency on FastAPI, SQLAlchemy, or any other module — keep it framework-agnostic.

## I. Testing responsibilities

- All example payloads validate against their models.
- Invalid inputs (blank title, bad Jira key) are rejected.
- Enum values match the database CHECK constraints.

## J. Do not implement here

- No HTTP routes, no database access, no LLM calls, no business logic.
- Models must stay provider- and framework-agnostic.

## K. Team ownership

- **Owned by:** all four members.
- **Change process:** any change is a contract change — update the model
  and `docs/api/API_CONTRACTS.md`, then notify the whole team before merging.

`InvestigationPlan` is an internal workflow contract. Its facts must be limited to
user-reported statements or supplied evidence; hypotheses and unknowns remain separate.
Adding this model is a coordinated contract change and requires review from all module owners
before it is merged.
