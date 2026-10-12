# shared/enums

Canonical `StrEnum` values used across the whole system.

Files:
- `status.py` — `InvestigationStatus`, `StepStatus`, `TestOutcome`, `VerificationStatus`,
  `ReviewDecision`, `SourceType`, `EvidenceType`, `HypothesisStatus`, `WebhookProvider`.
- `__init__.py` — re-exports.

Rules:
- Never hard-code a status string elsewhere; import from here.
- Database CHECK constraints must mirror these values.
- Adding a value requires updating the DB (migration) and docs in the same PR.

Owned by: all members.
