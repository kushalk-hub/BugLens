# retrieval/integrations/confluence

Confluence RCA/troubleshooting document retrieval.

Suggested files:
- `loader.py` — load exported pages (Markdown/HTML) into documents.
- `client.py` — optional Confluence REST client (later).

Rules:
- The safe path (exported files) is preferred for the MVP; no credentials required.
- Keep the page URL as provenance.
- RCA pages are the primary historical source and are **synthetic** in the demo.

Owner: Member 3.
