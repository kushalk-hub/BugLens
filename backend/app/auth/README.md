# Backend authentication setup

Authentication uses server-side sessions. The browser receives an opaque session cookie; only its SHA-256 hash is stored in PostgreSQL. Passwords are hashed with the Argon2id implementation recommended by FastAPI's current security guide.

After applying database migrations, create the first administrator interactively:

```text
python scripts/migrate.py
python scripts/bootstrap_admin.py
```

There is no public registration endpoint. A system administrator creates users through `/api/v1/auth/users`, then adds them to projects through the project membership route. The first administrator is assigned to the migrated `legacy` project, which contains existing investigations and indexed documents. Retrieval applies a project filter. The current ingestion tools still write to the `legacy` project; project-scoped ingestion is a follow-up required before new projects can use private historical corpora.

The session cookie is HttpOnly, SameSite=Lax by default, and Secure in production. The CSRF token is returned at login and by `/api/v1/auth/me` through a readable companion cookie; state-changing authenticated requests must send it in `X-CSRF-Token`. Configure `CORS_ALLOW_ORIGINS` with explicit browser origins. Production deployments should use HTTPS and the default production cookie settings.

The only repository mapping currently available is the legacy sample repository. Code operations for newly created projects are rejected until a project-specific repository mapping is implemented.
