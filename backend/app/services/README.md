# backend/app/services

Business coordination layer. This is where modules are wired together — without depending on their
internals.

Suggested files:
- `investigation_service.py` — create/persist an investigation; run steps in order; update status;
  assemble the report.
- `report_service.py` — turn collected evidence into a `ReportResponse` (delegating the verdict to
  the deterministic function).

Interaction rules:
- Call only the documented public functions of `retrieval/`, `code_intelligence/`, `ai/`.
- Never import another module's internal files.
- One failing step must not crash the whole run; record it and continue where possible.

Owner: Member 2.
