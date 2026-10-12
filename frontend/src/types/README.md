# frontend/src/types

TypeScript interfaces that **mirror** the frozen Python contracts in `shared/api_contracts/models.py`.

Suggested files:
- `investigation.ts` — `InvestigationCreateRequest`, `InvestigationSummary`, `InvestigationStatusResponse`, `InvestigationStep`.
- `report.ts` — `ReportResponse`, `HistoryMatch`, `CodeLocation`, `Hypothesis`, `TestRun`.
- `enums.ts` — status unions matching `shared/enums/status.py`.
- `errors.ts` — the error envelope type.

Rules:
- Keep these in sync with `docs/api/API_CONTRACTS.md`.
- When a shared contract changes, update these types in the same PR (Member 2 notifies Member 1).

Owner: Member 1 (with Member 2).
