# retrieval/integrations/github

GitHub issues, pull requests, and commit access.

Suggested files:
- `client.py` — REST calls for issues/PRs/commits.
- `mapper.py` — normalise into `indexed_documents` (PR descriptions, commit messages).

Rules:
- Use `GITHUB_TOKEN`; never embed it in code or logs.
- Keep the issue/PR URL as `source_url`.

Owner: Member 3.
