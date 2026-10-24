# Run a BugLens investigation through a GitHub draft PR

This is the human-approved workflow for the existing bundled BL-001 fixture.
It creates an investigation context pack, asks the configured LLM for a
candidate diff, verifies the diff in an isolated checkout, and opens a **draft**
GitHub pull request only after a person approves the evidence. BugLens does not
merge or deploy.

## Configure once

In the local `.env` file (never commit it), set:

```dotenv
LLM_PROVIDER=openrouter
PATCH_AGENT_PROVIDER=llm
OPENROUTER_API_KEY=<your OpenRouter key>
GITHUB_TOKEN=<fine-grained token for the target repository>
GITHUB_DEFAULT_REPO=OWNER/REPOSITORY
```

The token needs repository metadata read access, contents read/write, and pull
requests read/write. Keep it scoped to the repository that will receive the PR.
`GITHUB_DEFAULT_REPO` must be the GitHub repository containing the same source
paths as the code BugLens analyzed. The bundled BL-001 patch targets
`src/tinyroute/blueprints.py`; it cannot be submitted to the BugLens application
repository. The correct target is a GitHub repository/mirror for that fixture,
or another repository that was actually used for the investigation.

## Start or rebuild the Docker services

From the repository root in PowerShell:

```powershell
docker compose up -d --build postgres backend frontend
docker compose ps
```

Wait for the backend health check, then open `http://localhost:5173`.

## Use the UI

1. Open **New Investigation** and choose **Load BL-001 fixture**.
2. Submit it. Wait for the investigation to finish, then open its report.
3. Review the persisted **Evidence Context** section: issue, retrieval provenance,
   code revision/localization, observability availability, unknowns, and limits.
4. In **Patch Agent**, click **Generate patch**. The provider label shows which
   configured model generated it. Inspect the diff.
5. Click **Verify candidate**. Continue only when the verdict is `VERIFIED` and
   integrity checks pass.
6. Open **Human review queue**, inspect the report, and choose **Accept for
   triage**. This authorizes draft PR creation; it is not an automatic GitHub
   review approval.
7. Return to the report and click **Create GitHub draft PR**. BugLens pushes a
   new `buglens/fix-<investigation-id>` branch and opens a draft PR with the
   Context Pack evidence, source revision, tests, impact, unknowns, and
   limitations in its description.
8. Review and merge the PR through GitHub using your normal repository process.

The draft PR button is disabled unless a candidate exists, verification is
`VERIFIED`, and the stored human review is `APPROVED`. The backend checks those
conditions again. Missing GitHub configuration fails closed and does not create
a branch or PR.

## Current scope

The current analysis and patch generation use the bundled BL-001 `sample_repo`.
The submitted repository must match that source tree. Arbitrary `repo_url` values
in an issue are not cloned for investigation yet. Historical retrieval still
depends on PostgreSQL and available seed/index data; the report must be read with
its retrieval diagnostics and limitations. This flow creates a draft PR only;
it never merges, commits to the working checkout, or deploys.
