# code_intelligence/tests

Tests for parsing, localisation, the allow-list, and the test runner.

Suggested files:
- `test_ast_indexer.py` — symbols and line ranges on a fixture file.
- `test_localize.py` — planted bug located; low-confidence returns `[]`.
- `test_allowlist.py` — permitted vs rejected commands.
- `test_runner.py` — real pass/fail capture using a tiny fixture repo; timeout handled.

Run: `pytest code_intelligence/tests -q`.

Owner: Member 4.
