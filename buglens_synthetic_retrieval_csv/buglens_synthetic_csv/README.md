# BugLens Synthetic Retrieval Dataset

All records in this package are synthetic and intended for local development, demos, retrieval testing, and evaluation. No live Jira or Confluence integration is used.

## Files
- `bugs.csv`: 500 synthetic bug reports.
- `bug_comments.csv`: linked comments for each bug.
- `bug_logs.csv`: synthetic application log records linked to bugs.
- `rca_documents.csv`: synthetic RCA documents linked to bugs.
- `confluence_documents.csv`: synthetic local knowledge pages (not live Confluence exports).
- `bug_investigations.csv`: candidate causes and investigation notes.
- `bug_resolutions.csv`: resolutions for records marked resolved; synthetic verification examples only.
- `searchable_documents.csv`: denormalized text documents suitable for chunking/embedding and indexing.
- `retrieval_evaluation.csv`: query/expected-result pairs for checking retrieval quality.

## Relationships
- `bug_id` links comments, logs, investigations, and resolutions to bugs.
- `related_bug_id` links knowledge documents to their parent bug.
- IDs such as `RCA-0001` and `CONF-0001` are synthetic local identifiers.
- `source_url` uses a `synthetic://` URI and is not a live URL.

## Recommended ingestion order
1. Import `bugs.csv`.
2. Import `bug_comments.csv` and `bug_logs.csv`.
3. Import RCA and Confluence documents.
4. Import investigations and resolutions.
5. Index `searchable_documents.csv` or build searchable documents from normalized tables.
6. Generate embeddings with the embedding model configured in your project.
7. Run retrieval checks against `retrieval_evaluation.csv`.

## Important
- Do not label these records as real incidents.
- A `VERIFIED` resolution means a synthetic example marked verified for demo/test workflow; it is not production evidence.
- Check your existing schema and loader mappings before importing. Column names may need a small mapping layer.
- The `source` values are provenance labels; there are no Jira or Confluence API calls.
