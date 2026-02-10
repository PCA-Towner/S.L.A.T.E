# SLATE-PROJECT Docker Image
# Isolated mini-SLATE environment for project development
#
# Modified: 2026-02-10T12:00:00Z | Author: Claude Opus 4.5 | Change: Initial implementation
#
# This image provides:
# - Minimal SLATE runtime for project isolation
# - Connection to parent SLATE-USER for services
# - Graceful degradation if parent is unavailable
# - Project-specific workspace

FROM python:3.11-slim

LABEL org.opencontainers.image.title="SLATE-PROJECT"
LABEL org.opencontainers.image.description="Isolated SLATE project container"
LABEL org.opencontainers.image.vendor="SynchronizedLivingArchitecture"
LABEL org.opencontainers.image.source="https://github.com/SynchronizedLivingArchitecture/S.L.A.T.E"

# Environment
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    SLATE_PROJECT_MODE=1

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create app directory
WORKDIR /app

# Install minimal SLATE dependencies
COPY requirements-project.txt /app/
RUN pip install --no-cache-dir -r requirements-project.txt

# Copy SLATE project runtime
COPY slate_project_runtime.py /app/
COPY slate_project_resilience.py /app/

# Create workspace directories
RUN mkdir -p /workspace /data /logs

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import slate_project_runtime; slate_project_runtime.health_check()"

# Default command
CMD ["python", "slate_project_runtime.py"]
