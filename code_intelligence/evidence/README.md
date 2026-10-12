# code_intelligence/evidence

Assembles structured code and test evidence for the report.

Suggested files:
- `extract.py` — `extract_evidence(...) -> CodeEvidence` (file, symbol, line ranges, reason).
- `test_evidence.py` — turns a `TestRun` into report-ready facts (command, exit code, counts).

Rules:
- Evidence only — no interpretation of root cause.
- Every claim must carry a file/line reference or a test-run reference.
- Never fabricate; if a value is unknown, leave it null and let the report say so.

Owner: Member 4.
