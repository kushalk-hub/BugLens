# retrieval/webhooks

Ingest webhook events safely.

Suggested files:
- `verify.py` — HMAC signature verification for Jira and GitHub.
- `handler.py` — normalise + persist events; trigger ingestion/processing.

Rules:
- Verify the signature before doing anything else; reject with `401` if invalid.
- Deduplicate on `(provider, external_event_id)`; never reprocess a duplicate.
- Store raw payloads verbatim in `webhook_events`; treat them as untrusted data.

Owner: Member 3.
