#!/usr/bin/env python3
"""
MCP HTTP Bridge — Exposes SLATE MCP tools as REST endpoints.
Modified: 2026-02-10T20:00:00Z | Author: COPILOT | Change: Create MCP HTTP bridge for Grok-SLATE browser client

LOCAL ONLY — binds to 127.0.0.1:8081
logger = logging.getLogger(__name__)

No external APIs. No telemetry. No data leaves your machine.

Usage:
    python slate/mcp_http_bridge.py              # Start on port 8081
    python slate/mcp_http_bridge.py --port 8082  # Custom port

The browser client (grok-slate.html) connects here for MCP tool access.
The dashboard API (port 8080) handles most operations — this bridge is optional
and exposes the MCP tool layer (slate_status, slate_workflow, etc.) as REST.
"""

import logging
import argparse
import asyncio
import os
import subprocess
import sys
from pathlib import Path

# Modified: 2026-02-10T20:00:00Z | Author: COPILOT | Change: Initial MCP HTTP bridge implementation

WORKSPACE = Path(__file__).resolve().parent.parent
PYTHON = str(WORKSPACE / '.venv' / 'Scripts' / 'python.exe') if os.name == 'nt' else str(WORKSPACE / '.venv' / 'bin' / 'python')

# Tool → command mapping (mirrors mcp_server.py tool definitions)
TOOLS = {
    'status': {
        'script': 'slate/slate_status.py',
        'args': ['--quick'],
        'description': 'System health check'
    },
    'runtime': {
        'script': 'slate/slate_runtime.py',
        'args': ['--check-all'],
        'description': 'Integration & dependency check (11 integrations)'
    },
    'workflow': {
        'script': 'slate/slate_workflow_manager.py',
        'args': ['--status'],
        'description': 'Task queue status'
    },
    'hardware': {
        'script': 'slate/slate_hardware_optimizer.py',
        'args': [],
        'description': 'GPU detection & optimization'
    },
    'benchmark': {
        'script': 'slate/slate_benchmark.py',
        'args': [],
        'description': 'Performance benchmarks'
    },
    'gpu': {
        'script': 'slate/slate_gpu_manager.py',
        'args': ['--status'],
        'description': 'Dual-GPU load balancing status'
    },
    'orchestrator': {
        'script': 'slate/slate_orchestrator.py',
        'args': ['status'],
        'description': 'Service orchestration status'
    },
    'runner': {
        'script': 'slate/slate_runner_manager.py',
        'args': ['--status'],
        'description': 'GitHub Actions runner status'
    },
    'chromadb': {
        'script': 'slate/slate_chromadb.py',
        'args': ['--status'],
        'description': 'ChromaDB vector store status'
    },
    'k8s': {
        'script': 'slate/slate_k8s_deploy.py',
        'args': ['--status'],
        'description': 'Kubernetes cluster status'
    },
    'alignment': {
        'script': 'slate/slate_alignment.py',
        'args': ['--score'],
        'description': 'Codebase alignment score'
    },
    'analytics': {
        'script': 'slate/slate_analytics.py',
        'args': ['--summary'],
        'description': 'Token usage & cost summary'
    },
    'workflow_cleanup': {
        'script': 'slate/slate_workflow_manager.py',
        'args': ['--cleanup'],
        'description': 'Clean stale/deprecated tasks'
    },
    'workflow_enforce': {
        'script': 'slate/slate_workflow_manager.py',
        'args': ['--enforce'],
        'description': 'Enforce task completion rules'
    },
    'adaptive': {
        'script': 'slate/adaptive_instructions.py',
        'args': ['--status'],
        'description': 'Adaptive instruction layer status'
    },
}


def run_tool(tool_name: str) -> dict:
    """Execute a SLATE tool and return output."""
    if tool_name not in TOOLS:
        return {'error': f'Unknown tool: {tool_name}', 'available': list(TOOLS.keys())}

    tool = TOOLS[tool_name]
    script = str(WORKSPACE / tool['script'])

    if not Path(script).exists():
        return {'error': f'Script not found: {tool["script"]}', 'tool': tool_name}

    try:
        result = subprocess.run(
            [PYTHON, script] + tool['args'],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=str(WORKSPACE),
            encoding='utf-8',
            errors='replace'
        )
        return {
            'tool': tool_name,
            'description': tool['description'],
            'output': result.stdout.strip(),
            'stderr': result.stderr.strip() if result.stderr.strip() else None,
            'exit_code': result.returncode,
            'success': result.returncode == 0
        }
    except subprocess.TimeoutExpired:
        return {'error': 'Timeout (60s)', 'tool': tool_name}
    except Exception as e:
        logger.exception("Unhandled error")
        return {'error': "Internal server error", 'tool': tool_name}


def create_app():
    """Create FastAPI application — LOCAL ONLY (127.0.0.1)."""
    try:
        from fastapi import FastAPI
        from fastapi.middleware.cors import CORSMiddleware
        from fastapi.responses import JSONResponse
    except ImportError:
        print("ERROR: FastAPI not installed. Run: pip install fastapi uvicorn")
        print("       Or use the dashboard API (port 8080) directly.")
        sys.exit(1)

    app = FastAPI(
        title="SLATE MCP HTTP Bridge",
        description="LOCAL ONLY — exposes SLATE MCP tools as REST endpoints",
        version="1.0.0"
    )

    # CORS for browser access (localhost only)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Browser on any origin can access localhost
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    async def health():
        return {"status": "ok", "service": "mcp-http-bridge", "host": "127.0.0.1", "tools": len(TOOLS)}

    @app.get("/tools")
    async def list_tools():
        return {
            "tools": {
                name: {"description": t["description"], "script": t["script"]}
                for name, t in TOOLS.items()
            }
        }

    @app.get("/tool/{tool_name}")
    async def execute_tool(tool_name: str):
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, run_tool, tool_name)
        status = 200 if result.get('success', False) or 'error' not in result else 400
        return JSONResponse(content=result, status_code=status)

    @app.post("/tool/{tool_name}")
    async def execute_tool_post(tool_name: str):
        """POST variant for tools that may need body params in the future."""
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, run_tool, tool_name)
        status = 200 if result.get('success', False) or 'error' not in result else 400
        return JSONResponse(content=result, status_code=status)

    return app


def main():
    parser = argparse.ArgumentParser(description='SLATE MCP HTTP Bridge — LOCAL ONLY')
    parser.add_argument('--port', type=int, default=8081, help='Port (default: 8081)')
    parser.add_argument('--list', action='store_true', help='List available tools and exit')
    args = parser.parse_args()

    if args.list:
        print("Available MCP tools:")
        for name, t in TOOLS.items():
            print(f"  {name:20s} — {t['description']}")
        return

    try:
        import uvicorn
    except ImportError:
        print("ERROR: uvicorn not installed. Run: pip install uvicorn")
        sys.exit(1)

    app = create_app()

    print(f"╔══════════════════════════════════════════╗")
    print(f"║  SLATE MCP HTTP Bridge                   ║")
    print(f"║  LOCAL ONLY — http://127.0.0.1:{args.port}      ║")
    print(f"║  Tools: {len(TOOLS):2d}                              ║")
    print(f"║  Endpoints:                              ║")
    print(f"║    GET  /health      — Health check      ║")
    print(f"║    GET  /tools       — List tools        ║")
    print(f"║    GET  /tool/{{name}} — Execute tool      ║")
    print(f"╚══════════════════════════════════════════╝")

    # SECURITY: 127.0.0.1 ONLY — never 0.0.0.0
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="info")


if __name__ == '__main__':
    main()
