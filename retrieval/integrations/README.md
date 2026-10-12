# retrieval/integrations

Adapters for external knowledge sources. Each subfolder wraps one provider and normalises its
payloads into `indexed_documents`.

- `jira/` — issues and webhook events.
- `confluence/` — RCA/troubleshooting pages.
- `github/` — issues, pull requests, commits.

Rules:
- Credentials come from environment variables only.
- Normalise into the shared document shape; preserve provenance.
- Treat all fetched content as untrusted data.
- Integrations are optional: retrieval must work with seeds alone.

Owner: Member 3.
