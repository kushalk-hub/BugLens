# syntax=docker/dockerfile:1
# ---------------------------------------------------------------------------
# BugLens backend image (FastAPI + retrieval + AI workflow).
#
# Build context is the repository root (see docker-compose.yml). Source folders
# are bind-mounted read-only at runtime for live reload; the image carries the
# dependencies and a working default command so it can also run standalone.
#
# No secrets are baked in: DATABASE_URL / OPENROUTER_API_KEY etc. are injected
# at runtime via the environment.
# ---------------------------------------------------------------------------
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Optional ML extras: torch + sentence-transformers for real vector search.
#   docker compose build backend --build-arg INSTALL_ML=true   (or set INSTALL_ML=true in .env)
# Without them the image stays small and retrieval degrades to the deterministic
# TF-IDF fallback instead of failing — the search endpoint reports
# "tfidf-fallback" in `embedding_backend` so this is never invisible.
ARG INSTALL_ML=false

# Runtime dependencies (mirrors pyproject core + the `db` extra).
RUN pip install --no-cache-dir \
    "fastapi>=0.110" \
    "uvicorn[standard]>=0.29" \
    "pydantic>=2.6" \
    "pydantic-settings>=2.6" \
    "httpx>=0.27" \
    "pwdlib[argon2]>=0.2.1" \
    "email-validator>=2.1" \
    "psycopg[binary]>=3.1" \
    "pgvector>=0.2.5" \
    "pytest>=8.0" \
    "langgraph>=0.1" \
    "transformers>=4.40" \
    "prometheus-client>=0.20"

# GPT-2 runs on CPU in the supported Docker configuration. Install the CPU
# wheel explicitly so the general PyPI torch package cannot pull CUDA runtimes.
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu "torch==2.7.1+cpu"

# Graphify-Labs CLI (https://github.com/Graphify-Labs/graphify) — the real code
# graph used in the report. Run offline by the backend: `graphify extract <repo>
# --code-only --no-cluster --out <dir>` then `graphify cluster-only <dir>
# --no-label`. `--code-only` is local AST only, so no API key is needed; the
# page it emits loads vis-network from unpkg.com in the browser.
RUN pip install --no-cache-dir "graphifyy>=0.9.91,<0.10"

# GitHub CLI for draft PR creation (requires GH_TOKEN/GITHUB_TOKEN at runtime).
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates gnupg     && mkdir -p -m 755 /etc/apt/keyrings     && curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg -o /etc/apt/keyrings/githubcli-archive-keyring.gpg     && chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg     && echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" > /etc/apt/sources.list.d/github-cli.list     && apt-get update && apt-get install -y --no-install-recommends gh     && rm -rf /var/lib/apt/lists/*

RUN if [ "$INSTALL_ML" = "true" ]; then \
        echo "Installing ML extras (sentence-transformers + torch)"; \
        pip install --no-cache-dir "sentence-transformers>=2.7"; \
    else \
        echo "Skipping ML extras (INSTALL_ML=false); semantic search will use TF-IDF fallback"; \
    fi

# Copy the application. .dockerignore keeps .venv, node_modules, data/ and
# archive/ out of the build context.
COPY . /app

EXPOSE 8000

# Healthy only when the API answers /health with 200 (which requires the DB).
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=5 \
    CMD python -c "import sys,urllib.request; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/api/v1/health').status == 200 else 1)"

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
