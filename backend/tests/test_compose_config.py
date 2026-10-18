"""Static checks that the Docker stack runs the real product stack.

The dev compose file used to leave `INVESTIGATION_REPOSITORY` unset, so the
container ran the in-memory repository while Postgres sat unused, and never mounted
`sample_repo` — meaning localisation, test execution and the graph all degraded to
their offline fallbacks without saying so. These assertions pin the wiring so it
cannot silently regress.

No Docker daemon is required: this reads the compose files as text.
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
COMPOSE = (REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
PROD = (REPO_ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8")
DOCKERFILE = (REPO_ROOT / "docker" / "backend.Dockerfile").read_text(encoding="utf-8")
ENV_EXAMPLE = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")


def _backend_block(compose_text: str) -> str:
    """The `backend:` service block, up to the next top-level service."""
    start = compose_text.index("  backend:")
    for marker in ("  frontend:", "  postgres:"):
        try:
            end = compose_text.index(marker, start)
        except ValueError:
            continue
        start_slice = compose_text[start:end]
        if start_slice:
            return start_slice
    return compose_text[start:]


DEV_BACKEND = _backend_block(COMPOSE)
PROD_BACKEND = _backend_block(PROD)


def test_dev_stack_pins_the_postgres_repository():
    """Investigations must persist in Postgres, not vanish with the container."""
    assert "INVESTIGATION_REPOSITORY" in DEV_BACKEND


def test_both_stacks_agree_on_the_repository():
    # Both stacks are literal `postgres`: the container must not inherit an
    # untracked local `.env` value (`memory`) through interpolation.
    assert "INVESTIGATION_REPOSITORY: postgres" in DEV_BACKEND
    assert "INVESTIGATION_REPOSITORY: postgres" in PROD_BACKEND
    assert "INVESTIGATION_REPOSITORY=postgres" in ENV_EXAMPLE


def test_backend_mounts_the_sample_repo():
    """Code intelligence, test execution and the graph all need the repo."""
    assert "./sample_repo:/app/sample_repo" in DEV_BACKEND
    assert "./sample_repo:/app/sample_repo" in PROD_BACKEND


def test_sample_repo_path_is_set_in_the_container():
    assert "SAMPLE_REPO_PATH: /app/sample_repo" in DEV_BACKEND
    assert "SAMPLE_REPO_PATH: /app/sample_repo" in PROD_BACKEND


def test_backend_image_installs_graphify():
    """The real Graphify-Labs CLI, not the built-in fallback renderer."""
    assert "graphifyy" in DOCKERFILE


def test_graphify_artifacts_are_a_named_volume():
    """Artifacts must survive a backend restart instead of vanishing."""
    assert "BUGLENS_GRAPHIFY_DIR: /app/.buglens/graphify" in DEV_BACKEND
    assert "buglens_graphify:/app/.buglens/graphify" in DEV_BACKEND
    assert "buglens_graphify:" in COMPOSE.split("services:")[-1]


def test_documented_llm_settings_are_passed_through():
    """`.env.example` documents these; the container must honour them."""
    for name in ("LLM_REQUEST_TIMEOUT_SECONDS", "LLM_MAX_RETRIES"):
        assert name in DEV_BACKEND, name
        assert name in PROD_BACKEND, name
        assert name in ENV_EXAMPLE, name
