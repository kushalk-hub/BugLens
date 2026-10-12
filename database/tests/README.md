# database/tests

Static schema tests (no live database required).

Files:
- `test_schema.py` — asserts expected tables exist, enums match `shared/enums/status.py`, and no
  secret-like columns are present.

Run: `pytest database/tests -q`.

Owner: Member 3.
