# frontend/src/services

The API client layer. **The only place the frontend performs HTTP calls.**

Suggested files:
- `apiClient.ts` — fetch wrapper: base URL, JSON headers, error-envelope parsing, timeouts.
- `investigations.ts` — `createInvestigation`, `getInvestigation`, `getReport`.
- `health.ts` — backend health check.

Rules:
- Read the base URL from `VITE_API_BASE_URL`.
- Map the shared error envelope to typed errors.
- Never embed secrets or provider keys.

Owner: Member 1.
