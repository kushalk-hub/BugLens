# Stage 1 platform guide

This stage adds three connected sections to the existing BugLens app plus a real
GitHub repository registry. It is additive: the existing investigation workflow,
retrieval pipeline, Postgres data and sample repository were preserved.

## What was added

| Area | Implementation |
|---|---|
| Bug Investigation | `/investigate` form with severity, expected/actual behaviour, service, environment and runtime window; persisted in `bug_reports` |
| Developer Confluence | `/confluence` — generate Markdown from a persisted investigation report, review, publish/unpublish internally |
| Proactive Risk Analysis | `/risk` — deterministic score from the indexed defect corpus, test outcomes and code graph, with every driver and weight shown |
| Repository registry | `/repositories` — register a public GitHub URL, clone/fetch it into a named volume, index its Python code graph, reindex on demand |
| Database | Additive migration `database/migrations/0012_stage1_platform.sql` |

## Run it

```bash
# Backend + frontend + Postgres (already configured)
docker compose up -d

# URLs
#   API       http://localhost:8000
#   Frontend  http://localhost:5174
#   Postgres  localhost:5432
```

```bash
# Backend / AI / shared tests
docker exec buglens1-backend-1 sh -c 'cd /app && python -m pytest backend/tests ai/tests shared/tests'

# Code intelligence tests (DB/Docker side-effect suites excluded by design)
docker exec buglens1-backend-1 sh -c 'cd /app && python -m pytest code_intelligence/tests \
  --ignore=code_intelligence/tests/test_change_impact.py \
  --ignore=code_intelligence/tests/test_graphify_to_db.py \
  --ignore=code_intelligence/tests/test_persisted_graph.py \
  --ignore=code_intelligence/tests/test_sandbox_runner.py \
  --ignore=code_intelligence/tests/test_sandbox_policy.py'

# Frontend
cd frontend && npm test && npm run build
```

## Demo flow

1. **Bug Investigation** — open `/investigate`, click *Load BL-001 fixture*, submit,
   then open the report. The report includes historical evidence, code locations,
   tests, graph status, hypotheses and limitations.
2. **Repositories** — open `/repositories`, connect a public GitHub URL
   (for example `https://github.com/psf/requests`, branch `main`). The status moves
   `REGISTERED → CLONING → INDEXING → READY`; the card shows files, symbols and
   edges. Reindex is repeatable and idempotent for the same revision.
3. **Developer Confluence** — open `/confluence`, choose the completed investigation,
   generate a draft, review the Markdown and publish it internally.
4. **Proactive Risk Analysis** — open `/risk`, optionally scope to a connected
   repository and run the analysis. The score page lists the four weighted drivers,
   module ranking and deterministic recommendations.
5. **Sample repository** — see `sample_repos/buglens-demo-app/README.md`.

## API additions

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/repositories` | List registered repositories |
| POST | `/api/v1/repositories` | Register and background-clone/index a public GitHub repo |
| GET | `/api/v1/repositories/{id}` | Status, revision and index stats |
| POST | `/api/v1/repositories/{id}/index` | Reindex (fetch + graph ingest) |
| GET | `/api/v1/documentation` | List generated pages |
| POST | `/api/v1/documentation` | Generate a draft from an investigation |
| GET | `/api/v1/documentation/{id}` | Read a page |
| POST | `/api/v1/documentation/{id}/publish` | Publish internally |
| POST | `/api/v1/documentation/{id}/unpublish` | Return to draft |
| GET | `/api/v1/risk` | Recent analyses |
| POST | `/api/v1/risk/analyze` | Run and persist an analysis |

## Risk formula (transparent, deterministic)

```
score = volume(35) + unresolved(25) + test_failure(20) + graph_surface(10)
level = LOW < 25, MEDIUM < 50, HIGH < 75, CRITICAL >= 75
```

- **volume**: log-scaled count of indexed historical documents, capped at 35.
- **unresolved**: share of documents explicitly marked `WONTFIX`/`INVALID`/
  `INCOMPLETE` or with an `Open`/`In Progress` verification status, capped at 25.
  Empty metadata is *not* counted as unresolved.
- **test_failure**: failed vs passed test runs attached to project investigations.
- **graph_surface**: indexed code edges, capped at 10.
- **recency** is reported as unavailable because most historical rows have no
  `source_modified_at`; it is not guessed.

## Repository limits

- Public GitHub repositories only. Clones run with `GIT_TERMINAL_PROMPT=0`, so a
  private repository fails with a clear error instead of prompting or leaking
  credentials.
- Workspaces live in the `buglens_repos` Docker volume (`/app/data/repositories`).
- Indexing uses the existing BugLens AST graph engine (`build_repo_graph`) and
  persists into `code_nodes`/`code_edges` with repository id + commit SHA.
- Reindexing the same commit is idempotent (`ON CONFLICT DO NOTHING`).

## Deliberately deferred to Stage 2

- Running a full investigation **against an arbitrary registered repository** and
  applying a generated fix to that clone.
- Commit/push and draft-PR creation from the registered-repository workflow
  (the existing sample-repo draft-PR flow remains available).
- External Atlassian Confluence publishing/OAuth.
- Prometheus/Loki integrations and the remaining sections of the original brief.

## Sample application

`sample_repos/buglens-demo-app/` contains three **synthetic** defects with tests,
docs and two Git states:

```bash
cd sample_repos/buglens-demo-app
git tag --list            # buggy-baseline, fixed
python -m pytest          # 7 passed at the fixed HEAD
git checkout buggy-baseline && python -m pytest   # 5 failed, 2 passed
```

See `DEFECT_CATALOG.md` for DEMO-001/002/003 reproduction steps and expected
resolutions. No historical issue IDs are fabricated.
