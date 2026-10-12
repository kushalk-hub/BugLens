# shared/examples

Canonical JSON examples for the API contracts. Use these to:

- verify the frontend renders the documented shapes,
- validate responses in tests (`shared/tests/test_contracts.py` loads these files),
- onboard a new developer quickly.

| File | Matches |
|---|---|
| `investigation_request.json` | `InvestigationCreateRequest` |
| `report_response.json` | `ReportResponse` |
| `error_response.json` | `ErrorEnvelope` |

These are **illustrative**, not captured results. Do not present them as real output.
