# retrieval/integrations/jira

Jira REST client and payload normalisation.

Suggested files:
- `client.py` — fetch issues/search; map fields to a normalised document.
- `mapper.py` — Jira issue → `indexed_documents` fields.

Rules:
- Use `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`.
- Map issue key/summary/description; keep the issue URL as `source_url`.
- Never log tokens.

Owner: Member 3.
