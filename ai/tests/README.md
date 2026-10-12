# ai/tests

Tests for the workflow and the LLM client, using a **fake LLM** (no network).

Suggested files:
- `test_client.py` — validated output, retry-once, fallback when the key is missing.
- `test_graph.py` — step order and that no command is executed.

Run: `pytest ai/tests -q`.

Owner: Member 2.
