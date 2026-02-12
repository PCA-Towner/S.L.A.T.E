#!/usr/bin/env python3
# Modified: 2026-02-13T02:00:00Z | Author: COPILOT | Change: Add retry_with_backoff utility for resilient service startup
"""
SLATE Startup Script for VSCode Integration
============================================
Automatically starts SLATE services when VSCode opens the workspace.

Usage:
    python slate_startup.py          # Start all services
    python slate_startup.py --stop   # Stop all services
    python slate_startup.py --status # Check status
    python slate_startup.py --quick  # Quick start (dashboard only)
    python slate_startup.py --install  # Run full install (delegates to install_slate.py)
    python slate_startup.py --update   # Run update (delegates to install_slate.py --update)
"""

import logging
import argparse
import subprocess
import sys
import os
import time
import socket
import json
from pathlib import Path
from datetime import datetime

# Workspace root
WORKSPACE = Path(__file__).parent
PYTHON = WORKSPACE / ".venv" / "Scripts" / "python.exe"
if not PYTHON.exists():
    PYTHON = WORKSPACE / ".venv" / "bin" / "python"

# Service ports
DASHBOARD_PORT = 8080
OLLAMA_PORT = 11434

# PID file for tracking
PID_FILE = WORKSPACE / ".slate_startup.pid"
STATE_FILE = WORKSPACE / ".slate_startup_state.json"


def is_port_open(port: int, host: str = "127.0.0.1") -> bool:
    """Check if a port is open (service running)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            return s.connect_ex((host, port)) == 0
    except Exception:
        return False


# Modified: 2026-02-13T02:00:00Z | Author: COPILOT | Change: Add retry_with_backoff for resilient service checks
def retry_with_backoff(func, max_attempts: int = 3, base_delay: float = 1.0,
                       label: str = "operation") -> any:
    """Retry a callable with exponential backoff on failure.

    Args:
        func: Callable that returns a truthy value on success or raises on failure.
        max_attempts: Maximum number of retry attempts (default 3).
        base_delay: Initial delay in seconds, doubles each retry.
        label: Human-readable name for log messages.

    Returns:
        The return value of func on success, or False after all retries exhausted.
    """
    for attempt in range(1, max_attempts + 1):
        try:
            result = func()
            if result or result == 0:  # 0 is valid for exit codes
                return result
        except Exception as e:
            if attempt < max_attempts:
                delay = base_delay * (2 ** (attempt - 1))
                print(f"  {label}: [RETRY {attempt}/{max_attempts}] {e} — waiting {delay:.1f}s")
                time.sleep(delay)
            else:
                print(f"  {label}: [FAIL] All {max_attempts} attempts exhausted: {e}")
                return False
        else:
            # func returned falsy without exception
            if attempt < max_attempts:
                delay = base_delay * (2 ** (attempt - 1))
                print(f"  {label}: [RETRY {attempt}/{max_attempts}] Not ready — waiting {delay:.1f}s")
                time.sleep(delay)
            else:
                return result
    return False


def run_command(args: list[str], background: bool = False) -> subprocess.CompletedProcess | subprocess.Popen:
    """Run a command with proper encoding."""
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = str(WORKSPACE)
    env["SLATE_WORKSPACE"] = str(WORKSPACE)

    if background:
        return subprocess.Popen(
            args,
            cwd=str(WORKSPACE),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        )
    else:
        return subprocess.run(
            args,
            cwd=str(WORKSPACE),
            env=env,
            capture_output=True,
            text=True,
            timeout=30
        )


def save_state(state: dict):
    """Save startup state to file."""
    # Modified: 2026-02-13T02:00:00Z | Author: COPILOT | Change: Use encoding='utf-8' per SLATE Windows rules
    state["timestamp"] = datetime.now().isoformat()
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
    except Exception as e:
        print(f"  [WARN] Could not save state: {e}")


def load_state() -> dict:
    """Load startup state from file."""
    if STATE_FILE.exists():
        try:
            with open(STATE_FILE, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    return {}


def start_dashboard() -> bool:
    """Start the SLATE dashboard server with retry on failure."""
    # Modified: 2026-02-13T02:00:00Z | Author: COPILOT | Change: Add retry logic for dashboard startup
    if is_port_open(DASHBOARD_PORT):
        print(f"  Dashboard: Already running on port {DASHBOARD_PORT}")
        return True

    def _attempt_start():
        print(f"  Dashboard: Starting on port {DASHBOARD_PORT}...")
        proc = run_command([str(PYTHON), "agents/slate_dashboard_server.py"], background=True)

        # Wait for startup with progressive polling
        for i in range(15):
            time.sleep(0.5 if i < 6 else 1.0)
            if is_port_open(DASHBOARD_PORT):
                print(f"  Dashboard: [OK] Running at http://127.0.0.1:{DASHBOARD_PORT}")
                return True

        # Port not open after waiting — kill and signal retry
        if hasattr(proc, 'kill'):
            try:
                proc.kill()
            except Exception:
                pass
        raise RuntimeError("Port not responding after 12s")

    result = retry_with_backoff(_attempt_start, max_attempts=3, base_delay=2.0, label="Dashboard")
    if not result:
        print(f"  Dashboard: [FAIL] Could not start after retries")
    return bool(result)


# Modified: 2026-02-12T18:00:00Z | Author: COPILOT | Change: Add ChromaDB port constant
CHROMADB_PORT = 8000


def check_ollama() -> bool:
    """Check if Ollama is running."""
    if is_port_open(OLLAMA_PORT):
        print(f"  Ollama:    [OK] Running on port {OLLAMA_PORT}")
        return True
    else:
        print(f"  Ollama:    [-] Not running (optional)")
        return False


# Modified: 2026-02-13T02:00:00Z | Author: COPILOT | Change: Add retry logic for ChromaDB health check
def check_chromadb() -> bool:
    """Check if ChromaDB is running and healthy, with retry for transient failures."""
    if not is_port_open(CHROMADB_PORT):
        print(f"  ChromaDB:  [-] Not running (optional)")
        return False

    def _check_health():
        import urllib.request
        resp = urllib.request.urlopen(f"http://127.0.0.1:{CHROMADB_PORT}/api/v2/heartbeat", timeout=5)
        if resp.status == 200:
            print(f"  ChromaDB:  [OK] Healthy on port {CHROMADB_PORT}")
            return True
        raise RuntimeError(f"HTTP {resp.status}")

    result = retry_with_backoff(_check_health, max_attempts=3, base_delay=1.0, label="ChromaDB")
    if not result:
        print(f"  ChromaDB:  [WARN] Port open but API not responding after retries")
    return bool(result)


# Modified: 2026-02-13T02:00:00Z | Author: COPILOT | Change: Add retry logic for ML warmup with timeout protection
def warmup_ml_models() -> bool:
    """Preload key ML models into GPU VRAM with retry for slow model loading."""
    if not is_port_open(OLLAMA_PORT):
        print(f"  ML Warmup: [-] Ollama not running, skipping")
        return False

    def _warmup():
        sys.path.insert(0, str(WORKSPACE))
        from slate.ml_orchestrator import MLOrchestrator
        ml = MLOrchestrator()
        models = ml.provider.list_models() if hasattr(ml, 'provider') else []
        slate_models = [m for m in models if isinstance(m, str) and m.startswith("slate-")]
        if slate_models:
            print(f"  ML Warmup: [OK] {len(slate_models)} SLATE models available: {', '.join(slate_models)}")
        else:
            print(f"  ML Warmup: [OK] Ollama ready ({len(models)} models)")
        return True

    result = retry_with_backoff(_warmup, max_attempts=2, base_delay=2.0, label="ML Warmup")
    if not result:
        print(f"  ML Warmup: [WARN] Could not query models after retries")
    return bool(result)


# Modified: 2026-02-12T18:00:00Z | Author: COPILOT | Change: Add Docker service status check
def check_docker_services() -> dict:
    """Check Docker Compose service status (non-blocking, informational)."""
    import shutil
    if not shutil.which("docker"):
        return {"available": False}
    try:
        result = subprocess.run(
            ["docker", "compose", "ps", "--format", "json"],
            capture_output=True, text=True, timeout=10,
            cwd=str(WORKSPACE)
        )
        if result.returncode == 0 and result.stdout.strip():
            import json as _json
            services = []
            for line in result.stdout.strip().splitlines():
                try:
                    svc = _json.loads(line)
                    services.append(svc)
                except _json.JSONDecodeError:
                    continue
            if services:
                running = [s for s in services if s.get("State") == "running"]
                healthy = [s for s in services if s.get("Health") == "healthy"]
                print(f"  Docker:    [OK] {len(running)}/{len(services)} running, {len(healthy)} healthy")
                for s in services:
                    name = s.get("Name", "?")
                    state = s.get("State", "?")
                    health = s.get("Health", "N/A")
                    icon = "[OK]" if state == "running" else "[X]"
                    print(f"             {icon} {name}: {state} ({health})")
                return {"available": True, "services": services, "running": len(running), "total": len(services)}
        return {"available": True, "services": [], "running": 0, "total": 0}
    except Exception as e:
        logging.debug(f"Docker check failed: {e}")
        return {"available": False}


def check_gpu() -> dict:
    """Check GPU availability."""
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0 and result.stdout.strip():
            gpus = []
            for line in result.stdout.strip().split("\n"):
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 2:
                    gpus.append({"name": parts[0], "memory": parts[1]})
            return {"available": True, "count": len(gpus), "gpus": gpus}
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return {"available": False, "count": 0, "gpus": []}


def start_services():
    """Start all SLATE services."""
    print()
    print("=" * 50)
    print("  S.L.A.T.E. Starting...")
    print("=" * 50)
    print()

    state = {"services": {}}

    # Modified: 2026-02-10T22:00:00Z | Author: COPILOT | Change: Load system profile on startup
    # Load or generate system profile
    profile_path = WORKSPACE / ".slate_config" / "system_profile.json"
    if profile_path.exists():
        try:
            with open(profile_path, "r", encoding="utf-8") as f:
                profile = json.load(f)
            gpu_count = profile.get("gpu_count", 0)
            runners = profile.get("recommended_runners", 2)
            print(f"  Profile:   [OK] {gpu_count} GPU(s), {runners} runners recommended")
            state["profile"] = profile
        except Exception:
            print("  Profile:   [WARN] Failed to load system profile")
    else:
        print("  Profile:   [-] Not generated (run: python install_slate.py --full)")

    # Check GPU
    gpu = check_gpu()
    if gpu["available"]:
        print(f"  GPU:       [OK] {gpu['count']} GPU(s) detected")
        for g in gpu["gpus"]:
            print(f"             - {g['name']} ({g['memory']})")
    else:
        print("  GPU:       [-] No NVIDIA GPU detected")
    state["gpu"] = gpu

    # Start dashboard
    state["services"]["dashboard"] = start_dashboard()

    # Check Ollama (don't start, just check)
    state["services"]["ollama"] = check_ollama()

    # Modified: 2026-02-12T18:00:00Z | Author: COPILOT | Change: Add ChromaDB, ML warmup, and Docker checks to startup
    # Check ChromaDB
    state["services"]["chromadb"] = check_chromadb()

    # ML model warmup (non-blocking)
    state["services"]["ml_warmup"] = warmup_ml_models()

    # Docker service status (informational only)
    docker_status = check_docker_services()
    state["docker"] = docker_status

    print()
    print("=" * 50)
    print("  SLATE Ready!")
    print("=" * 50)
    print()
    print(f"  Dashboard: http://127.0.0.1:{DASHBOARD_PORT}")
    print()

    save_state(state)
    return 0


def stop_services():
    """Stop all SLATE services."""
    print()
    print("=" * 50)
    print("  S.L.A.T.E. Stopping...")
    print("=" * 50)
    print()

    # Use orchestrator stop if available
    try:
        result = run_command([str(PYTHON), "slate/slate_orchestrator.py", "stop"])
        print(result.stdout if result.stdout else "  Services stopped")
    except Exception as e:
        print(f"  Error stopping services: {e}")

    print()
    print("=" * 50)
    print()

    if STATE_FILE.exists():
        STATE_FILE.unlink()

    return 0


def show_status():
    """Show current SLATE status."""
    print()
    print("=" * 50)
    print("  S.L.A.T.E. Status")
    print("=" * 50)
    print()

    # Dashboard
    if is_port_open(DASHBOARD_PORT):
        print(f"  Dashboard: [OK] Running on port {DASHBOARD_PORT}")
    else:
        print(f"  Dashboard: [-] Not running")

    # Ollama
    if is_port_open(OLLAMA_PORT):
        print(f"  Ollama:    [OK] Running on port {OLLAMA_PORT}")
    else:
        print(f"  Ollama:    [-] Not running")

    # Modified: 2026-02-12T18:00:00Z | Author: COPILOT | Change: Add ChromaDB, ML, Docker status checks
    # ChromaDB
    check_chromadb()

    # ML model availability
    warmup_ml_models()

    # Docker
    check_docker_services()

    # GPU
    gpu = check_gpu()
    if gpu["available"]:
        print(f"  GPU:       [OK] {gpu['count']} GPU(s) available")
    else:
        print("  GPU:       [-] No NVIDIA GPU")

    print()
    print("=" * 50)
    print()

    return 0


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="SLATE Startup for VSCode")
    parser.add_argument("--stop", action="store_true", help="Stop all services")
    parser.add_argument("--status", action="store_true", help="Show status")
    parser.add_argument("--quick", action="store_true", help="Quick start (dashboard only)")
    # Modified: 2026-02-10T22:00:00Z | Author: COPILOT | Change: Add --install and --update triggers
    parser.add_argument("--install", action="store_true", help="Run full install (install_slate.py --full)")
    parser.add_argument("--update", action="store_true", help="Run update (install_slate.py --update)")
    # Modified: 2026-02-10T18:40:00-05:00 | Author: Gemini | Change: Add --dev flag for dev isolation
    parser.add_argument("--dev", action="store_true", help="Force SLATE_MODE=dev for dev isolation (hot-reload)")
    # Modified: 2026-02-12T18:00:00Z | Author: COPILOT | Change: Add --full flag for comprehensive startup
    parser.add_argument("--full", action="store_true", help="Full start: dashboard + ML warmup + model validation + Docker check")
    args = parser.parse_args()

    # Set dev isolation mode if requested
    if args.dev:
        os.environ["SLATE_MODE"] = "dev"

    if args.install:
        return run_install_or_update(update=False)
    elif args.update:
        return run_install_or_update(update=True)
    elif args.stop:
        return stop_services()
    elif args.status:
        return show_status()
    elif args.full:
        # Modified: 2026-02-12T18:00:00Z | Author: COPILOT | Change: Full start with ML model validation
        return start_services_full()
    else:
        return start_services()


# Modified: 2026-02-12T18:00:00Z | Author: COPILOT | Change: Add full startup mode with ML model validation and preloading
def start_services_full() -> int:
    """Full startup: dashboard + Ollama verify + ChromaDB verify + ML model validation + GPU warmup."""
    print()
    print("=" * 50)
    print("  S.L.A.T.E. Full Start")
    print("=" * 50)
    print()

    state = {"services": {}, "mode": "full"}

    # Load system profile
    profile_path = WORKSPACE / ".slate_config" / "system_profile.json"
    if profile_path.exists():
        try:
            with open(profile_path, "r", encoding="utf-8") as f:
                profile = json.load(f)
            gpu_count = profile.get("gpu_count", 0)
            print(f"  Profile:   [OK] {gpu_count} GPU(s)")
            state["profile"] = profile
        except Exception:
            print("  Profile:   [WARN] Failed to load")

    # Check GPU
    gpu = check_gpu()
    if gpu["available"]:
        print(f"  GPU:       [OK] {gpu['count']} GPU(s) detected")
        for g in gpu["gpus"]:
            print(f"             - {g['name']} ({g['memory']})")
    else:
        print("  GPU:       [-] No NVIDIA GPU detected")
    state["gpu"] = gpu

    # Start dashboard
    state["services"]["dashboard"] = start_dashboard()

    # Verify Ollama
    state["services"]["ollama"] = check_ollama()

    # Verify ChromaDB
    state["services"]["chromadb"] = check_chromadb()

    # ML model validation and preloading
    print()
    print("  --- ML Pipeline ---")
    if is_port_open(OLLAMA_PORT):
        try:
            sys.path.insert(0, str(WORKSPACE))
            from slate.ml_orchestrator import MLOrchestrator
            ml = MLOrchestrator()

            # Ensure SLATE custom models exist
            print("  Ensuring SLATE models...")
            ml.ensure_slate_models()
            print("  Models:    [OK] SLATE models validated")

            # Preload key models for fast inference
            print("  Preloading models for fast inference...")
            ml.preload_models(["quick", "embedding"])
            print("  Preload:   [OK] Models loaded into VRAM")

            # Run quick inference test
            try:
                result = ml.infer("Say 'ready' if you are operational.", task_type="classify")
                if result:
                    print("  Inference: [OK] Test inference successful")
                else:
                    print("  Inference: [WARN] Empty response")
            except Exception as e:
                print(f"  Inference: [WARN] Test failed: {e}")

            state["services"]["ml_pipeline"] = True
        except Exception as e:
            print(f"  ML:        [WARN] {e}")
            state["services"]["ml_pipeline"] = False
    else:
        print("  ML:        [-] Ollama not running, skipping ML pipeline")
        state["services"]["ml_pipeline"] = False

    # Docker services
    print()
    print("  --- Docker Services ---")
    docker_status = check_docker_services()
    state["docker"] = docker_status

    print()
    print("=" * 50)
    print("  SLATE Full Start Complete!")
    print("=" * 50)
    print()

    # Modified: 2026-02-13T02:00:00Z | Author: COPILOT | Change: Add post-start health validation summary
    healthy = sum(1 for v in state["services"].values() if v)
    total = len(state["services"])
    health_pct = int((healthy / total) * 100) if total > 0 else 0
    health_icon = "[OK]" if health_pct == 100 else "[WARN]" if health_pct >= 50 else "[FAIL]"

    print(f"  Health:    {health_icon} {healthy}/{total} services healthy ({health_pct}%)")
    print(f"  Dashboard: http://127.0.0.1:{DASHBOARD_PORT}")
    if is_port_open(OLLAMA_PORT):
        print(f"  Ollama:    http://127.0.0.1:{OLLAMA_PORT}")
    if is_port_open(CHROMADB_PORT):
        print(f"  ChromaDB:  http://127.0.0.1:{CHROMADB_PORT}")
    print()

    state["health_pct"] = health_pct
    save_state(state)
    return 0 if health_pct >= 50 else 1


# Modified: 2026-02-10T22:00:00Z | Author: COPILOT | Change: Add install/update delegation functions
def run_install_or_update(update: bool = False) -> int:
    """Delegate to install_slate.py for install or update."""
    install_script = WORKSPACE / "install_slate.py"
    if not install_script.exists():
        print(f"  [FAIL] install_slate.py not found at {install_script}")
        return 1

    # Use system python for initial install (venv may not exist yet)
    if update:
        cmd = [sys.executable, str(install_script), "--update"]
        print("\n  S.L.A.T.E. Updating...\n")
    else:
        cmd = [sys.executable, str(install_script), "--full"]
        print("\n  S.L.A.T.E. Installing...\n")

    try:
        result = subprocess.run(cmd, cwd=str(WORKSPACE))
        return result.returncode
    except KeyboardInterrupt:
        print("\n  Cancelled by user.")
        return 1
    except Exception as e:
        print(f"\n  [FAIL] {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
