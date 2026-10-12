# Contributing to BugLens

Four developers, one modular monolith, frozen contracts. These rules keep parallel work from
colliding. Read [`docs/team/TEAM_WORKFLOW.md`](docs/team/TEAM_WORKFLOW.md) for the full process.

---

## 1. Golden rules

1. **Contracts in `shared/` are frozen once agreed.** Changing a field, endpoint, table name, or enum
   requires a PR that updates the code **and** the docs, plus a message to the team.
2. **One owner per folder.** Do not edit another member's owned folder without asking.
3. **No secrets in the repo.** Use `.env` (git-ignored); `.env.example` is the only committed config.
4. **Never fabricate results.** No hard-coded test output, verdicts, or root causes in product code.
5. **Keep `main` green** and runnable.

---

## 2. Branch naming

```
main                            # protected, always runnable
 ├── feature/frontend                 # Member 1
 ├── feature/backend-ai               # Member 2
 ├── feature/retrieval-integrations   # Member 3
 └── feature/code-intelligence        # Member 4
```

- Branch from up-to-date `main`.
- Short-lived sub-branches are fine: `feature/code-intelligence/ast-indexer`.
- Rebase or merge `main` into your branch at least daily.
- Never force-push `main`; never commit to it directly.

---

## 3. Commit conventions

[Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <short summary>
```

- **type**: `feat` | `fix` | `docs` | `refactor` | `test` | `chore` | `build` | `ci`
- **scope**: `frontend` | `backend` | `ai` | `retrieval` | `code-intelligence` | `database` |
  `shared` | `docs`

Examples:

```
feat(backend): add POST /api/v1/investigations
fix(retrieval): handle empty query in keyword search
docs(shared): document HistoryMatch contract
```

Small, focused commits. No secrets, no commented-out code.

---

## 4. Folder ownership

| Member | Owned folders | Branch |
|---|---|---|
| 1 | `frontend/` | `feature/frontend` |
| 2 | `backend/`, `ai/` | `feature/backend-ai` |
| 3 | `retrieval/`, `database/` | `feature/retrieval-integrations` |
| 4 | `code_intelligence/`, `tests/` | `feature/code-intelligence` |

**Shared (coordination required):** `shared/`, `docs/`, `docker-compose.yml`, `.env.example`,
`README.md`, `CONTRIBUTING.md`, `scripts/`, `docker/`.

Full ownership table: [`docs/team/README.md`](docs/team/README.md).

---

## 5. Rules for shared files

- `shared/` — changing a model or enum is a **contract change**. Update the model, update
  `docs/api/API_CONTRACTS.md`, and notify every member whose module imports it.
- `docker-compose.yml`, `.env.example` — Member 2 leads; propose changes via PR.
- `README.md`, `CONTRIBUTING.md`, `docs/` — update the doc that matches your change.

---

## 6. Coordinating API changes

1. Open a PR that changes `shared/api_contracts/` **and** `docs/api/API_CONTRACTS.md` together.
2. Tag Members 1 (types/UI) and 2 (handlers). If a response shape changes, update
   `frontend/src/types/` and the backend response models in the same effort.
3. Add or update an example JSON in `shared/examples/`.
4. Do not merge until the contract doc and the code agree.

---

## 7. Coordinating database changes

1. Add a numbered file to `database/migrations/` (never edit a committed migration).
2. Update `database/schema.sql` and `docs/database/DATABASE_DESIGN.md`.
3. If enum values change, update the CHECK constraint **and** `shared/enums/status.py`.
4. Notify any member whose module reads/writes the affected table.
5. Member 3's review is required for schema changes.

---

## 8. Testing expectations

- Python modules: `pytest <module>/tests -q` passes.
- Frontend: `npm run build` succeeds; `npm test` passes once configured.
- Every new public function has at least one unit test.
- Every bug fix has a regression test.
- Full suite before merge:

```bash
pytest shared/tests backend/tests ai/tests retrieval/tests code_intelligence/tests database/tests tests -q
cd frontend && npm run build
```

---

## 9. Pull requests and code review

1. Push your branch and open a PR into `main`.
2. Fill in the PR checklist (below).
3. Request **one other member** as reviewer. If you touched a shared file, its owner must review too.
4. Address comments; keep the PR focused.
5. **Member 2 (integrator) merges** with squash-merge; delete the branch.

**Reviewers check:** contracts documented, tests pass, no fabricated results, no secrets, no
cross-module imports of internals, docs updated.

### PR checklist

```markdown
## Summary
<what changed and why>

## Contract impact
- [ ] No changes to `shared/` contracts
- [ ] Changed `shared/` (updated docs/api/API_CONTRACTS.md)  ← describe
- [ ] Changed DB schema (migration + docs/database/DATABASE_DESIGN.md)  ← describe

## Verification
- [ ] pytest <module>/tests -q passes
- [ ] frontend build succeeds (frontend PRs)
- [ ] New/changed public function has a test
- [ ] No secrets, no fabricated results, no cross-module internal imports
- [ ] Docs updated where behaviour changed
```

---

## 10. Preventing merge conflicts

1. Rebase/merge `main` into your branch daily.
2. Keep PRs small and single-purpose.
3. Never edit a file you don't own without talking to its owner first.
4. If two members must change `shared/` or `database/` at once, **pair on one PR**.
5. Resolve conflicts in the file's owned folder; re-run the full flow afterwards.
6. If you're blocked for more than 30 minutes, say so in the team channel immediately.
