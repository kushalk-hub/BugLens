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

# Repository pinning and disposable Git checkouts are part of the investigation
# and verification path, so the backend runtime needs the Git CLI.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git curl ca-certificates \
    && curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg -o /usr/share/keyrings/githubcli-archive-keyring.gpg \
    && chmod go+r /usr/share/keyrings/githubcli-archive-keyring.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" > /etc/apt/sources.list.d/github-cli.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends gh \
    && rm -rf /var/lib/apt/lists/*

# Windows checkouts are mounted into a Linux container. Without this, git sees
# every CRLF file as modified, which breaks revision-pinned verification and
# the fixture-repository tests.
RUN git config --system core.autocrlf true

# Optional ML extras: torch + sentence-transformers for real vector search.
#   docker compose build backend --build-arg INSTALL_ML=true   (or set INSTALL_ML=true in .env)
# Without them the image stays small and retrieval degrades to the deterministic
# TF-IDF fallback instead of failing — the search endpoint reports
# "tfidf-fallback" in `embedding_backend` so this is never invisible.
ARG INSTALL_ML=false
ARG EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
ENV HF_HOME=/opt/hf-cache \
    SENTENCE_TRANSFORMERS_HOME=/opt/hf-cache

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
    "pytest>=8.0,<10"

RUN if [ "$INSTALL_ML" = "true" ]; then \
        echo "Installing CPU-only torch (avoids multi-GB CUDA wheels)"; \
        pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu "torch>=2.2"; \
        echo "Installing sentence-transformers"; \
        pip install --no-cache-dir "sentence-transformers>=2.7"; \
        echo "Pre-downloading embedding model ${EMBEDDING_MODEL}"; \
        python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('${EMBEDDING_MODEL}')"; \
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
