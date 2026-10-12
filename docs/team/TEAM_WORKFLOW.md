# BugLens — Team Workflow

Four developers, one modular monolith, frozen contracts. This document defines how we work together
without stepping on each other.

---

## 1. Members and owned folders

| Member | Role | Owned folders | Branch |
|---|---|---|---|
| **1** | Frontend Developer | `frontend/` | `feature/frontend` |
| **2** | Backend & AI Workflow | `backend/`, `ai/` | `feature/backend-ai` |
| **3** | Retrieval, Database & Integrations | `retrieval/`, `database/` | `feature/retrieval-integrations` |
| **4** | Code Intelligence & Testing | `code_intelligence/`, `tests/` | `feature/code-intelligence` |

### Shared folders (coordination required)

| Folder | Who may edit | Rule |
|---|---|---|
| `shared/` | Everyone | Any change is a **contract change**: update `docs/api/API_CONTRACTS.md` and notify all members. |
| `database/schema.sql` | Member 3 (with review) | Schema changes require a migration + doc update + team notice. |
| `docs/` | Everyone | Update the doc that matches your change. |
| `docker-compose.yml`, `.env.example` | Member 2 leads | Everyone may propose; Member 2 merges infrastructure changes. |
| `README.md`, `CONTRIBUTING.md` | Everyone | Keep them accurate; small edits via PR. |
| `sample_repo/` | Member 4 | Everyone depends on it; change the pinned commit only with team agreement. |

> **The rule that prevents 90% of conflicts:** if two members need to change the same file in
> `shared/` or `database/`, they pair on it and update the docs in the same PR.

---

## 2. Branching model

```
main                            (protected, always runnable)
 ├── feature/frontend                 (Member 1)
 ├── feature/backend-ai               (Member 2)
 ├── feature/retrieval-integrations   (Member 3)
 └── feature/code-intelligence        (Member 4)
```

- Branch from up-to-date `main`.
- Short-lived sub-branches are fine: `feature/backend-ai/langgraph-wiring`.
- Rebase on `main` (or merge `main` into your branch) at least daily to stay current.
- `main` is never force-pushed and never pushed to directly.

---

## 3. Commit conventions

[Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <short summary>
```

- **type**: `feat` | `fix` | `docs` | `refactor` | `test` | `chore` | `build` | `ci`
- **scope**: `frontend` | `backend` | `ai` | `retrieval` | `code-intelligence` | `database` | `shared` | `docs`

Small, focused commits. No secrets. No commented-out code.

---

## 4. Pull request workflow

1. Push your branch and open a PR into `main`.
2. Fill in the PR template checklist (section 6).
3. Request **one other member** as reviewer. Touched shared files → their owner must review too.
4. Address review comments. Keep the PR focused.
5. **Member 2 (designated integrator) merges** with squash-merge. Delete the branch.

**Reviewers look for:** contract changes are documented, tests pass, no fabricated results, no
secrets, and no cross-module imports of internals (contracts only).

---

## 5. Integration schedule

| Day | Focus | Exit criterion |
|---|---|---|
| **Day 1** | Agree contracts; scaffold; health endpoint; DB up | `docker compose up` starts everything; `/api/v1/health` returns OK |
| **Day 2** | Parallel build on stubs | Each module's public function returns valid contract objects |
| **Day 3** | First integration | End-to-end run works with at least one real module swapped in |
| **Day 4** | Harden + rehearse | No new features; full run repeats reliably; error states shown |
| **Day 5** | Freeze + demo | Code frozen; backup recording ready |

Integrate **one module at a time**. After each swap, run the full flow before swapping the next.

---

## 6. Integration checklist (paste into every PR)

```markdown
## Summary
<what changed and why>

## Contract impact
- [ ] No changes to `shared/` contracts
- [ ] Changed `shared/` (updated `docs/api/API_CONTRACTS.md`)  ← describe
- [ ] Changed DB schema (added migration + updated `docs/database/DATABASE_DESIGN.md`)  ← describe

## Verification
- [ ] `pytest <module>/tests -q` passes
- [ ] `cd frontend && npm run build` succeeds (frontend PRs)
- [ ] New/changed public function has a unit test
- [ ] No secrets, no fabricated results, no cross-module internal imports
- [ ] Docs updated where behaviour changed

## Reviewer
@<one other member> - and for shared files also @<owner>
```

---

## 7. Conflict resolution

1. **Contract conflict** (two members implement the same interface differently): stop, look at
   `shared/api_contracts/`, and agree on one shape. The doc is the tie-breaker. Update the doc and
   all consumers in one PR.
2. **Merge conflict in a shared file**: the owner of that file resolves it and re-runs the full
   flow.
3. **Unclear ownership**: the integrator (Member 2) decides and records the decision in
   `docs/decisions/`.
4. **Blocked > 30 minutes**: say so in the team channel immediately. Do not sit on it.

---

## 8. Testing requirement before merge

- Backend/AI/Retrieval/Code-Intelligence/Shared: `pytest <module>/tests -q` passes.
- Frontend: `npm run build` succeeds; `npm test` passes when tests exist.
- Every bug fix includes a regression test.
- The full suite must pass before the integrator merges:

```bash
pytest backend/tests ai/tests retrieval/tests code_intelligence/tests shared/tests tests -q
cd frontend && npm run build
```

---

## 9. Daily rhythm

- **Standup (start of day)**: what I did, what I'll do, what blocks me.
- **Sit-down (end of day)**: merge status, integration readiness, next-day plan.
- **Definition of done** for any task: implemented against the contract, unit-tested, docs updated,
  merged via reviewed PR, and reachable from the running app.
