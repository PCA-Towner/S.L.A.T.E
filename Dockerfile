# S.L.A.T.E. Docker Image — RELEASE / STABLE (GPU Variant)
# Modified: 2026-02-09T16:01:00-05:00 | Author: Gemini (Antigravity) | Change: v3.0.0-stable, add Spec 025 modules
# AI Note: When modifying, add a comment with the current date, time, and a 'Gemini' marker.
# Base: NVIDIA CUDA 12.8 Runtime on Ubuntu 22.04 (matches local Blackwell GPU stack)
#
# Build:  docker build -t slate:local -t ghcr.io/synchronizedlivingarchitecture/slate:stable .
# Push:   docker push ghcr.io/synchronizedlivingarchitecture/slate:stable
# K8s:    kubectl apply -k k8s/overlays/local/
#
# Runtimes included:
#   - SLATE Core (orchestrator, dashboard, status)
#   - Agent Router + Agent Workers (ALPHA/BETA/GAMMA/DELTA/COPILOT/ANTIGRAVITY)
#   - Autonomous Loop (self-healing task brain)
#   - Copilot Bridge (VS Code <-> K8s)
#   - Workflow Manager (task lifecycle, PR workflows)
#   - ML Pipeline (model training, codebase indexing, benchmarks)
#   - GPU Manager (dual-GPU load balancing)
#   - ChromaDB client (vector store for RAG)
#   - Semantic Kernel (AI orchestration)
#   - Security guards (ActionGuard, PII scanner, SDK source guard)
#   - Spec 025: Permission Gate, Token Counter, Energy Scheduler, Benchmark Suite
#   - GitHub Actions runner integration
#   - Spec Kit (spec processing, wiki generation)

# ═══════════════════════════════════════════════════════════════════════════════
# Stage 0: Node.js — build Phaser frontends (landing page, Forge game)
# Modified: 2026-02-12T06:00:00Z | Author: COPILOT | Change: Add Node.js build stage for Phaser projects
# ═══════════════════════════════════════════════════════════════════════════════
FROM node:22-alpine AS phaser-builder

WORKDIR /phaser

# Build SLATE Phaser SDK (shared library)
COPY src/slate-phaser-sdk/package.json ./sdk/
RUN cd sdk && npm install
COPY src/slate-phaser-sdk/ ./sdk/
RUN cd sdk && npm run build

# Build landing page
COPY src/slate-landing/package.json ./landing/
RUN cd landing && npm install
COPY src/slate-landing/ ./landing/
RUN cd landing && npm run build

# Build Forge game (if present)
COPY src/forge-of-slate/package.json ./forge/
RUN cd forge && npm install
COPY src/forge-of-slate/ ./forge/
RUN cd forge && npm run build

# ═══════════════════════════════════════════════════════════════════════════════
# Stage 1: Builder — install dependencies (large, cached, discardable)
# ═══════════════════════════════════════════════════════════════════════════════
FROM nvidia/cuda:12.8.0-runtime-ubuntu22.04 AS builder

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.11 \
    python3.11-venv \
    python3.11-dev \
    python3-pip \
    git \
    wget \
    apt-transport-https \
    software-properties-common \
    && wget -q "https://packages.microsoft.com/config/ubuntu/22.04/packages-microsoft-prod.deb" \
    && dpkg -i packages-microsoft-prod.deb \
    && rm packages-microsoft-prod.deb \
    && apt-get update \
    && apt-get install -y --no-install-recommends powershell \
    && rm -rf /var/lib/apt/lists/* \
    && ln -sf /usr/bin/python3.11 /usr/bin/python \
    && ln -sf /usr/bin/python3.11 /usr/bin/python3

WORKDIR /build

# Copy requirements first for layer caching
COPY requirements.txt .

# Install Python dependencies: PyTorch CUDA first, then the rest
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128 \
    && pip install --no-cache-dir -r requirements.txt

# ═══════════════════════════════════════════════════════════════════════════════
# Stage 2: Runtime — slim final image
# ═══════════════════════════════════════════════════════════════════════════════
FROM nvidia/cuda:12.8.0-runtime-ubuntu22.04

LABEL org.opencontainers.image.source="https://github.com/SynchronizedLivingArchitecture/S.L.A.T.E"
LABEL org.opencontainers.image.description="SLATE - Synchronized Living Architecture for Transformation and Evolution (Release GPU)"
LABEL org.opencontainers.image.licenses="EOSL-1.0"
LABEL org.opencontainers.image.version="3.0.0"
LABEL slate.image.type="stable"
LABEL slate.agent.primary="Antigravity"

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Install Python runtime only (no dev headers)
# Install Python runtime and PowerShell
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.11 \
    python3-pip \
    git \
    tini \
    wget \
    apt-transport-https \
    software-properties-common \
    && wget -q "https://packages.microsoft.com/config/ubuntu/22.04/packages-microsoft-prod.deb" \
    && dpkg -i packages-microsoft-prod.deb \
    && rm packages-microsoft-prod.deb \
    && apt-get update \
    && apt-get install -y --no-install-recommends powershell \
    && rm -rf /var/lib/apt/lists/* \
    && ln -sf /usr/bin/python3.11 /usr/bin/python \
    && ln -sf /usr/bin/python3.11 /usr/bin/python3

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.11/dist-packages /usr/local/lib/python3.11/dist-packages
COPY --from=builder /usr/local/bin /usr/local/bin

WORKDIR /slate

# Modified: 2026-02-12T05:14:00-05:00 | Author: Gemini (Antigravity) | Change: Remove models/ (Ollama Modelfiles deleted, vLLM uses HuggingFace cache)
COPY slate/ ./slate/
COPY agents/ ./agents/
COPY slate_core/ ./slate_core/
COPY slate_web/ ./slate_web/
COPY skills/ ./skills/
COPY plugins/ ./plugins/
COPY vendor/ ./vendor/
COPY docs/ ./docs/
COPY specs/ ./specs/
COPY .agent/ ./.agent/
COPY pyproject.toml .
COPY current_tasks.json .
COPY AGENTS.md .
COPY .github/copilot-instructions.md ./.github/copilot-instructions.md
COPY design-tokens.json .
COPY templates/ ./templates/

# Copy K8s & Helm configs (for self-management inside cluster)
COPY k8s/ ./k8s/
COPY helm/ ./helm/

# Copy Phaser static builds from Node.js stage
# Modified: 2026-02-12T06:00:00Z | Author: COPILOT | Change: Copy Phaser build outputs into runtime image
COPY --from=phaser-builder /phaser/landing/dist ./static/landing/
COPY --from=phaser-builder /phaser/forge/dist ./static/forge/

# Set Python path
ENV PYTHONPATH="/slate"
ENV SLATE_MODE=prod
ENV SLATE_DOCKER=1
ENV SLATE_K8S=true
ENV SLATE_VERSION=3.0.0
ENV SLATE_RELEASE=stable
ENV SLATE_AGENT_NAME=Antigravity

# Create non-root user for security
RUN useradd -m -s /bin/bash -u 1000 slate \
    && chown -R slate:slate /slate
USER slate

# Expose service ports
EXPOSE 8080 8081 8082 8083 8084 9090

# Modified: 2026-02-11T22:00:00Z | Author: COPILOT | Change: Fix health endpoint to /health (matches FastAPI), increase start_period
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=10 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health', timeout=5)" || exit 1

# Use tini as init system for proper signal handling
ENTRYPOINT ["tini", "--"]
CMD ["python", "slate/slate_orchestrator.py", "start", "--mode", "prod"]
