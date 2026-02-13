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

- **Primary**: `#B85A3C` (copper)
- **Surface**: `#1B2838` (elevated panels)

# Modified: 2026-02-11T00:00:00Z | Author: COPILOT | Change: Add branding/logo attribution rules for company integrations

---

## Dashboard API Endpoints

### Core Endpoints
| Endpoint | Method | Description |
| `/health` | GET | Health check (`{"status": "ok"}`) |
| `/api/status` | GET | System status (Python, Git, CUDA, runner) |
| `/api/system/gpu` | GET | GPU information via `nvidia-smi` |
| `/api/services` | GET | Service health (Ollama, ChromaDB, etc.) |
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
| **PyTorch** | 2.8.0+cpu locally (CUDA in Docker/K8s) |
| **Ollama** | 12 models, SLI spread (OLLAMA_SCHED_SPREAD=1) |

### SLATE Custom Models
<!-- Modified: 2026-02-13T12:00:00Z | Author: COPILOT | Change: Correct model speeds from aspirational to live-measured, fix GPU assignment to SLI spread -->

| Model | Base | Parameters | GPU | Speed |
|-------|------|------------|-----|-------|
| `slate-coder` | mistral-nemo | 12B | Both (SLI) | ~87 tok/s |
| `slate-fast` | llama3.2 | 3B | Both (SLI) | ~47 tok/s |
| `slate-planner` | mistral | 7B | Both (SLI) | ~124 tok/s |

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

## Grok-Heavy Performance Targets

<!-- Modified: 2026-02-10T20:38:00-05:00 | Author: Antigravity | Change: Add Grok-Heavy performance targets per handoff brief -->
<!-- Other AIs: please add a comment with date, time, and your marker when modifying this section -->

### Current Baseline

| Metric | Value | Target |
|--------|-------|--------|
| **Runtime** | 20s | <12s |
| **Progress** | 100% | 100% |
| **Actionable Artifacts** | 4 | 6+ |
| **MCP/Java Live Test** | Simulated | 100% pass |
| **Installer Auto-Fix Rate** | Manual `git apply` | 100% auto |

### Runtime Improvement Plan

1. **Prompt Compression**: Reduce prompt length by 30% (remove verbose preamble in repeat runs)
2. **Fast-Scan Mode**: `--fast-scan` flag skips full line-by-line for repeat runs
3. **Context Cache**: Pre-load `install_slate.py`, `slate_orchestrator.py`, `slate_startup.py` into Grok context cache
4. **Live Testing**: Integrate real `curl http://127.0.0.1:8081/status` in artifacts instead of simulated output

### Auto-Metrics Logging

Every Grok-Heavy run appends a JSON line to `.slate_grok_analysis.jsonl`:

```json
{
  "analysis_id": "grok-2026-02-10-run",
  "timestamp": "2026-02-10T20:38:00-05:00",
  "duration_ms": 20000,
  "progress": 100,
  "grok_version": "4-heavy",
  "artifacts_generated": 4,
  "mcp_live_test": false,
  "java_ws_test": false,
  "installer_auto_fix": false,
  "improvement_suggestions": ["shorter prompts", "live MCP test", "context caching"]
}
```

Append code (Python):
```python
import json, datetime, pathlib

def log_grok_metrics(analysis_id: str, duration_ms: int, progress: int = 100,
                     artifacts: int = 0, mcp_live: bool = False,
                     java_ws: bool = False, auto_fix: bool = False,
                     suggestions: list = None):
    """Append Grok-Heavy performance metrics to JSONL log."""
    entry = {
        "analysis_id": analysis_id,
        "timestamp": datetime.datetime.now().astimezone().isoformat(),
        "duration_ms": duration_ms,
        "progress": progress,
        "grok_version": "4-heavy",
        "artifacts_generated": artifacts,
        "mcp_live_test": mcp_live,
        "java_ws_test": java_ws,
        "installer_auto_fix": auto_fix,
        "improvement_suggestions": suggestions or [],
    }
    log_path = pathlib.Path(__file__).parent / ".slate_grok_analysis.jsonl"
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return entry
```

### Prompt Template (Next Run)

```text
# GROK-HEAVY: true
# Analysis-ID: grok-2026-02-10-run-[timestamp]
# Target: 12s runtime, 100% progress, live MCP/Java test
/run slate from git
Prioritize: installer auto-fix, live bridge tests, performance metrics
```

---

## File Map

```
grok-slate.html              ← Browser client (open in browser)
slate/mcp_http_bridge.py     ← MCP HTTP bridge (port 8081)
slate/mcp_server.py          ← MCP stdio server (for Claude/Copilot)
agents/slate_dashboard_server.py  ← FastAPI dashboard (port 8080)
install_slate.py             ← Full ecosystem installer (2476 lines)
install_slate_fixed.py       ← Fully-patched installer with --grok-auto-fix
test_slate.sh                ← Test suite (bash) + --live mode
test_slate.ps1               ← Test suite (PowerShell)
.slate_grok_analysis.jsonl   ← Grok-Heavy performance metrics log
design-tokens.json           ← SLATE design tokens (v3.1.0)
GROK_SLATE_RUNTIME.md        ← This document
```
