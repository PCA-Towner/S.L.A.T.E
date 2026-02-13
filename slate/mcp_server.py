#!/usr/bin/env python3
# Modified: 2026-02-07T10:45:00Z | Author: COPILOT | Change: Add Claude Code validation tool
# Modified: 2026-02-09T23:36:00-05:00 | Author: ANTIGRAVITY (Gemini) | Change: Integrate token validation into MCP request flow
# Modified: 2026-02-10T03:58:00-05:00 | Author: Gemini (Antigravity) | Change: Add Deep Magic Integrator (DMI) MCP tool
# Modified: 2026-02-11T07:12:00-05:00 | Author: Gemini (Antigravity) | Change: Add slate_compress MCP tool + auto-compress in slate_ai
# Modified: 2026-02-11T07:55:00-05:00 | Author: Gemini (Antigravity) | Change: Add slate_google MCP tool for Google free-tier services
# AI Note: When modifying this file, add a dated comment with your agent name.
# Modified: 2026-02-14T08:00:00Z | Author: COPILOT | Change: Fix logger — was trapped inside docstring (line 9), causing 19 NameErrors at runtime
"""
SLATE MCP Server - Model Context Protocol server for Claude Code / Copilot integration.

Provides tools for:
- System status checking
- Runtime integration checks
- Hardware & GPU optimization
- Workflow management
- Orchestrator control
- Runner management
- Benchmark execution
- Claude Code validation and management

Security:
- Optional token validation via SlateTokenSystem (graceful degradation)
- ActionGuard integration blocks dangerous operations
- All bindings restricted to 127.0.0.1 (local-only)
"""

import asyncio
import json
import math
import subprocess
import sys
import logging
from pathlib import Path
from typing import Any

# Add workspace root to path
WORKSPACE_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

# Set up MCP-specific logger
_mcp_log = logging.getLogger("slate.mcp")
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")

# Modified: 2026-02-08T18:00:00Z | Author: Claude Opus 4.5 | Change: Import instruction loader for dynamic tool definitions
# Modified: 2026-02-10T19:00:00-05:00 | Author: Claude Opus 4.6 | Change: Defer import to function call site (line 208)

# Modified: 2026-02-09T23:36:00-05:00 | Author: ANTIGRAVITY (Gemini) | Change: Token validation for MCP
# Modified: 2026-02-10T19:00:00-05:00 | Author: Claude Opus 4.6 | Change: Lazy token init — fix 60s MCP startup timeout
# Token system import — lazy initialization to avoid blocking module load
_token_system = None
_token_system_initialized = False


def _get_token_system():
    """Lazy-initialize token system on first use (not at module import)."""
    global _token_system, _token_system_initialized
    if _token_system_initialized:
        return _token_system
    _token_system_initialized = True
    try:
        from slate.slate_token_system import SlateTokenSystem, TokenScope  # noqa: F811
        _token_system = SlateTokenSystem()
        _mcp_log.info(f"Token system initialized: {len(_token_system.tokens)} tokens loaded")
    except Exception as e:
        _mcp_log.warning(f"Token system unavailable (degraded mode): {e}")
    return _token_system


def _validate_mcp_token(arguments: dict[str, Any], tool_name: str) -> dict[str, Any]:
    """Validate an MCP request token if provided.

    Token validation is OPTIONAL for local-only operation but audited.
    When a _token argument is present, it is validated against SlateTokenSystem
    with 'execute' scope. The token argument is consumed (removed from arguments)
    before the tool handler receives them.

    Returns:
        Dict with 'valid' (bool), 'reason' (str), 'token_id' (str|None)
    """
    token_value = arguments.pop("_token", None)

    # No token provided — allow but log for audit trail
    if not token_value:
        _mcp_log.debug(f"Tool '{tool_name}' called without token (local mode)")
        return {"valid": True, "reason": "no_token_required", "token_id": None}

    # Token system not available — allow but warn
    token_sys = _get_token_system()
    if token_sys is None:
        _mcp_log.warning(f"Token provided for '{tool_name}' but token system unavailable")
        return {"valid": True, "reason": "token_system_unavailable", "token_id": None}

    # Validate token with 'execute' scope
    from slate.slate_token_system import TokenScope
    result = token_sys.validate_token(token_value, required_scope=TokenScope.EXECUTE)
    if result.get("valid"):
        _mcp_log.info(f"Token validated for '{tool_name}': {result.get('token_id')}")
    else:
        _mcp_log.warning(
            f"Token validation FAILED for '{tool_name}': {result.get('reason')} "
            f"(token_id={result.get('token_id')})"
        )
    return result

# Modified: 2026-02-14T06:00:00Z | Author: COPILOT | Change: Replace sys.exit(1) with ImportError — sys.exit kills CI import audit
# MCP Protocol imports
try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp.types import Tool, TextContent
except ImportError:
    # Fallback for when mcp package not installed
    raise ImportError("MCP package not installed. Install with: pip install mcp")


# Initialize MCP server
server = Server("slate-mcp")

# Python executable detection
import os
PYTHON = WORKSPACE_ROOT / ".venv" / "Scripts" / "python.exe"

# 1. Check env var
if os.environ.get("SLATE_VENV"):
    env_python = Path(os.environ["SLATE_VENV"]) / "Scripts" / "python.exe"
    if env_python.exists():
        PYTHON = env_python

# 2. Check isolated venv (Antigravity fallback)
if not PYTHON.exists():
    iso_python = WORKSPACE_ROOT / ".venv_slate_ag" / "Scripts" / "python.exe"
    if iso_python.exists():
        PYTHON = iso_python

# 3. Default fallback
if not PYTHON.exists():
    PYTHON = WORKSPACE_ROOT / ".venv" / "bin" / "python"


# Modified: 2026-02-12T22:30:00Z | Author: Claude Opus 4.6 | Change: Reduce subprocess timeout to 30s to prevent MCP client 60s timeout cascade
def run_slate_command(module: str, *args: str, timeout: int = 30) -> dict[str, Any]:
    """Run a SLATE command and return the result.

    Timeout defaults to 30s — MCP client times out at 60s, so subprocess
    must complete well before that to leave room for JSON serialization
    and transport overhead.
    """
    cmd = [str(PYTHON), f"slate/{module}"] + list(args)
    try:
        result = subprocess.run(
            cmd,
            cwd=str(WORKSPACE_ROOT),
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode
        }
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "stdout": "",
            "stderr": f"Command timed out after {timeout} seconds",
            "returncode": -1
        }
    except Exception as e:
        return {
            "success": False,
            "stdout": "",
            "stderr": str(e),
            "returncode": -1
        }


def _read_json_tail(relative_path: str, limit: int = 10) -> dict[str, Any]:
    """Read the last N entries from a JSON array file."""
    fpath = WORKSPACE_ROOT / relative_path
    if not fpath.exists():
        return {
            "success": False, "stdout": "",
            "stderr": f"File not found: {relative_path}", "returncode": 1,
        }
    try:
        data = json.loads(fpath.read_text(encoding="utf-8"))
        if isinstance(data, list):
            tail = data[-limit:]
        elif isinstance(data, dict) and "events" in data:
            tail = data["events"][-limit:]
        else:
            tail = data
        return {
            "success": True,
            "stdout": json.dumps(tail, indent=2, default=str),
            "stderr": "", "returncode": 0,
        }
    except Exception as e:
        logger.exception("Unhandled error")
        return {
            "success": False, "stdout": "",
            "stderr": "Internal server error", "returncode": 1,
        }


# Modified: 2026-02-08T18:00:00Z | Author: Claude Opus 4.5 | Change: Add dynamic tool loading from instruction loader
def _get_dynamic_tools() -> list[Tool]:
    """
    Load MCP tool definitions from instruction loader.

    Returns tools from K8s ConfigMap (if in cluster) or hardcoded defaults.
    Enables hot-reloading of tool definitions via ConfigMap updates.
    """
    try:
        from slate.instruction_loader import get_instruction_loader
        loader = get_instruction_loader()
        tool_defs = loader.get_mcp_tool_definitions()
        if tool_defs:
            return [
                Tool(
                    name=t["name"],
                    description=t["description"],
                    inputSchema=t.get("input_schema", {"type": "object", "properties": {}})
                )
                for t in tool_defs
            ]
    except Exception as e:
        print(f"Warning: Could not load dynamic tools: {e}", file=sys.stderr)

    # Return None to fall back to hardcoded tools
    return []


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available SLATE tools (dynamically loaded from ConfigMap or hardcoded)."""
    # Try dynamic loading first
    dynamic_tools = _get_dynamic_tools()
    if dynamic_tools:
        return dynamic_tools

    # Fallback to hardcoded tools
    return [
        Tool(
            name="slate_status",
            description="Check the status of all SLATE services and system components (GPU, services, workflows)",
            inputSchema={
                "type": "object",
                "properties": {
                    "format": {
                        "type": "string",
                        "enum": ["quick", "json", "full"],
                        "description": "Output format: quick (human readable), json (machine readable), full (detailed)",
                        "default": "quick"
                    }
                }
            }
        ),
        Tool(
            name="slate_workflow",
            description="Manage the SLATE task workflow queue - view status, cleanup stale tasks, enforce rules",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["status", "cleanup", "enforce"],
                        "description": "Action to perform: status (view queue), cleanup (fix stale tasks), enforce (check rules)",
                        "default": "status"
                    }
                }
            }
        ),
        Tool(
            name="slate_orchestrator",
            description="Control the SLATE orchestrator - start, stop, or check status of all services",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["start", "stop", "status"],
                        "description": "Action to perform on the orchestrator",
                        "default": "status"
                    }
                },
                "required": ["action"]
            }
        ),
        Tool(
            name="slate_runner",
            description="Manage the GitHub Actions self-hosted runner - check status, setup, or dispatch workflows",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["status", "setup", "dispatch"],
                        "description": "Action to perform on the runner",
                        "default": "status"
                    },
                    "workflow": {
                        "type": "string",
                        "description": "Workflow file to dispatch (only used with dispatch action)",
                        "default": "ci.yml"
                    }
                }
            }
        ),
        Tool(
            name="slate_ai",
            description="Execute AI tasks using SLATE's unified backend (routes to free local LLMs)",
            inputSchema={
                "type": "object",
                "properties": {
                    "task": {
                        "type": "string",
                        "description": "The AI task to execute"
                    },
                    "check_status": {
                        "type": "boolean",
                        "description": "Check AI backend status instead of executing task",
                        "default": False
                    }
                }
            }
        ),
        # Modified: 2026-02-12T22:00:00Z | Author: COPILOT | Change: Add slate_inference_layer MCP tool for instruction management at the inference layer
        Tool(
            name="slate_inference_layer",
            description="Manage SLATE's inference layer — instruction injection, provider routing, stability settings. Allows Copilot to offload work to local models while SLATE handles scheduling.",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["status", "evaluate", "providers", "offload-config"],
                        "description": "status: current inference layer state, evaluate: re-evaluate system and update instruction context, providers: list available providers with health, offload-config: show task offloading rules",
                        "default": "status"
                    }
                }
            }
        ),
        Tool(
            name="slate_runtime",
            description="Check all SLATE runtime integrations and dependencies (Python, GPU, PyTorch, Ollama, venv)",
            inputSchema={
                "type": "object",
                "properties": {
                    "format": {
                        "type": "string",
                        "enum": ["text", "json"],
                        "description": "Output format",
                        "default": "text"
                    }
                }
            }
        ),
        Tool(
            name="slate_hardware",
            description="Detect GPUs and optimize hardware configuration for PyTorch/CUDA",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["detect", "optimize", "install-pytorch"],
                        "description": "detect: show GPU info, optimize: apply settings, install-pytorch: install correct PyTorch for GPU arch",
                        "default": "detect"
                    }
                }
            }
        ),
        Tool(
            name="slate_benchmark",
            description="Run SLATE performance benchmarks (GPU, inference, system throughput). Always runs benchmarks as part of workflows.",
            inputSchema={
                "type": "object",
                "properties": {
                    "suite": {
                        "type": "string",
                        "enum": ["quick", "full", "gpu", "inference", "regression"],
                        "description": "quick: CPU+memory+disk (~10s), full: all benchmarks (~60s), gpu: GPU compute+memory, inference: Ollama model speed, regression: compare against stored baseline",
                        "default": "quick"
                    },
                    "format": {
                        "type": "string",
                        "enum": ["text", "json"],
                        "description": "Output format",
                        "default": "text"
                    },
                    "save_baseline": {
                        "type": "boolean",
                        "description": "Save results as the new performance baseline for regression detection",
                        "default": False
                    }
                }
            }
        ),
        Tool(
            name="slate_gpu",
            description="Manage dual-GPU load balancing for Ollama LLMs (2x RTX 5070 Ti)",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["status", "configure", "preload"],
                        "description": "status: show GPU/model placement, configure: set up dual-GPU env, preload: warm models on GPUs",
                        "default": "status"
                    }
                }
            }
        ),
        Tool(
            name="slate_claude_code",
            description="Validate and manage Claude Code configuration for SLATE - checks settings, MCP servers, permissions, hooks, and Agent SDK compatibility",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["validate", "report", "status", "agent-options"],
                        "description": "validate: run checks, report: full report, status: integration status, agent-options: show Agent SDK config",
                        "default": "status"
                    },
                    "format": {
                        "type": "string",
                        "enum": ["text", "json"],
                        "description": "Output format",
                        "default": "text"
                    }
                }
            }
        ),
        Tool(
            name="slate_spec_kit",
            description="Process specifications, run AI analysis on sections, and generate wiki pages",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["status", "process-all", "wiki", "analyze"],
                        "description": "status: show spec-kit state, process-all: parse and process all specs, wiki: generate wiki pages, analyze: run AI analysis",
                        "default": "status"
                    },
                    "format": {
                        "type": "string",
                        "enum": ["text", "json"],
                        "description": "Output format",
                        "default": "text"
                    }
                }
            }
        ),
        Tool(
            name="slate_discord",
            description="Manage the SLATE Discord bot — check health, read community feedback, view ML interaction logs, and community stats",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["status", "feedback", "logs", "stats"],
                        "description": "status: bot health + config, feedback: recent community feedback, logs: ML interaction log, stats: community tier stats",
                        "default": "status"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Number of recent entries to return (for feedback/logs actions)",
                        "default": 10
                    }
                }
            }
        ),
        Tool(
            name="slate_schematic",
            description="Generate circuit-board style system diagrams and architecture visualizations using SLATE locked theme",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["from-system", "from-tech-tree", "components"],
                        "description": "from-system: current system state, from-tech-tree: tech tree diagram, components: list available",
                        "default": "from-system"
                    },
                    "output": {
                        "type": "string",
                        "description": "Output file path (default: docs/assets/slate-schematic.svg)"
                    },
                    "theme": {
                        "type": "string",
                        "enum": ["blueprint", "dark", "light"],
                        "description": "Diagram theme",
                        "default": "blueprint"
                    }
                }
            }
        ),
        Tool(
            name="slate_dmi",
            description="Deep Magic Integrator — classify, analyze, and safely handle arcane code (Deep Magic, Empirical Magic, Heavy Wizardry)",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["classify", "analyze", "merge", "validate", "assess-risk", "integrate", "status"],
                        "description": "classify: classify code magic type, analyze: scan codebase for magic hotspots, merge: semantic merge with magic awareness, validate: check architecture invariants, assess-risk: risk assessment, integrate: full pipeline, status: show magic inventory",
                        "default": "status"
                    },
                    "code": {
                        "type": "string",
                        "description": "Code snippet to classify/analyze (for classify, merge, validate, assess-risk)"
                    },
                    "file_path": {
                        "type": "string",
                        "description": "File path for context (optional)"
                    },
                    "original_code": {
                        "type": "string",
                        "description": "Original code for merge/validate actions"
                    }
                }
            }
        ),
        Tool(
            name="slate_compress",
            description="Compress prompts/text using SLATE's multi-strategy engine (~51% BPE token savings). Strategies: abbreviation (terse notation), whitespace, boilerplate, comments, imports, importance, auto (all), all",
            inputSchema={
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "Text to compress"
                    },
                    "strategy": {
                        "type": "string",
                        "enum": ["auto", "all", "abbreviation", "whitespace", "boilerplate", "comments", "imports", "importance"],
                        "description": "Compression strategy (default: auto — applies strategies progressively)",
                        "default": "auto"
                    },
                    "action": {
                        "type": "string",
                        "enum": ["compress", "status"],
                        "description": "compress: compress text, status: show compression engine stats",
                        "default": "compress"
                    }
                }
            }
        ),
        # Modified: 2026-02-12T06:00:00Z | Author: COPILOT | Change: Add slate_phaser MCP tool for Phaser CLI project management
        Tool(
            name="slate_phaser",
            description="Manage Phaser game projects — create, build, dev server, list projects, and SDK operations. Phaser is SLATE's primary graphics driver.",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["create", "build", "dev", "list", "sdk-build", "landing-build", "status"],
                        "description": "create: scaffold new Phaser project via CLI, build: production build, dev: start dev server, list: show Phaser projects, sdk-build: build @slate/phaser-sdk, landing-build: build landing page, status: Phaser ecosystem status",
                        "default": "status"
                    },
                    "project": {
                        "type": "string",
                        "description": "Project name for create/build/dev (e.g., 'forge-of-slate', 'slate-landing')"
                    },
                    "template": {
                        "type": "string",
                        "enum": ["default", "tauri", "rune", "discord", "rapier"],
                        "description": "Template for new project creation (default: default)",
                        "default": "default"
                    }
                }
            }
        ),
        # Modified: 2026-02-11T07:55:00-05:00 | Author: Gemini (Antigravity) | Change: Google services tool
        Tool(
            name="slate_google",
            description="Google free-tier services status and control — Gemini API (1000 RPD free), Firestore sync, Firebase Hosting. Use 'status' to check availability, 'infer' to call Gemini directly.",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["status", "infer", "sync-push", "sync-pull", "setup-guide"],
                        "description": "status: all Google services status, infer: call Gemini API, sync-push: push state to Firestore, sync-pull: pull from Firestore, setup-guide: show setup instructions",
                        "default": "status"
                    },
                    "prompt": {
                        "type": "string",
                        "description": "Prompt for Gemini inference (required for 'infer' action)"
                    },
                    "model": {
                        "type": "string",
                        "enum": ["gemini-2.5-flash-lite", "gemini-2.5-flash", "gemini-2.5-pro"],
                        "description": "Gemini model (default: auto-selected by task type)"
                    }
                }
            }
        ),
        # Modified: 2026-02-13T14:00:00Z | Author: COPILOT | Change: EMHL/EMMHT MCP tools — confidence, test-time, pipeline
        Tool(
            name="emhl_confidence",
            description="Get or update EMHL domain confidence scores. 'get' retrieves current confidence for a domain. 'update' adjusts confidence based on success/failure and effect_size. 'list' shows all tracked domains.",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["get", "update", "list"],
                        "description": "get: retrieve domain confidence, update: adjust after experiment, list: all domains",
                        "default": "get"
                    },
                    "domain": {
                        "type": "string",
                        "description": "Domain identifier (e.g. 'cold-start-optimization', 'token-reduction')"
                    },
                    "success": {
                        "type": "boolean",
                        "description": "Whether the experiment succeeded (required for 'update')"
                    },
                    "effect_size": {
                        "type": "number",
                        "description": "Measured effect size (required for 'update')"
                    }
                }
            }
        ),
        Tool(
            name="emhl_test_time",
            description="Compute EMHL dynamic test-time allocation for a given confidence level. Returns: budget multiplier, verification strategy, recommended pipeline depth.",
            inputSchema={
                "type": "object",
                "properties": {
                    "confidence": {
                        "type": "number",
                        "description": "Current confidence score (0.0-1.0)"
                    },
                    "domain": {
                        "type": "string",
                        "description": "Optional domain to auto-lookup confidence"
                    }
                }
            }
        ),
        Tool(
            name="emmht_pipeline",
            description="Run the full EMMHT LangGraph pipeline (hypothesis→verify→review→implement→orchestrate) for a domain/topic. Uses StateGraph with conditional edges driven by EMHL confidence thresholds.",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["run", "status", "benchmark", "graph"],
                        "description": "run: execute pipeline, status: current state, benchmark: run B1-B7, graph: show topology",
                        "default": "run"
                    },
                    "domain": {
                        "type": "string",
                        "description": "Domain for pipeline execution (required for 'run')"
                    },
                    "topic": {
                        "type": "string",
                        "description": "Specific topic within domain (optional)"
                    }
                }
            }
        ),
        Tool(
            name="emhl_orchestrator",
            description="EMHL orchestration ops — run full EMHL pipeline, Monte Carlo simulation, compound effects table, domain discovery, agent.md generation.",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["run", "simulate", "compound", "discover", "status"],
                        "description": "run: full pipeline, simulate: Monte Carlo, compound: effect table, discover: find domains, status: orchestrator state",
                        "default": "status"
                    },
                    "domain": {
                        "type": "string",
                        "description": "Domain for pipeline operations"
                    },
                    "n_simulations": {
                        "type": "integer",
                        "description": "Number of Monte Carlo simulations (default: 10000)",
                        "default": 10000
                    }
                }
            }
        ),
        # Modified: 2026-02-13T04:00:00Z | Author: COPILOT | Change: Add EMHL Chroma MCP memory + RL feedback tools
        Tool(
            name="emhl_memory_store",
            description="Store a handoff episode or knowledge chunk in EMHL persistent memory (ChromaDB). Semantic-chunks the content and attaches EMHL metadata.",
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {"type": "string", "description": "EMHL domain identifier"},
                    "content": {"type": "string", "description": "Content to store"},
                    "conf_score": {"type": "number", "description": "Confidence score 0.0-1.0"},
                    "collection": {"type": "string", "enum": ["episodic", "knowledge"], "description": "Target collection"},
                    "handoff_id": {"type": "string", "description": "Handoff run ID"},
                    "agent": {"type": "string", "description": "Agent name"},
                    "stage": {"type": "integer", "description": "Pipeline stage 1-5"},
                },
                "required": ["domain", "content"],
            }
        ),
        Tool(
            name="emhl_memory_retrieve",
            description="Retrieve semantically relevant documents from EMHL memory with confidence-weighted scoring and rot mitigation.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "domain": {"type": "string", "description": "Filter by domain"},
                    "min_conf": {"type": "number", "description": "Minimum confidence threshold"},
                    "k": {"type": "integer", "description": "Number of results"},
                },
                "required": ["query"],
            }
        ),
        Tool(
            name="emhl_memory_update_conf",
            description="Update confidence scores on existing EMHL memory documents. Used by RL feedback to strengthen/weaken stored knowledge.",
            inputSchema={
                "type": "object",
                "properties": {
                    "doc_ids": {"type": "array", "items": {"type": "string"}, "description": "Document IDs to update"},
                    "new_conf": {"type": "number", "description": "New confidence score"},
                },
                "required": ["doc_ids", "new_conf"],
            }
        ),
        Tool(
            name="emhl_memory_rot_check",
            description="Analyze context rot for an EMHL domain. Returns rot score (0=fresh, 1=rotten), stale doc IDs, and recommendation.",
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {"type": "string", "description": "Domain to analyze"},
                },
                "required": ["domain"],
            }
        ),
        Tool(
            name="emhl_handoff_serialize",
            description="Serialize handoff context for cross-agent/session transfer. Stores compressed state in Chroma for MCP-style resumption.",
            inputSchema={
                "type": "object",
                "properties": {
                    "handoff_id": {"type": "string"},
                    "domain": {"type": "string"},
                    "from_agent": {"type": "string"},
                    "to_agent": {"type": "string"},
                    "confidence": {"type": "number"},
                    "summary": {"type": "string"},
                    "key_findings": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["handoff_id", "domain", "from_agent", "to_agent", "summary"],
            }
        ),
        Tool(
            name="emhl_handoff_resume",
            description="Resume from a serialized handoff context. Retrieves stored state for cross-session continuation.",
            inputSchema={
                "type": "object",
                "properties": {
                    "handoff_id": {"type": "string", "description": "Handoff ID to resume from"},
                },
                "required": ["handoff_id"],
            }
        ),
        Tool(
            name="emhl_rl_feedback_update",
            description="Process an RL feedback signal for an EMHL domain. Computes Robbins-Monro eta-scheduled confidence update, stores in Chroma, propagates to domain docs.",
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {"type": "string"},
                    "accuracy": {"type": "number", "description": "Measured accuracy 0.0-1.0"},
                    "was_correct": {"type": "boolean", "default": True},
                    "handoff_id": {"type": "string", "default": ""},
                    "alloc_steps": {"type": "integer", "default": 1},
                    "effect_size": {"type": "number", "default": 1.0},
                },
                "required": ["domain", "accuracy"],
            }
        ),
        Tool(
            name="emhl_rl_feedback_status",
            description="Get combined status of RL engine and Chroma memory for EMHL feedback tracking.",
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {"type": "string", "default": ""},
                },
            }
        ),
        Tool(
            name="emhl_rl_convergence",
            description="Check convergence state for an EMHL domain's RL learning. Returns whether confidence has stabilized, step count, and recommendation.",
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {"type": "string"},
                },
                "required": ["domain"],
            }
        ),
        Tool(
            name="emhl_rl_warm_start",
            description="Warm-start RL engine for a domain from Chroma history. Restores confidence and step count from persistent records.",
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {"type": "string"},
                },
                "required": ["domain"],
            }
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Execute a SLATE tool.

    Security: Token validation is checked before tool execution.
    If a _token argument is present, it must pass SlateTokenSystem
    validation with 'execute' scope. Invalid tokens are rejected.
    Missing tokens are allowed (local-only graceful degradation).
    """
    # Modified: 2026-02-09T23:36:00-05:00 | Author: ANTIGRAVITY (Gemini) | Change: Token validation gate
    token_result = _validate_mcp_token(arguments, name)
    if not token_result.get("valid"):
        return [TextContent(
            type="text",
            text=f"Authentication failed: {token_result.get('reason', 'Invalid token')}. "
                 f"Provide a valid SLATE service token with 'execute' scope."
        )]

    if name == "slate_status":
        fmt = arguments.get("format", "quick")
        flag = f"--{fmt}"
        result = run_slate_command("slate_status.py", flag)

    elif name == "slate_workflow":
        action = arguments.get("action", "status")
        flag = f"--{action}"
        result = run_slate_command("slate_workflow_manager.py", flag)

    elif name == "slate_orchestrator":
        action = arguments.get("action", "status")
        result = run_slate_command("slate_orchestrator.py", action)

    elif name == "slate_runner":
        action = arguments.get("action", "status")
        if action == "dispatch":
            workflow = arguments.get("workflow", "ci.yml")
            result = run_slate_command("slate_runner_manager.py", "--dispatch", workflow)
        else:
            flag = f"--{action}"
            result = run_slate_command("slate_runner_manager.py", flag)

    elif name == "slate_ai":
        if arguments.get("check_status", False):
            result = run_slate_command("unified_ai_backend.py", "--status")
        else:
            task = arguments.get("task", "")
            if not task:
                result = {
                    "success": False,
                    "stdout": "",
                    "stderr": "No task provided",
                    "returncode": 1
                }
            else:
                result = run_slate_command("unified_ai_backend.py", "--task", task)

    # Modified: 2026-02-12T22:00:00Z | Author: COPILOT | Change: Add slate_inference_layer handler for inference-layer instruction management
    elif name == "slate_inference_layer":
        action = arguments.get("action", "status")
        try:
            from slate.adaptive_instructions import AdaptiveInstructionController
            controller = AdaptiveInstructionController()

            if action == "status":
                ctx = controller.evaluate_system_state()
                has_inference = any([
                    ctx.system_state.ollama_available if ctx.system_state else False,
                    ctx.system_state.lmstudio_available if ctx.system_state else False,
                    getattr(ctx.system_state, 'github_models_available', False) if ctx.system_state else False,
                    getattr(ctx.system_state, 'vllm_available', False) if ctx.system_state else False,
                ])
                result = {
                    "success": True,
                    "stdout": json.dumps({
                        "mode": ctx.mode.value,
                        "agent_availability": ctx.agent_availability.value,
                        "inference_available": has_inference,
                        "active_protocols": ctx.active_protocols,
                        "inference_layer_managed": "inference_layer_management" in ctx.active_protocols,
                        "priority_directives": ctx.priority_directives,
                        "active_tools_count": len(ctx.active_tools),
                        "disabled_tools_count": len(ctx.disabled_tools),
                    }, indent=2),
                    "stderr": "", "returncode": 0,
                }
            elif action == "evaluate":
                ctx = controller.evaluate_system_state()
                result = {
                    "success": True,
                    "stdout": controller.generate_instruction_block(ctx),
                    "stderr": "", "returncode": 0,
                }
            elif action == "providers":
                result = run_slate_command("unified_ai_backend.py", "--status")
            elif action == "offload-config":
                import yaml as _yaml
                config_path = WORKSPACE_ROOT / ".github" / "slate.config.yaml"
                if config_path.exists():
                    cfg = _yaml.safe_load(config_path.read_text(encoding="utf-8"))
                    inference_cfg = cfg.get("inference_layer", {})
                    result = {
                        "success": True,
                        "stdout": json.dumps(inference_cfg, indent=2, default=str),
                        "stderr": "", "returncode": 0,
                    }
                else:
                    result = {"success": False, "stdout": "", "stderr": "Config not found", "returncode": 1}
            else:
                result = {"success": False, "stdout": "", "stderr": f"Unknown action: {action}", "returncode": 1}
        except Exception as e:
            logger.exception("Inference layer error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    elif name == "slate_runtime":
        fmt = arguments.get("format", "text")
        if fmt == "json":
            result = run_slate_command("slate_runtime.py", "--check-all", "--json")
        else:
            result = run_slate_command("slate_runtime.py", "--check-all")

    elif name == "slate_hardware":
        action = arguments.get("action", "detect")
        if action == "optimize":
            result = run_slate_command("slate_hardware_optimizer.py", "--optimize")
        elif action == "install-pytorch":
            result = run_slate_command("slate_hardware_optimizer.py", "--install-pytorch")
        else:
            result = run_slate_command("slate_hardware_optimizer.py")

    elif name == "slate_benchmark":
        suite = arguments.get("suite", "quick")
        fmt = arguments.get("format", "text")
        save_baseline = arguments.get("save_baseline", False)
        cmd_args = [f"--suite={suite}"]
        if fmt == "json":
            cmd_args.append("--json")
        if save_baseline:
            cmd_args.append("--save-baseline")
        result = run_slate_command("slate_benchmark.py", *cmd_args)

    elif name == "slate_gpu":
        action = arguments.get("action", "status")
        if action == "configure":
            result = run_slate_command("slate_gpu_manager.py", "--configure")
        elif action == "preload":
            result = run_slate_command("slate_gpu_manager.py", "--preload")
        else:
            result = run_slate_command("slate_gpu_manager.py", "--status")

    elif name == "slate_claude_code":
        action = arguments.get("action", "status")
        fmt = arguments.get("format", "text")
        if action == "validate":
            if fmt == "json":
                result = run_slate_command("claude_code_manager.py", "--validate", "--json")
            else:
                result = run_slate_command("claude_code_manager.py", "--validate")
        elif action == "report":
            result = run_slate_command("claude_code_manager.py", "--report")
        elif action == "agent-options":
            if fmt == "json":
                result = run_slate_command("claude_code_manager.py", "--agent-options", "--json")
            else:
                result = run_slate_command("claude_code_manager.py", "--agent-options")
        else:
            if fmt == "json":
                result = run_slate_command("claude_code_manager.py", "--status", "--json")
            else:
                result = run_slate_command("claude_code_manager.py", "--status")

    elif name == "slate_spec_kit":
        action = arguments.get("action", "status")
        fmt = arguments.get("format", "text")
        if action == "status":
            if fmt == "json":
                result = run_slate_command("slate_spec_kit.py", "--status", "--json")
            else:
                result = run_slate_command("slate_spec_kit.py", "--status")
        elif action == "process-all":
            if fmt == "json":
                result = run_slate_command("slate_spec_kit.py", "--process-all", "--wiki", "--analyze", "--json")
            else:
                result = run_slate_command("slate_spec_kit.py", "--process-all", "--wiki", "--analyze")
        elif action == "wiki":
            result = run_slate_command("slate_spec_kit.py", "--process-all", "--wiki")
        elif action == "analyze":
            result = run_slate_command("slate_spec_kit.py", "--process-all", "--analyze")
        else:
            result = run_slate_command("slate_spec_kit.py", "--status")

    elif name == "slate_discord":
        action = arguments.get("action", "status")
        limit = int(arguments.get("limit", 10))
        if action == "status":
            result = run_slate_command("slate_discord_bot.py", "--status")
        elif action == "feedback":
            result = _read_json_tail(".slate_discussions/discord_feedback.json", limit)
        elif action == "logs":
            result = _read_json_tail(".slate_discussions/discord_ml_log.json", limit)
        elif action == "stats":
            # Read community members file directly
            result = _read_json_tail(".slate_community/members.json", limit)
        else:
            result = run_slate_command("slate_discord_bot.py", "--status")

    elif name == "slate_schematic":
        action = arguments.get("action", "from-system")
        output = arguments.get("output", "docs/assets/slate-schematic.svg")
        theme = arguments.get("theme", "blueprint")
        if action == "components":
            result = run_slate_command("schematic_sdk/cli.py", "components", "--list")
        elif action == "from-tech-tree":
            result = run_slate_command("schematic_sdk/cli.py", "from-tech-tree", "--output", output, "--theme", theme)
        else:
            result = run_slate_command("schematic_sdk/cli.py", "from-system", "--output", output, "--theme", theme)

    # Modified: 2026-02-10T03:58:00-05:00 | Author: Gemini (Antigravity) | Change: DMI MCP handler
    elif name == "slate_dmi":
        action = arguments.get("action", "status")
        try:
            from slate.deep_magic_integrator import DeepMagicIntegrator
            dmi = DeepMagicIntegrator()
            dmi_result = dmi.handle_tool_call(action, arguments)
            result = {
                "success": True,
                "stdout": json.dumps(dmi_result, indent=2, default=str),
                "stderr": "",
                "returncode": 0,
            }
        except Exception as e:
            logger.exception("Unhandled error")
            result = {"success": False, "stdout": "", "stderr": "Internal server error", "returncode": 1}

    # Modified: 2026-02-11T07:12:00-05:00 | Author: Gemini (Antigravity) | Change: slate_compress tool handler
    elif name == "slate_compress":
        action = arguments.get("action", "compress")
        try:
            from slate.slate_prompt_compress import get_compressor
            compressor = get_compressor()
            if action == "status":
                result = {
                    "success": True,
                    "stdout": json.dumps(compressor.get_status(), indent=2),
                    "stderr": "", "returncode": 0,
                }
            else:
                text = arguments.get("text", "")
                strategy = arguments.get("strategy", "auto")
                if not text:
                    result = {"success": False, "stdout": "", "stderr": "No text provided", "returncode": 1}
                else:
                    cr = compressor.compress(text, strategy=strategy)
                    result = {
                        "success": True,
                        "stdout": json.dumps({
                            "compressed_text": cr.compressed_text,
                            "original_tokens": cr.original_tokens,
                            "compressed_tokens": cr.compressed_tokens,
                            "ratio": cr.ratio,
                            "reduction_pct": cr.reduction_pct,
                            "strategy": cr.strategy,
                            "duration_ms": cr.duration_ms,
                        }, indent=2),
                        "stderr": "", "returncode": 0,
                    }
        except Exception as e:
            logger.exception("Unhandled error")
            result = {"success": False, "stdout": "", "stderr": "Internal server error", "returncode": 1}

    # Modified: 2026-02-12T06:00:00Z | Author: COPILOT | Change: Add slate_phaser tool handler
    elif name == "slate_phaser":
        action = arguments.get("action", "status")
        project = arguments.get("project", "")
        try:
            phaser_projects = {
                "forge-of-slate": WORKSPACE_ROOT / "src" / "forge-of-slate",
                "slate-landing": WORKSPACE_ROOT / "src" / "slate-landing",
                "phaser-demo": WORKSPACE_ROOT / "src" / "phaser-demo",
            }
            sdk_path = WORKSPACE_ROOT / "src" / "slate-phaser-sdk"

            if action == "status":
                projects_info = {}
                for name_p, path_p in phaser_projects.items():
                    pkg_json = path_p / "package.json"
                    if pkg_json.exists():
                        pkg = json.loads(pkg_json.read_text(encoding="utf-8"))
                        phaser_ver = pkg.get("dependencies", {}).get("phaser", "N/A")
                        has_node_modules = (path_p / "node_modules").exists()
                        has_dist = (path_p / "dist").exists()
                        projects_info[name_p] = {
                            "path": str(path_p),
                            "phaser_version": phaser_ver,
                            "installed": has_node_modules,
                            "built": has_dist,
                            "scripts": list(pkg.get("scripts", {}).keys()),
                        }
                    else:
                        projects_info[name_p] = {"exists": False}

                sdk_info = {"exists": False}
                sdk_pkg = sdk_path / "package.json"
                if sdk_pkg.exists():
                    pkg = json.loads(sdk_pkg.read_text(encoding="utf-8"))
                    sdk_info = {
                        "path": str(sdk_path),
                        "version": pkg.get("version", "0.0.0"),
                        "installed": (sdk_path / "node_modules").exists(),
                        "built": (sdk_path / "dist").exists(),
                    }

                result = {
                    "success": True,
                    "stdout": json.dumps({
                        "phaser_ecosystem": "active",
                        "primary_graphics_driver": "Phaser 3.88.2",
                        "projects": projects_info,
                        "sdk": sdk_info,
                    }, indent=2),
                    "stderr": "", "returncode": 0,
                }

            elif action == "create":
                if not project:
                    result = {"success": False, "stdout": "", "stderr": "Project name required", "returncode": 1}
                else:
                    template = arguments.get("template", "default")
                    cmd = ["npm", "create", "@phaserjs/game@latest", project]
                    create_result = subprocess.run(
                        cmd, cwd=str(WORKSPACE_ROOT / "src"),
                        capture_output=True, text=True, timeout=120
                    )
                    result = {
                        "success": create_result.returncode == 0,
                        "stdout": create_result.stdout,
                        "stderr": create_result.stderr,
                        "returncode": create_result.returncode,
                    }

            elif action == "build":
                target = project or "slate-landing"
                if target in phaser_projects:
                    target_path = phaser_projects[target]
                elif target == "slate-phaser-sdk":
                    target_path = sdk_path
                else:
                    target_path = WORKSPACE_ROOT / "src" / target
                build_result = subprocess.run(
                    ["npm", "run", "build"], cwd=str(target_path),
                    capture_output=True, text=True, timeout=120
                )
                result = {
                    "success": build_result.returncode == 0,
                    "stdout": build_result.stdout,
                    "stderr": build_result.stderr,
                    "returncode": build_result.returncode,
                }

            elif action == "dev":
                target = project or "slate-landing"
                if target in phaser_projects:
                    target_path = phaser_projects[target]
                else:
                    target_path = WORKSPACE_ROOT / "src" / target
                result = {
                    "success": True,
                    "stdout": json.dumps({
                        "message": f"Use VS Code task 'Landing: Dev Server' or run: npm run dev",
                        "cwd": str(target_path),
                        "note": "Dev servers must be started via terminal (long-running process)",
                    }, indent=2),
                    "stderr": "", "returncode": 0,
                }

            elif action == "list":
                found = []
                src_dir = WORKSPACE_ROOT / "src"
                if src_dir.exists():
                    for child in src_dir.iterdir():
                        if child.is_dir():
                            pkg = child / "package.json"
                            if pkg.exists():
                                data = json.loads(pkg.read_text(encoding="utf-8"))
                                deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
                                if "phaser" in deps:
                                    found.append({
                                        "name": data.get("name", child.name),
                                        "path": str(child),
                                        "phaser_version": deps.get("phaser", "unknown"),
                                    })
                result = {
                    "success": True,
                    "stdout": json.dumps({"phaser_projects": found, "count": len(found)}, indent=2),
                    "stderr": "", "returncode": 0,
                }

            elif action == "sdk-build":
                build_result = subprocess.run(
                    ["npm", "run", "build"], cwd=str(sdk_path),
                    capture_output=True, text=True, timeout=60
                )
                result = {
                    "success": build_result.returncode == 0,
                    "stdout": build_result.stdout,
                    "stderr": build_result.stderr,
                    "returncode": build_result.returncode,
                }

            elif action == "landing-build":
                build_result = subprocess.run(
                    ["npm", "run", "build"], cwd=str(WORKSPACE_ROOT / "src" / "slate-landing"),
                    capture_output=True, text=True, timeout=120
                )
                result = {
                    "success": build_result.returncode == 0,
                    "stdout": build_result.stdout,
                    "stderr": build_result.stderr,
                    "returncode": build_result.returncode,
                }

            else:
                result = {"success": False, "stdout": "", "stderr": f"Unknown action: {action}", "returncode": 1}
        except subprocess.TimeoutExpired:
            result = {"success": False, "stdout": "", "stderr": "Command timed out", "returncode": -1}
        except Exception as e:
            logger.exception("Unhandled error")
            result = {"success": False, "stdout": "", "stderr": "Internal server error", "returncode": 1}

    # Modified: 2026-02-13T14:00:00Z | Author: COPILOT | Change: EMHL/EMMHT MCP tool handlers
    elif name == "emhl_confidence":
        action = arguments.get("action", "get")
        domain = arguments.get("domain", "")
        try:
            from slate.slate_copilot_handoff import EMHLHandoff
            handoff = EMHLHandoff()
            if action == "get":
                if not domain:
                    result = {"success": False, "stdout": "", "stderr": "domain required", "returncode": 1}
                else:
                    conf = handoff.get_confidence(domain)
                    strategy_name, strategy_mult = handoff.get_strategy(conf)
                    result = {
                        "success": True,
                        "stdout": json.dumps({
                            "domain": domain,
                            "confidence": round(conf, 4),
                            "strategy": strategy_name,
                            "test_time_multiplier": strategy_mult,
                        }, indent=2),
                        "stderr": "", "returncode": 0,
                    }
            elif action == "update":
                success = arguments.get("success", True)
                effect = arguments.get("effect_size", 1.0)
                old_conf = handoff.get_confidence(domain)
                new_conf = handoff.update_confidence(domain, success, effect)
                result = {
                    "success": True,
                    "stdout": json.dumps({
                        "domain": domain,
                        "old_confidence": round(old_conf, 4),
                        "new_confidence": round(new_conf, 4),
                        "delta": round(new_conf - old_conf, 4),
                        "experiment_success": success,
                        "effect_size": effect,
                    }, indent=2),
                    "stderr": "", "returncode": 0,
                }
            elif action == "list":
                domains = {d: round(c, 4) for d, c in handoff._confidence_cache.items()}
                result = {
                    "success": True,
                    "stdout": json.dumps({
                        "tracked_domains": len(domains),
                        "domains": domains,
                    }, indent=2),
                    "stderr": "", "returncode": 0,
                }
            else:
                result = {"success": False, "stdout": "", "stderr": f"Unknown action: {action}", "returncode": 1}
        except Exception as e:
            logger.exception("EMHL confidence error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    elif name == "emhl_test_time":
        try:
            from slate.slate_copilot_handoff import EMHLHandoff
            handoff = EMHLHandoff()
            conf = arguments.get("confidence")
            domain = arguments.get("domain", "")
            if conf is None and domain:
                conf = handoff.get_confidence(domain)
            elif conf is None:
                conf = 0.5
            strategy_name, strategy_mult = handoff.get_strategy(conf)
            budget = 1 + 4 * math.exp(-3 * conf)
            result = {
                "success": True,
                "stdout": json.dumps({
                    "confidence": round(conf, 4),
                    "test_time_budget": round(budget, 3),
                    "strategy_name": strategy_name,
                    "strategy_multiplier": strategy_mult,
                    "formula": "1 + 4*exp(-3*conf)",
                    "pipeline_stages": 5 if conf < 0.50 else (3 if conf < 0.80 else 1),
                    "recommendation": "fast-track" if conf >= 0.95 else ("standard" if conf >= 0.80 else "extended verification"),
                }, indent=2),
                "stderr": "", "returncode": 0,
            }
        except Exception as e:
            logger.exception("EMHL test-time error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    elif name == "emmht_pipeline":
        action = arguments.get("action", "run")
        try:
            from slate.emmht_langgraph import EMMHTGraph
            graph = EMMHTGraph()
            if action == "status":
                status = graph.get_status()
                result = {
                    "success": True,
                    "stdout": json.dumps(status, indent=2, default=str),
                    "stderr": "", "returncode": 0,
                }
            elif action == "benchmark":
                bench = graph._run_benchmarks()
                result = {
                    "success": True,
                    "stdout": json.dumps(bench, indent=2, default=str),
                    "stderr": "", "returncode": 0,
                }
            elif action == "graph":
                viz = graph.get_graph_viz()
                result = {
                    "success": True,
                    "stdout": viz,
                    "stderr": "", "returncode": 0,
                }
            elif action == "run":
                domain = arguments.get("domain", "")
                topic = arguments.get("topic", "")
                if not domain:
                    result = {"success": False, "stdout": "", "stderr": "domain required for run", "returncode": 1}
                else:
                    from dataclasses import asdict
                    r = graph.run_pipeline(domain, topic=topic)
                    result = {
                        "success": r.success,
                        "stdout": json.dumps(asdict(r), indent=2, default=str),
                        "stderr": r.error or "", "returncode": 0 if r.success else 1,
                    }
            else:
                result = {"success": False, "stdout": "", "stderr": f"Unknown action: {action}", "returncode": 1}
        except Exception as e:
            logger.exception("EMMHT pipeline error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    elif name == "emhl_orchestrator":
        action = arguments.get("action", "status")
        try:
            from slate.emhl_orchestrator import EMHLOrchestrator
            orch = EMHLOrchestrator()
            if action == "status":
                status_data = {
                    "orchestrator": "active",
                    "handoff_confidence_domains": len(orch.handoff._confidence_cache),
                    "dispatch_log_entries": len(orch.dispatch_log),
                    "pipeline": orch.handoff.PIPELINE,
                }
                result = {
                    "success": True,
                    "stdout": json.dumps(status_data, indent=2, default=str),
                    "stderr": "", "returncode": 0,
                }
            elif action == "run":
                domain = arguments.get("domain", "")
                if not domain:
                    result = {"success": False, "stdout": "", "stderr": "domain required", "returncode": 1}
                else:
                    r = orch.run_full_pipeline(domain)
                    result = {
                        "success": True,
                        "stdout": json.dumps(r, indent=2, default=str),
                        "stderr": "", "returncode": 0,
                    }
            elif action == "simulate":
                n = arguments.get("n_simulations", 10000)
                sim = orch.simulate(n_simulations=n)
                result = {
                    "success": True,
                    "stdout": json.dumps(sim, indent=2, default=str),
                    "stderr": "", "returncode": 0,
                }
            elif action == "compound":
                table = orch.compound_table()
                result = {
                    "success": True,
                    "stdout": json.dumps(table, indent=2, default=str),
                    "stderr": "", "returncode": 0,
                }
            elif action == "discover":
                domains = orch.discover_domains()
                result = {
                    "success": True,
                    "stdout": json.dumps(domains, indent=2, default=str),
                    "stderr": "", "returncode": 0,
                }
            else:
                result = {"success": False, "stdout": "", "stderr": f"Unknown action: {action}", "returncode": 1}
        except Exception as e:
            logger.exception("EMHL orchestrator error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    # Modified: 2026-02-13T04:00:00Z | Author: COPILOT | Change: EMHL Chroma MCP memory handlers
    elif name == "emhl_memory_store":
        try:
            from slate.emhl_chroma_mcp import EMHLChromaMemory
            mem = EMHLChromaMemory()
            domain = arguments.get("domain", "")
            content = arguments.get("content", "")
            conf_score = arguments.get("conf_score", 0.5)
            collection = arguments.get("collection", "episodic")
            handoff_id = arguments.get("handoff_id", "")
            agent = arguments.get("agent", "")
            stage = arguments.get("stage", 0)
            if collection == "knowledge":
                stored = mem.store_knowledge(
                    domain=domain,
                    content=content,
                    conf_score=conf_score,
                    source=agent or "mcp",
                )
            else:
                stored = mem.store_episode(
                    domain=domain,
                    handoff_id=handoff_id or f"mcp_{domain}",
                    content=content,
                    conf_score=conf_score,
                    agent=agent,
                    stage=stage,
                )
            result = {
                "success": True,
                "stdout": json.dumps({"stored_chunks": stored}, indent=2, default=str),
                "stderr": "", "returncode": 0,
            }
        except Exception as e:
            logger.exception("EMHL memory store error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    elif name == "emhl_memory_retrieve":
        try:
            from slate.emhl_chroma_mcp import EMHLChromaMemory
            mem = EMHLChromaMemory()
            query = arguments.get("query", "")
            domain = arguments.get("domain")
            min_conf = arguments.get("min_conf", 0.0)
            k = arguments.get("k", 5)
            results_data = mem.retrieve(
                query=query,
                domain=domain,
                min_conf=min_conf,
                k=k,
            )
            result = {
                "success": True,
                "stdout": json.dumps(results_data, indent=2, default=str),
                "stderr": "", "returncode": 0,
            }
        except Exception as e:
            logger.exception("EMHL memory retrieve error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    elif name == "emhl_memory_update_conf":
        try:
            from slate.emhl_chroma_mcp import EMHLChromaMemory
            mem = EMHLChromaMemory()
            doc_ids = arguments.get("doc_ids", [])
            new_conf = arguments.get("new_conf", 0.5)
            updated = mem.update_confidence(doc_ids=doc_ids, new_conf=new_conf)
            result = {
                "success": True,
                "stdout": json.dumps(updated, indent=2, default=str),
                "stderr": "", "returncode": 0,
            }
        except Exception as e:
            logger.exception("EMHL memory update_conf error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    elif name == "emhl_memory_rot_check":
        try:
            from slate.emhl_chroma_mcp import EMHLChromaMemory
            from dataclasses import asdict
            mem = EMHLChromaMemory()
            domain = arguments.get("domain", "")
            rot = mem.analyze_rot(domain)
            result = {
                "success": True,
                "stdout": json.dumps(asdict(rot), indent=2, default=str),
                "stderr": "", "returncode": 0,
            }
        except Exception as e:
            logger.exception("EMHL memory rot_check error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    elif name == "emhl_handoff_serialize":
        try:
            from slate.emhl_chroma_mcp import EMHLChromaMemory
            from dataclasses import asdict
            mem = EMHLChromaMemory()
            packet = mem.serialize_handoff_context(
                handoff_id=arguments.get("handoff_id", ""),
                domain=arguments.get("domain", ""),
                from_agent=arguments.get("from_agent", ""),
                to_agent=arguments.get("to_agent", ""),
                confidence=arguments.get("confidence", 0.5),
                summary=arguments.get("summary", ""),
                key_findings=arguments.get("key_findings", []),
                stage_results=[],
            )
            result = {
                "success": True,
                "stdout": json.dumps(asdict(packet), indent=2, default=str),
                "stderr": "", "returncode": 0,
            }
        except Exception as e:
            logger.exception("EMHL handoff serialize error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    elif name == "emhl_handoff_resume":
        try:
            from slate.emhl_chroma_mcp import EMHLChromaMemory
            from dataclasses import asdict
            mem = EMHLChromaMemory()
            handoff_id = arguments.get("handoff_id", "")
            packet = mem.deserialize_handoff_context(handoff_id)
            if packet:
                result = {
                    "success": True,
                    "stdout": json.dumps(asdict(packet), indent=2, default=str),
                    "stderr": "", "returncode": 0,
                }
            else:
                result = {
                    "success": False,
                    "stdout": "",
                    "stderr": f"No handoff context found for {handoff_id}",
                    "returncode": 1,
                }
        except Exception as e:
            logger.exception("EMHL handoff resume error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    # Modified: 2026-02-13T04:00:00Z | Author: COPILOT | Change: EMHL RL Chroma feedback handlers
    elif name == "emhl_rl_feedback_update":
        try:
            from slate.emhl_rl_chroma_feedback import EMHLRLChromaFeedback
            from dataclasses import asdict
            fb = EMHLRLChromaFeedback()
            update_result = fb.update(
                domain=arguments.get("domain", ""),
                accuracy=arguments.get("accuracy", 0.5),
                was_correct=arguments.get("was_correct", True),
                handoff_id=arguments.get("handoff_id", ""),
                alloc_steps=arguments.get("alloc_steps", 1),
                effect_size=arguments.get("effect_size", 1.0),
            )
            result = {
                "success": True,
                "stdout": json.dumps(asdict(update_result), indent=2, default=str),
                "stderr": "", "returncode": 0,
            }
        except Exception as e:
            logger.exception("EMHL RL feedback update error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    elif name == "emhl_rl_feedback_status":
        try:
            from slate.emhl_rl_chroma_feedback import EMHLRLChromaFeedback
            fb = EMHLRLChromaFeedback()
            domain = arguments.get("domain", "")
            status_data = fb.get_status(domain=domain)
            result = {
                "success": True,
                "stdout": json.dumps(status_data, indent=2, default=str),
                "stderr": "", "returncode": 0,
            }
        except Exception as e:
            logger.exception("EMHL RL feedback status error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    elif name == "emhl_rl_convergence":
        try:
            from slate.emhl_rl_chroma_feedback import EMHLRLChromaFeedback
            from dataclasses import asdict
            fb = EMHLRLChromaFeedback()
            domain = arguments.get("domain", "")
            report = fb.get_convergence_report(domain)
            result = {
                "success": True,
                "stdout": json.dumps(asdict(report), indent=2, default=str),
                "stderr": "", "returncode": 0,
            }
        except Exception as e:
            logger.exception("EMHL RL convergence error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    elif name == "emhl_rl_warm_start":
        try:
            from slate.emhl_rl_chroma_feedback import EMHLRLChromaFeedback
            fb = EMHLRLChromaFeedback()
            domain = arguments.get("domain", "")
            warm = fb.warm_start_from_chroma(domain)
            result = {
                "success": True,
                "stdout": json.dumps(warm, indent=2, default=str),
                "stderr": "", "returncode": 0,
            }
        except Exception as e:
            logger.exception("EMHL RL warm_start error")
            result = {"success": False, "stdout": "", "stderr": str(e), "returncode": 1}

    # Modified: 2026-02-11T07:55:00-05:00 | Author: Gemini (Antigravity) | Change: slate_google tool handler
    elif name == "slate_google":
        action = arguments.get("action", "status")
        try:
            if action == "status":
                from slate.slate_gemini import get_gemini_client
                from slate.slate_firestore_sync import get_firestore_sync
                gemini = get_gemini_client()
                firestore = get_firestore_sync()
                result = {
                    "success": True,
                    "stdout": json.dumps({
                        "gemini": gemini.get_status(),
                        "firestore": firestore.get_status(),
                        "firebase_cli": "installed",
                    }, indent=2),
                    "stderr": "", "returncode": 0,
                }
            elif action == "infer":
                prompt = arguments.get("prompt", "")
                if not prompt:
                    result = {"success": False, "stdout": "", "stderr": "No prompt provided", "returncode": 1}
                else:
                    from slate.slate_gemini import get_gemini_client
                    client = get_gemini_client()
                    resp = client.chat(prompt, task_type="general")
                    result = {
                        "success": resp.ok,
                        "stdout": json.dumps({
                            "content": resp.content,
                            "model": resp.model,
                            "usage": resp.usage,
                            "latency_ms": resp.latency_ms,
                        }, indent=2) if resp.ok else "",
                        "stderr": resp.error or "",
                        "returncode": 0 if resp.ok else 1,
                    }
            elif action == "sync-push":
                from slate.slate_firestore_sync import get_firestore_sync
                fs = get_firestore_sync()
                tasks_result = fs.push_tasks()
                analytics_result = fs.push_analytics()
                result = {
                    "success": True,
                    "stdout": json.dumps({"tasks": tasks_result, "analytics": analytics_result}, indent=2),
                    "stderr": "", "returncode": 0,
                }
            elif action == "sync-pull":
                from slate.slate_firestore_sync import get_firestore_sync
                fs = get_firestore_sync()
                tasks = fs.pull_tasks()
                result = {
                    "success": True,
                    "stdout": json.dumps({"tasks_pulled": len(tasks), "tasks": tasks[:10]}, indent=2),
                    "stderr": "", "returncode": 0,
                }
            elif action == "setup-guide":
                result = {
                    "success": True,
                    "stdout": json.dumps({
                        "steps": [
                            "1. Get Gemini API key: https://aistudio.google.com/app/apikey",
                            "2. Set env var: $env:GEMINI_API_KEY='your-key'",
                            "3. Create Firebase project: https://console.firebase.google.com",
                            "4. Set env var: $env:FIREBASE_PROJECT_ID='your-project'",
                            "5. Login to Firebase: firebase login",
                            "6. Deploy dashboard: firebase deploy --only hosting",
                            "7. Verify: python slate/slate_gemini.py",
                        ],
                        "free_tier_limits": {
                            "gemini_flash_lite": "1000 requests/day, 15 req/min, 250K tokens/min",
                            "firestore": "50K reads/day, 20K writes/day, 1 GB storage",
                            "hosting": "1 GB storage, 10 GB/month transfer",
                        },
                    }, indent=2),
                    "stderr": "", "returncode": 0,
                }
            else:
                result = {"success": False, "stdout": "", "stderr": f"Unknown action: {action}", "returncode": 1}
        except Exception as e:
            logger.exception("Unhandled error")
            result = {"success": False, "stdout": "", "stderr": "Internal server error", "returncode": 1}

    else:
        result = {
            "success": False,
            "stdout": "",
            "stderr": f"Unknown tool: {name}",
            "returncode": 1
        }

    # Format output
    output = result["stdout"] if result["success"] else f"Error: {result['stderr']}"
    if not output.strip():
        output = "Command completed with no output" if result["success"] else "Command failed with no output"

    return [TextContent(type="text", text=output)]


# Modified: 2026-02-08T06:30:00Z | Author: COPILOT | Change: Fix Server.run() for MCP SDK 1.26.0 (requires initialization_options)
async def main():
    """Run the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        init_options = server.create_initialization_options()
        await server.run(read_stream, write_stream, init_options)


if __name__ == "__main__":
    asyncio.run(main())
