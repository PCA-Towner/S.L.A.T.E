# GROK-SLATE Runtime Documentation
<!-- Modified: 2026-02-10T19:15:00Z | Author: COPILOT | Change: Create Grok Heavy integration runtime doc -->

## Overview

**Grok-SLATE** is the browser-based interface for the S.L.A.T.E. (Synchronized Living Architecture
for Transformation and Evolution) local-first AI agent orchestration framework.

| Component | File | Port | Purpose |
|-----------|------|------|---------|
| **Browser Client** | `grok-slate.html` | — | Standalone HTML file, opens in any browser |
| **Dashboard API** | `agents/slate_dashboard_server.py` | 8080 | FastAPI backend (50+ REST endpoints) |
| **MCP HTTP Bridge** | `slate/mcp_http_bridge.py` | 8081 | Optional REST bridge for MCP tools |
| **MCP Server** | `slate/mcp_server.py` | stdio | JSON-RPC MCP server (15+ tools) |

**ALL traffic stays on `127.0.0.1`** — zero external calls, zero telemetry.

---

## Quick Start

### 1. Clone & Install
```bash
git clone https://github.com/SynchronizedLivingArchitecture/S.L.A.T.E.git
cd S.L.A.T.E
python install_slate.py
```

### 2. Start Dashboard
```bash
# PowerShell (Windows)
.\.venv\Scripts\python.exe agents/slate_dashboard_server.py

# Bash (Linux/macOS)
.venv/bin/python agents/slate_dashboard_server.py
```

### 3. Open Browser Client
Open `grok-slate.html` in any modern browser. It connects to `http://127.0.0.1:8080`.

### 4. Optional: Start MCP HTTP Bridge
```bash
.\.venv\Scripts\python.exe slate/mcp_http_bridge.py
# → http://127.0.0.1:8081
```

---

## Browser Client Panels

The `grok-slate.html` client provides 8 live-updating panels:

| Panel | Endpoint | Refresh | Description |
|-------|----------|---------|-------------|
| **System Status** | `/api/status` | 30s | Python, Git, CUDA versions |
| **GPU Monitor** | `/api/system/gpu` | 30s | GPU utilization, VRAM, temperature |
| **Services** | `/api/services` | 30s | Ollama, ChromaDB, dashboard health |
| **Ollama Models** | `/api/system/ollama` | 30s | Loaded models, VRAM allocation |
| **Kubernetes** | `/api/kubernetes/status` | 30s | Pod status, deployments |
| **Tasks** | `/api/tasks` | 30s | Workflow tasks (pending/active/complete) |
| **MCP Bridge** | `http://127.0.0.1:8081/health` | Manual | MCP tool availability |
| **Protocol Runner** | `/api/slate/run-protocol` | Manual | Execute SLATE protocol commands |

### Design Tokens

The client uses SLATE design tokens from `design-tokens.json`:
- **Background**: `#0D1B2A` (blueprint dark)
- **Primary**: `#B85A3C` (copper)
- **Accent**: `#98C1D9` (light blue)
- **Surface**: `#1B2838` (elevated panels)

---

## Dashboard API Endpoints

### Core Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check (`{"status": "ok"}`) |
| `/api/status` | GET | System status (Python, Git, CUDA, runner) |
| `/api/system/gpu` | GET | GPU information via `nvidia-smi` |
| `/api/services` | GET | Service health (Ollama, ChromaDB, etc.) |
| `/api/tasks` | GET | Workflow tasks from `current_tasks.json` |
| `/api/system/ollama` | GET | Ollama models and VRAM usage |

### Protocol Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/slate/run-protocol` | POST | Execute any SLATE protocol command |
| `/api/orchestrator` | GET | Service orchestrator status |
| `/api/runner` | GET | GitHub Actions runner status |
| `/api/workflows` | GET | CI/CD workflow runs |

### System Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/system/specs` | GET | Development reference system specs |
| `/api/analytics` | GET | Token usage and cost analytics |
| `/api/alignment` | GET | Codebase alignment metrics |
| `/api/benchmark/latest` | GET | Latest benchmark results |

### Kubernetes Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/kubernetes/status` | GET | K8s cluster overview |
| `/api/kubernetes/health` | GET | Pod health check |
| `/api/kubernetes/logs/{component}` | GET | Component logs |

### Docker Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/docker/status` | GET | Docker container status |
| `/api/docker/health` | GET | Container health |
| `/api/docker/stats` | GET | Container resource usage |

---

## MCP HTTP Bridge

The MCP HTTP Bridge (`slate/mcp_http_bridge.py`) exposes 15 MCP tools as REST endpoints:

```
GET http://127.0.0.1:8081/health          → Bridge health
GET http://127.0.0.1:8081/tools           → List all tools
GET http://127.0.0.1:8081/tool/status     → System status
GET http://127.0.0.1:8081/tool/runtime    → Runtime integrations
GET http://127.0.0.1:8081/tool/workflow   → Workflow status
GET http://127.0.0.1:8081/tool/hardware   → Hardware info
GET http://127.0.0.1:8081/tool/benchmark  → Benchmarks
GET http://127.0.0.1:8081/tool/gpu        → GPU manager
GET http://127.0.0.1:8081/tool/orchestrator → Service orchestrator
GET http://127.0.0.1:8081/tool/runner     → Runner status
GET http://127.0.0.1:8081/tool/chromadb   → ChromaDB status
GET http://127.0.0.1:8081/tool/k8s        → Kubernetes status
GET http://127.0.0.1:8081/tool/alignment  → Alignment metrics
GET http://127.0.0.1:8081/tool/analytics  → Cost analytics
GET http://127.0.0.1:8081/tool/workflow_cleanup → Task cleanup
GET http://127.0.0.1:8081/tool/workflow_enforce → Enforce completion
GET http://127.0.0.1:8081/tool/adaptive   → Adaptive instructions
```

---

## Test Suite

### Running Tests

**PowerShell** (recommended on Windows):
```powershell
.\test_slate.ps1 -Verbose
```

**Bash** (Git Bash, WSL, Linux, macOS):
```bash
bash test_slate.sh
```

### Test Categories

| Category | Tests | What's Checked |
|----------|-------|----------------|
| **Syntax & Compilation** | 13 | `py_compile` + AST parse on all core modules |
| **Installer Self-Check** | 1 | `install_slate.py --check` (15 internal checks) |
| **Runtime Integration** | 2 | `slate_status --quick`, `slate_runtime --check-all` |
| **Workflow Manager** | 1 | `slate_workflow_manager --status` |
| **MCP Tools** | 1 | `mcp_http_bridge --list` |
| **Dashboard Endpoints** | 3 | `/health`, `/api/status`, `/api/system/gpu` |
| **File Existence** | 11 | Core artifacts present in repo |
| **Unit Tests** | 1 | `pytest tests/` (if available) |

### Expected Results

On a properly configured SLATE system:
- **Pass Rate**: 90-100%
- **Syntax checks**: 100% (all modules compile clean)
- **Installer --check**: 15/15
- **Dashboard endpoints**: Depend on dashboard being running
- **pytest**: Depends on test dependencies being installed

### JSON Output

```powershell
.\test_slate.ps1 -Json
```

Returns machine-readable JSON with timestamp, pass/fail counts, and per-test results.

---

## Development Reference System

| Component | Specification |
|-----------|---------------|
| **CPU** | Intel Core Ultra 9 285K — 24C/24T, Arrow Lake |
| **GPU 0** | NVIDIA GeForce RTX 5070 Ti — 16 GB GDDR7, Blackwell |
| **GPU 1** | NVIDIA GeForce RTX 5070 Ti — 16 GB GDDR7, Blackwell |
| **Total VRAM** | 32 GB GDDR7 |
| **RAM** | 64 GB DDR5-6000 |
| **OS** | Windows 11 Build 26200 |
| **Python** | 3.11.9 via `.venv` |
| **PyTorch** | 2.10.0+cu128 (CUDA 12.8) |
| **Ollama** | 0.15.6 (11 models) |

### SLATE Custom Models

| Model | Base | Parameters | GPU | Speed |
|-------|------|------------|-----|-------|
| `slate-coder` | mistral-nemo | 12B | GPU 0 | ~100 tok/s |
| `slate-fast` | llama3.2 | 3B | GPU 1 | ~308 tok/s |
| `slate-planner` | mistral | 7B | GPU 0 | ~154 tok/s |

---

## Security Model

- **All bindings**: `127.0.0.1` only — never `0.0.0.0`
- **No telemetry**: ChromaDB telemetry disabled, no external analytics
- **ActionGuard**: Blocks destructive commands, network exposure, dynamic execution
- **PII Scanner**: Detects API keys, tokens, credentials before GitHub sync
- **SDK Source Guard**: Only trusted publishers (Microsoft, NVIDIA, Meta, Google, HF)

---

## Troubleshooting

### Dashboard Not Responding
```bash
# Check if running
python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=3).read())"

# Start it
.\.venv\Scripts\python.exe agents/slate_dashboard_server.py
```

### Port 8080 Occupied
The dashboard falls back to port 8085. Update `grok-slate.html`'s `BASE_URL` constant if needed.

### `/api/services` Timeout
This endpoint probes Ollama (11434), Foundry Local (5272), and LM Studio (1234) sequentially.
If those services are down, expect ~15s timeout. The browser client handles this with an 8s abort.

### MCP Bridge Not Running
```bash
# Check
python slate/mcp_http_bridge.py --list

# Start
.\.venv\Scripts\python.exe slate/mcp_http_bridge.py
```

---

## File Map

```
grok-slate.html              ← Browser client (open in browser)
slate/mcp_http_bridge.py     ← MCP HTTP bridge (port 8081)
slate/mcp_server.py          ← MCP stdio server (for Claude/Copilot)
agents/slate_dashboard_server.py  ← FastAPI dashboard (port 8080)
install_slate.py             ← Full ecosystem installer (2447 lines)
test_slate.sh                ← Test suite (bash)
test_slate.ps1               ← Test suite (PowerShell)
design-tokens.json           ← SLATE design tokens (v3.1.0)
GROK_SLATE_RUNTIME.md        ← This document
```
