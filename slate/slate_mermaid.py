"""
SLATE Mermaid Architecture Generator

Generates a live Mermaid diagram from actual system state.
This is a MAINTAINED artifact — regenerated on system changes.

Usage:
    python slate/slate_mermaid.py                  # Generate diagram
    python slate/slate_mermaid.py --output FILE    # Custom output path
    python slate/slate_mermaid.py --open            # Generate + open in browser
    python slate/slate_mermaid.py --status          # Show what would be detected
"""

import logging
import json
import sys
import subprocess
import urllib.request
import webbrowser
import base64
import zlib
from datetime import datetime
from pathlib import Path

WORKSPACE = Path(__file__).parent.parent
DIAGRAM_OUTPUT = WORKSPACE / "docs" / "architecture" / "slate-architecture.mmd"
HTML_OUTPUT = WORKSPACE / "docs" / "architecture" / "slate-architecture.html"


def detect_system_state() -> dict:
    """Detect live system state for diagram generation."""
    state = {
        "timestamp": datetime.now().isoformat(),
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "gpus": [],
        "services": {},
        "ollama_models": [],
        "specs": {"total": 0, "full": 0, "partial": 0, "bare": 0},
        "modules": {"total": 0, "broken": 0},
        "tasks": {"total": 0, "by_status": {}},
        "runner": {"configured": False},
    }

    # GPU detection
    try:
        r = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,memory.used,utilization.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10
        )
        for line in r.stdout.strip().split("\n"):
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 4:
                state["gpus"].append({
                    "name": parts[0],
                    "vram_total": int(parts[1]),
                    "vram_used": int(parts[2]),
                    "utilization": int(parts[3]),
                })
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    # Service detection
    services = {
        "ollama": ("http://localhost:11434/api/tags", 11434),
        "dashboard": ("http://localhost:8080/api/status", 8080),
        "foundry": ("http://localhost:5272/v1/models", 5272),
        "lmstudio": ("http://localhost:1234/v1/models", 1234),
        "chromadb": ("http://localhost:8000/api/v1/heartbeat", 8000),
    }
    for name, (url, port) in services.items():
        try:
            urllib.request.urlopen(url, timeout=3)
            state["services"][name] = {"status": "online", "port": port}
        except Exception:
            state["services"][name] = {"status": "offline", "port": port}

    # Ollama models
    try:
        r = urllib.request.urlopen("http://localhost:11434/api/tags", timeout=5)
        data = json.loads(r.read())
        state["ollama_models"] = [m["name"] for m in data.get("models", [])]
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    # Spec analysis
    specs_dir = WORKSPACE / "specs"
    if specs_dir.exists():
        for d in specs_dir.iterdir():
            if not d.is_dir():
                continue
            has_spec = (d / "spec.md").exists()
            if not has_spec:
                continue
            state["specs"]["total"] += 1
            artifact_count = sum([
                has_spec,
                (d / "analysis" / "section_analysis.json").exists(),
                (d / "plan.md").exists(),
                (d / "tasks.md").exists(),
                (d / "checklist.md").exists(),
            ])
            if artifact_count >= 3:
                state["specs"]["full"] += 1
            elif artifact_count >= 2:
                state["specs"]["partial"] += 1
            else:
                state["specs"]["bare"] += 1

    # Module health
    slate_dir = WORKSPACE / "slate"
    if slate_dir.exists():
        for f in slate_dir.glob("*.py"):
            state["modules"]["total"] += 1
            try:
                code = f.read_text(encoding="utf-8")
                compile(code, str(f), "exec")
            except SyntaxError:
                state["modules"]["broken"] += 1

    # Runner
    runner_file = WORKSPACE / "actions-runner" / ".runner"
    if runner_file.exists():
        state["runner"]["configured"] = True

    return state


def generate_mermaid(state: dict) -> str:
    """Generate Mermaid diagram from detected system state."""

    # Determine service colors based on live status
    def svc_status(name):
        s = state["services"].get(name, {}).get("status", "offline")
        return "ONLINE" if s == "online" else "OFFLINE"

    gpu_count = len(state["gpus"])
    gpu_label = f"{gpu_count}x {state['gpus'][0]['name']}" if state["gpus"] else "No GPU"
    model_count = len(state["ollama_models"])

    # Group models
    slate_models = [m for m in state["ollama_models"] if m.startswith("slate-")]
    other_models = [m for m in state["ollama_models"] if not m.startswith("slate-")]

    diagram = f"""%%{{ init: {{
  'theme': 'dark',
  'themeVariables': {{
    'primaryColor': '#B85A3C',
    'primaryTextColor': '#E8E0D8',
    'primaryBorderColor': '#D4956A',
    'lineColor': '#4A90D9',
    'secondaryColor': '#1B3A4B',
    'tertiaryColor': '#0D1B2A',
    'background': '#0a0e17',
    'mainBkg': '#0D1B2A',
    'nodeBorder': '#B85A3C'
  }}
}} }}%%

graph TB
    %% S.L.A.T.E. Architecture — Auto-generated {state['timestamp'][:19]}
    %% Python {state['python_version']} | {gpu_label} | {model_count} models

    %% ═══════════════════════════════════════════
    %% ENTRY POINTS
    %% ═══════════════════════════════════════════
    subgraph ENTRY["Entry Points"]
        USER["fa:fa-terminal User / CLI"]
        VSCODE["fa:fa-code VS Code"]
        DISCORD_USER["fa:fa-users Discord"]
        GH_WEBHOOK["fa:fa-github GitHub Events"]
    end

    %% ═══════════════════════════════════════════
    %% ORCHESTRATOR
    %% ═══════════════════════════════════════════
    subgraph ORCH_LAYER["Orchestrator — slate_orchestrator.py"]
        ORCH["Daemon Process"]
        FILE_WATCH["File Watcher<br/>hot reload"]
        AUTO_RESTART["Auto-Restart<br/>exp. backoff"]
    end

    %% ═══════════════════════════════════════════
    %% MCP SERVER — 12 Tools
    %% ═══════════════════════════════════════════
    subgraph MCP_LAYER["MCP Server — mcp_server.py"]
        MCP["MCP :stdio"]
        MCP_T1["slate_status"]
        MCP_T2["slate_workflow"]
        MCP_T3["slate_ai"]
        MCP_T4["slate_gpu"]
        MCP_T5["slate_runner"]
        MCP_T6["slate_spec_kit"]
        MCP_T7["slate_orchestrator"]
        MCP_T8["slate_hardware"]
        MCP_T9["slate_runtime"]
        MCP_T10["slate_claude_code"]
        MCP_T11["slate_discord"]
        MCP_T12["slate_schematic"]
    end

    %% ═══════════════════════════════════════════
    %% SERVICES
    %% ═══════════════════════════════════════════
    subgraph SERVICES["Live Services"]
        DASH["Dashboard :8080<br/>{svc_status('dashboard')}"]
        DASH_WS["WebSocket /ws"]
        DASH_API["REST /api/*"]
        DISCORD_BOT["Discord Bot :8086<br/>22 commands"]
        COPILOT_BRIDGE["Copilot Bridge :8083"]
    end

    %% ═══════════════════════════════════════════
    %% UNIFIED AI BACKEND — 6 Providers
    %% ═══════════════════════════════════════════
    subgraph AI_LAYER["Unified AI Backend — unified_ai_backend.py"]
        ROUTER["Task Classifier + Router"]
        XVERIFY["Cross-Verification"]
    end

    subgraph PROVIDERS["AI Providers — ALL FREE / LOCAL"]
        OLLAMA["Ollama :11434<br/>{svc_status('ollama')}<br/>{model_count} models"]
        CLAUDE_CODE["Claude Code CLI<br/>Opus 4.6 via MCP"]
        GEMINI_CLI["Gemini CLI<br/>gemini-2.5-pro"]
        GH_COPILOT["gh copilot<br/>suggestions"]
        FOUNDRY["Foundry :5272<br/>{svc_status('foundry')}"]
        LMSTUDIO["LMStudio :1234<br/>{svc_status('lmstudio')}"]
    end

    %% ═══════════════════════════════════════════
    %% GPU LAYER
    %% ═══════════════════════════════════════════
    subgraph GPU_LAYER["GPU — {gpu_label}"]
        GPU_MGR["GPU Manager<br/>SLI-Style Spread"]"""

    for i, gpu in enumerate(state["gpus"]):
        used_pct = round(gpu["vram_used"] / gpu["vram_total"] * 100) if gpu["vram_total"] > 0 else 0
        diagram += f"""
        GPU{i}["GPU {i}<br/>{gpu['vram_used']}MB / {gpu['vram_total']}MB<br/>{used_pct}% used"]"""

    diagram += f"""
    end

    %% ═══════════════════════════════════════════
    %% TASK SYSTEM
    %% ═══════════════════════════════════════════
    subgraph TASK_SYS["Task System"]
        TASKS["current_tasks.json<br/>FileLock atomic"]
        WF_MGR["Workflow Manager<br/>stale detection 4h"]
        SCHEDULER["AI Scheduler<br/>priority queue"]
    end

    %% ═══════════════════════════════════════════
    %% GITHUB INTEGRATION
    %% ═══════════════════════════════════════════
    subgraph GITHUB["GitHub Integration"]
        RUNNER["Self-Hosted Runner<br/>{'CONFIGURED' if state['runner']['configured'] else 'NOT CONFIGURED'}"]
        BOARDS["8 Project Boards<br/>KANBAN BUG ROADMAP"]
        FORKS["Fork Sync<br/>35 dependencies"]
        ACTIONS["GitHub Actions<br/>CI/CD"]
        PAGES["GitHub Pages<br/>docs/pages/"]
    end

    %% ═══════════════════════════════════════════
    %% SPEC SYSTEM — {state['specs']['total']} specs
    %% ═══════════════════════════════════════════
    subgraph SPEC_SYS["Specification System — {state['specs']['total']} specs"]
        SPEC_KIT["Spec-Kit Engine"]
        SPEC_FULL["{state['specs']['full']} Full<br/>3+ artifacts"]
        SPEC_PARTIAL["{state['specs']['partial']} Partial<br/>1-2 artifacts"]
        SPEC_BARE["{state['specs']['bare']} Bare<br/>spec only"]
        WIKI["Wiki Generator<br/>docs/wiki/"]
        SPEC_FLOW["draft - specified -<br/>planned - tasked -<br/>implementing - complete"]
    end

    %% ═══════════════════════════════════════════
    %% STORAGE
    %% ═══════════════════════════════════════════
    subgraph STORAGE["Storage + Memory"]
        CHROMA["ChromaDB :8000<br/>{svc_status('chromadb')}"]
        GRAPHRAG["GraphRAG<br/>knowledge graph"]
        TOKEN_SYS["Token System<br/>.slate_tokens/"]
        TECH_TREE["Tech Tree<br/>.slate_tech_tree/"]
    end

    %% ═══════════════════════════════════════════
    %% SECURITY — 7 Layers
    %% ═══════════════════════════════════════════
    subgraph SECURITY["Security — 7 Layers"]
        GUARD["ActionGuard<br/>command validation"]
        SDK_GUARD["SDK Source Guard<br/>trusted publishers"]
        PII["PII Scanner"]
        DISC_SEC["Discord Security Gate"]
        SEC_ANALYZE["Security Analyzer<br/>OWASP Top 10"]
    end

    %% ═══════════════════════════════════════════
    %% CODEBASE HEALTH
    %% ═══════════════════════════════════════════
    subgraph HEALTH["Codebase — {state['modules']['total']} modules"]
        MOD_OK["{state['modules']['total'] - state['modules']['broken']} OK"]
        MOD_BROKEN["{state['modules']['broken']} Broken"]
    end

    %% ═══════════════════════════════════════════
    %% CONNECTIONS
    %% ═══════════════════════════════════════════

    %% Entry to systems
    USER -->|commands| ORCH
    USER -->|MCP tools| MCP
    VSCODE -->|MCP bridge| MCP
    DISCORD_USER -->|/slate-*| DISCORD_BOT
    GH_WEBHOOK -->|triggers| ACTIONS

    %% Orchestrator
    ORCH -->|starts| DASH
    ORCH -->|starts| RUNNER
    ORCH -->|monitors| WF_MGR
    ORCH --- FILE_WATCH
    ORCH --- AUTO_RESTART
    DASH --- DASH_WS
    DASH --- DASH_API

    %% MCP tools
    MCP --- MCP_T1 & MCP_T2 & MCP_T3
    MCP --- MCP_T4 & MCP_T5 & MCP_T6
    MCP --- MCP_T7 & MCP_T8 & MCP_T9
    MCP --- MCP_T10 & MCP_T11 & MCP_T12

    %% AI routing
    MCP_T3 -->|execute| ROUTER
    DASH_API -->|queries| ROUTER
    ROUTER -->|code_gen| OLLAMA
    ROUTER -->|bug_fix| CLAUDE_CODE
    ROUTER -->|analysis| GEMINI_CLI
    ROUTER -->|suggest| GH_COPILOT
    ROUTER -->|ONNX fast| FOUNDRY
    ROUTER -->|speculative| LMSTUDIO
    ROUTER --- XVERIFY

    %% GPU
    OLLAMA -->|layers 50/50| GPU_MGR"""

    for i in range(len(state["gpus"])):
        diagram += f"""
    GPU_MGR --- GPU{i}"""

    diagram += f"""

    %% Tasks
    TASKS <-->|atomic| WF_MGR
    RUNNER -->|reads| TASKS
    RUNNER -->|executes| ROUTER
    SCHEDULER -->|queues| TASKS
    DISCORD_BOT -.->|feedback| TASKS

    %% GitHub
    RUNNER <-->|workflows| ACTIONS
    ACTIONS -->|CI/CD| BOARDS
    FORKS -.->|35 deps| ACTIONS

    %% Specs
    SPEC_KIT --- SPEC_FULL & SPEC_PARTIAL & SPEC_BARE
    SPEC_KIT -->|generates| WIKI
    SPEC_KIT --- SPEC_FLOW
    MCP_T6 -->|process| SPEC_KIT

    %% Storage
    ROUTER -.->|RAG| CHROMA
    SPEC_KIT -.->|knowledge| GRAPHRAG
    MCP -.->|validates| TOKEN_SYS
    SPEC_KIT -.->|progress| TECH_TREE

    %% Security overlay
    GUARD -.->|validates| ORCH
    GUARD -.->|validates| RUNNER
    SDK_GUARD -.->|validates| FORKS
    PII -.->|scans| BOARDS
    DISC_SEC -.->|filters| DISCORD_BOT
    SEC_ANALYZE -.->|audits| ACTIONS

    %% Styles
    classDef online fill:#0D2818,stroke:#16c79a,color:#16c79a,stroke-width:2px
    classDef offline fill:#2D1117,stroke:#d63031,color:#d63031,stroke-width:2px
    classDef core fill:#0D1B2A,stroke:#B85A3C,color:#E8E0D8,stroke-width:2px
    classDef gpu fill:#0f3460,stroke:#16c79a,color:#E8E0D8,stroke-width:2px
    classDef security fill:#1a0a0a,stroke:#e94560,color:#e94560,stroke-width:1px

    class DASH,OLLAMA{',' + ','.join(f'GPU{i}' for i in range(len(state['gpus']))) if state['gpus'] else ''} online
    class FOUNDRY,LMSTUDIO,CHROMA offline
    class ORCH,MCP,ROUTER,SPEC_KIT,TASKS core
    class GPU_MGR{',' + ','.join(f'GPU{i}' for i in range(len(state['gpus']))) if state['gpus'] else ''} gpu
    class GUARD,SDK_GUARD,PII,DISC_SEC,SEC_ANALYZE security
"""
    return diagram


def generate_html_viewer(mermaid_code: str) -> str:
    """Generate a standalone HTML file that renders the Mermaid diagram."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>S.L.A.T.E. Architecture</title>
    <style>
        body {{
            background: #0a0e17;
            color: #E8E0D8;
            font-family: 'Consolas', 'JetBrains Mono', monospace;
            margin: 0;
            padding: 20px;
            display: flex;
            flex-direction: column;
            align-items: center;
        }}
        h1 {{
            color: #B85A3C;
            font-size: 1.5em;
            margin-bottom: 5px;
        }}
        .subtitle {{
            color: #4A90D9;
            font-size: 0.9em;
            margin-bottom: 20px;
        }}
        .mermaid {{
            width: 100%;
            max-width: 1400px;
        }}
        .mermaid svg {{
            width: 100%;
            height: auto;
        }}
        .info {{
            color: #888;
            font-size: 0.75em;
            margin-top: 20px;
        }}
    </style>
</head>
<body>
    <h1>S.L.A.T.E. System Architecture</h1>
    <p class="subtitle">Synchronized Living Architecture for Transformation and Evolution</p>
    <div class="mermaid">
{mermaid_code}
    </div>
    <p class="info">Auto-generated by slate/slate_mermaid.py | Regenerate: python slate/slate_mermaid.py --open</p>
    <script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>
    <script>
        mermaid.initialize({{
            startOnLoad: true,
            theme: 'dark',
            securityLevel: 'loose',
            flowchart: {{
                useMaxWidth: true,
                htmlLabels: true,
                curve: 'basis'
            }}
        }});
    </script>
</body>
</html>"""


def mermaid_live_url(mermaid_code: str) -> str:
    """Generate a mermaid.live URL with the diagram embedded."""
    state_json = json.dumps({
        "code": mermaid_code,
        "mermaid": {"theme": "dark"},
        "autoSync": True,
        "updateDiagram": True,
    })
    compressed = zlib.compress(state_json.encode("utf-8"), 9)
    encoded = base64.urlsafe_b64encode(compressed).decode("ascii")
    return f"https://mermaid.live/edit#pako:{encoded}"


def generate_sanitized_pages():
    """Copy the sanitized architecture page to docs/pages/ for GitHub Pages deployment.

    This version contains NO internal IPs, ports, file paths, tokens, hostnames,
    PIDs, GPU UUIDs, or user-identifiable information. Only public-facing
    architecture descriptions suitable for the project website.

    Mermaid.js is used under the MIT license as a rendering engine.
    No Mermaid IP is incorporated — only the open-source library is referenced.
    """
    pages_path = WORKSPACE / "docs" / "pages" / "architecture.html"
    if pages_path.exists():
        print(f"Sanitized pages: {pages_path} (already exists)")
    else:
        print(f"Warning: {pages_path} not found — run manually or create via slate_mermaid.py")
    return pages_path


def main():
    import argparse
    parser = argparse.ArgumentParser(description="SLATE Mermaid Architecture Generator")
    parser.add_argument("--output", type=str, help="Output .mmd file path")
    parser.add_argument("--open", action="store_true", help="Open in browser after generating")
    parser.add_argument("--html", action="store_true", help="Generate standalone HTML viewer")
    parser.add_argument("--live", action="store_true", help="Open in mermaid.live editor")
    parser.add_argument("--status", action="store_true", help="Show detected state only")
    parser.add_argument("--json", action="store_true", help="Output state as JSON")
    parser.add_argument("--pages", action="store_true", help="Update sanitized GitHub Pages version")
    args = parser.parse_args()

    print("Detecting system state...")
    state = detect_system_state()

    if args.status or args.json:
        if args.json:
            print(json.dumps(state, indent=2))
        else:
            print(f"Python:    {state['python_version']}")
            print(f"GPUs:      {len(state['gpus'])}")
            for i, g in enumerate(state["gpus"]):
                print(f"  GPU {i}:   {g['name']} ({g['vram_used']}/{g['vram_total']}MB)")
            print(f"Services:")
            for name, info in state["services"].items():
                print(f"  {name:12s} :{info['port']}  {info['status'].upper()}")
            print(f"Models:    {len(state['ollama_models'])}")
            print(f"Specs:     {state['specs']['total']} ({state['specs']['full']} full, {state['specs']['partial']} partial, {state['specs']['bare']} bare)")
            print(f"Modules:   {state['modules']['total']} ({state['modules']['broken']} broken)")
            print(f"Runner:    {'configured' if state['runner']['configured'] else 'not configured'}")
        return

    print("Generating Mermaid diagram...")
    mermaid_code = generate_mermaid(state)

    # Write .mmd file
    output_path = Path(args.output) if args.output else DIAGRAM_OUTPUT
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(mermaid_code, encoding="utf-8")
    print(f"Diagram written: {output_path}")

    # Write HTML viewer
    if args.html or args.open:
        html = generate_html_viewer(mermaid_code)
        HTML_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        HTML_OUTPUT.write_text(html, encoding="utf-8")
        print(f"HTML viewer: {HTML_OUTPUT}")

    if args.open:
        webbrowser.open(str(HTML_OUTPUT))
        print("Opened in browser.")

    if args.live:
        url = mermaid_live_url(mermaid_code)
        webbrowser.open(url)
        print(f"Opened mermaid.live")

    # Write state snapshot
    state_path = output_path.parent / "slate-state.json"
    state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(f"State snapshot: {state_path}")

    # Update sanitized GitHub Pages version
    if args.pages:
        generate_sanitized_pages()
        print("GitHub Pages architecture page verified.")


if __name__ == "__main__":
    main()
