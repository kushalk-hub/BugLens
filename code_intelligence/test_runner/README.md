# code_intelligence/test_runner

Discovers and runs permitted tests in a controlled sandbox, capturing real results.

Suggested files:
- `discover.py` — find relevant test files/functions.
- `allowlist.py` — validate a command (must be a permitted `pytest` invocation inside the repo).
- `runner.py` — execute with timeout; capture exit code, stdout/stderr, counts, timings.

Rules:
- **Never** run an arbitrary or LLM-supplied command; enforce the allow-list.
- Only run inside the known sample repository (in a restricted container).
- Capture exact output; on timeout/failure set `error` — never fake a result.
- Docker is convenience isolation, not a full security boundary (documented limitation).

Owner: Member 4.
