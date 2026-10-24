# ==============================================================================
# BugLens Test Execution Sandbox
# Hardened container for isolated, unprivileged test execution (ADR-0006, P0-7).
#
# Invariants:
# - Runs as nobody:nogroup (uid 65534)
# - No network access at runtime (--network=none)
# - Read-only root filesystem (--read-only) with /tmp tmpfs
# - Zero credentials or secrets in image
# ==============================================================================

FROM python:3.11-slim

# Prevent Python from writing .pyc files and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=0 \
    HOME=/tmp

# Install test dependencies (pytest, pytest-cov)
RUN pip install --no-cache-dir \
    pytest>=8.0.0 \
    pytest-cov>=4.1.0

# Create workspace directory with restricted permissions
WORKDIR /workspace

# Switch to unprivileged user (nobody:nogroup)
USER 65534:65534

# Default test command
CMD ["pytest"]
