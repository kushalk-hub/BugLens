# code_intelligence/repository

Repository discovery, commit verification, and safe file walking.

Suggested files:
- `repo.py` — `open_repository(path)`, `verify_commit(sha)`, `iter_source_files(...)`.
- `filters.py` — ignore rules (`.git`, caches, virtualenvs, `tests/` when appropriate).

Rules:
- Only ever operate on the known `sample_repo/` (and later, approved repos).
- Verify the pinned commit before analysis; fail clearly if it does not match.
- Never execute repository code here.

Owner: Member 4.
