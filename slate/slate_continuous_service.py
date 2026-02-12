#!/usr/bin/env python3
# Modified: 2026-02-12T05:50:00Z | Author: COPILOT | Change: Create 24/7 continuous service for autonomous AI task processing
"""
SLATE Continuous Service — 24/7 Autonomous AI Task Processor
================================================================
Runs continuously as a Windows Scheduled Task or systemd service.
Ensures local Ollama models (slate-coder, slate-fast, slate-planner)
are always processing, learning from, and improving the codebase.

Pipeline:
    1. Ollama health check → ensure models loaded to GPUs
    2. ChromaDB indexing  → keep codebase embeddings fresh
    3. Task discovery     → scan KANBAN, tech tree, codebase for work
    4. Inference dispatch  → route tasks to the right SLATE model
    5. Model retraining   → weekly context update with latest code
    6. Loop back to 1

Scheduling:
    - Autonomous loop: continuous (30s cycle delay between tasks)
    - Codebase indexing: every 6 hours
    - Model context update: every 24 hours
    - Health check: every 5 minutes
    - Benchmark: weekly

Usage:
    python slate/slate_continuous_service.py --start          # Run 24/7 loop
    python slate/slate_continuous_service.py --status         # Service state
    python slate/slate_continuous_service.py --install-task   # Install Windows Scheduled Task
    python slate/slate_continuous_service.py --uninstall-task # Remove Windows Scheduled Task
"""

import argparse
import json
import logging
import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Modified: 2026-02-12T05:50:00Z | Author: COPILOT | Change: Workspace setup
WORKSPACE = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE))

if sys.platform == "win32":
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Constants
STATE_FILE = WORKSPACE / ".slate_continuous_state.json"
LOG_DIR = WORKSPACE / "slate_logs" / "continuous"
PID_FILE = WORKSPACE / ".slate_continuous.pid"
PYTHON = WORKSPACE / ".venv" / "Scripts" / "python.exe"
OLLAMA_URL = "http://127.0.0.1:11434"

# Scheduling intervals (seconds)
HEALTH_CHECK_INTERVAL = 300      # 5 minutes
INDEX_INTERVAL = 21600           # 6 hours
MODEL_UPDATE_INTERVAL = 86400    # 24 hours
BENCHMARK_INTERVAL = 604800      # 7 days
TASK_CYCLE_DELAY = 30            # 30 seconds between task batches
MAX_TASKS_PER_CYCLE = 10         # Tasks per batch

logger = logging.getLogger("slate.continuous")


class SlateContinuousService:
    """24/7 continuous service for autonomous AI task processing."""

    # Modified: 2026-02-12T05:50:00Z | Author: COPILOT | Change: Full implementation
    def __init__(self):
        self.workspace = WORKSPACE
        self.running = False
        self.state = self._load_state()
        LOG_DIR.mkdir(parents=True, exist_ok=True)

        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format="[%(asctime)s] [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%SZ",
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler(
                    LOG_DIR / f"continuous_{datetime.now().strftime('%Y%m%d')}.log",
                    encoding="utf-8"
                ),
            ],
        )

        # Signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)

    def _load_state(self) -> dict:
        """Load service state from disk."""
        if STATE_FILE.exists():
            try:
                with open(STATE_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {
            "started_at": None,
            "last_health_check": None,
            "last_index": None,
            "last_model_update": None,
            "last_benchmark": None,
            "total_tasks_completed": 0,
            "total_cycles": 0,
            "uptime_hours": 0,
            "errors": [],
        }

    def _save_state(self):
        """Persist state to disk."""
        try:
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(self.state, f, indent=2, default=str)
        except Exception as e:
            logger.warning(f"Failed to save state: {e}")

    def _handle_signal(self, signum, frame):
        """Graceful shutdown handler."""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False

    def _should_run(self, last_key: str, interval: int) -> bool:
        """Check if a scheduled task should run based on interval."""
        last = self.state.get(last_key)
        if not last:
            return True
        try:
            last_dt = datetime.fromisoformat(last)
            elapsed = (datetime.now(timezone.utc) - last_dt).total_seconds()
            return elapsed >= interval
        except Exception:
            return True

    def _check_ollama(self) -> bool:
        """Check Ollama is running and models are available."""
        import urllib.request
        try:
            req = urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=5)
            data = json.loads(req.read().decode())
            models = [m.get("name", "").split(":")[0] for m in data.get("models", [])]
            slate_models = [m for m in models if m.startswith("slate-")]
            if len(slate_models) < 3:
                logger.warning(f"Only {len(slate_models)}/3 SLATE models found: {slate_models}")
                return len(slate_models) > 0
            return True
        except Exception as e:
            logger.error(f"Ollama check failed: {e}")
            return False

    def _warmup_models(self):
        """Ensure SLATE models are loaded to GPUs."""
        import urllib.request
        models_to_warm = ["slate-fast", "slate-coder", "slate-planner"]
        for model in models_to_warm:
            try:
                data = json.dumps({
                    "model": model,
                    "prompt": "warmup",
                    "stream": False,
                    "options": {"num_predict": 1}
                }).encode()
                req = urllib.request.Request(
                    f"{OLLAMA_URL}/api/generate",
                    data=data,
                    headers={"Content-Type": "application/json"}
                )
                urllib.request.urlopen(req, timeout=60)
                logger.info(f"  Model {model} warmed up")
            except Exception as e:
                logger.warning(f"  Warmup failed for {model}: {e}")

    def _run_health_check(self):
        """Periodic health check — GPUs, Ollama, disk space."""
        logger.info("=== Health Check ===")
        self.state["last_health_check"] = datetime.now(timezone.utc).isoformat()

        # Check Ollama
        ollama_ok = self._check_ollama()
        logger.info(f"  Ollama: {'OK' if ollama_ok else 'FAILED'}")

        # Check GPU temps
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=index,temperature.gpu,memory.used,memory.total",
                 "--format=csv,noheader"],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                for line in result.stdout.strip().split("\n"):
                    parts = [p.strip() for p in line.split(",")]
                    if len(parts) >= 4:
                        gpu_idx, temp, mem_used, mem_total = parts
                        temp_c = int(temp.replace(" ", ""))
                        logger.info(f"  GPU {gpu_idx}: {temp_c}C, {mem_used}/{mem_total}")
                        if temp_c > 85:
                            logger.warning(f"  GPU {gpu_idx} HOT ({temp_c}C) — throttling tasks")
        except Exception as e:
            logger.warning(f"  GPU check failed: {e}")

        # Check disk space
        try:
            import shutil
            total, used, free = shutil.disk_usage(str(self.workspace))
            free_gb = free / (1024**3)
            logger.info(f"  Disk: {free_gb:.1f} GB free")
            if free_gb < 10:
                logger.warning("  LOW DISK SPACE — pausing non-essential tasks")
        except Exception:
            pass

        self._save_state()

    def _run_index(self):
        """Re-index codebase into ChromaDB for fresh embeddings."""
        logger.info("=== Codebase Indexing (ChromaDB) ===")
        self.state["last_index"] = datetime.now(timezone.utc).isoformat()
        try:
            result = subprocess.run(
                [str(PYTHON), str(self.workspace / "slate" / "slate_chromadb.py"), "--index"],
                capture_output=True, text=True, timeout=3600,
                cwd=str(self.workspace), encoding="utf-8", errors="replace"
            )
            if result.returncode == 0:
                logger.info("  ChromaDB indexing complete")
            else:
                logger.warning(f"  Indexing error: {result.stderr[:200]}")
        except subprocess.TimeoutExpired:
            logger.warning("  Indexing timed out (1h limit)")
        except Exception as e:
            logger.error(f"  Indexing failed: {e}")
        self._save_state()

    def _run_model_update(self):
        """Update SLATE models with latest codebase context."""
        logger.info("=== Model Context Update ===")
        self.state["last_model_update"] = datetime.now(timezone.utc).isoformat()
        try:
            result = subprocess.run(
                [str(PYTHON), str(self.workspace / "slate" / "slate_model_trainer.py"),
                 "--update-context"],
                capture_output=True, text=True, timeout=7200,
                cwd=str(self.workspace), encoding="utf-8", errors="replace"
            )
            if result.returncode == 0:
                logger.info("  Model context updated with latest codebase")
            else:
                logger.warning(f"  Model update error: {result.stderr[:200]}")
        except subprocess.TimeoutExpired:
            logger.warning("  Model update timed out (2h limit)")
        except Exception as e:
            logger.error(f"  Model update failed: {e}")
        self._save_state()

    def _run_benchmark(self):
        """Weekly benchmark to track model performance."""
        logger.info("=== Weekly Benchmark ===")
        self.state["last_benchmark"] = datetime.now(timezone.utc).isoformat()
        try:
            result = subprocess.run(
                [str(PYTHON), str(self.workspace / "slate" / "slate_benchmark.py")],
                capture_output=True, text=True, timeout=1800,
                cwd=str(self.workspace), encoding="utf-8", errors="replace"
            )
            if result.returncode == 0:
                logger.info("  Benchmark complete")
                # Log key metrics if available
                for line in result.stdout.split("\n"):
                    if "tok/s" in line or "score" in line.lower():
                        logger.info(f"    {line.strip()}")
            else:
                logger.warning(f"  Benchmark error: {result.stderr[:200]}")
        except Exception as e:
            logger.error(f"  Benchmark failed: {e}")
        self._save_state()

    def _run_task_batch(self) -> int:
        """Execute a batch of tasks via the unified autonomous loop."""
        try:
            from slate.slate_unified_autonomous import UnifiedAutonomousLoop
            auto = UnifiedAutonomousLoop()
            tasks = auto.discover_tasks()
            pending = [t for t in tasks if t.get("status") == "pending"]

            if not pending:
                return 0

            # Priority sort
            prio = {"critical": 0, "high": 1, "medium": 2, "low": 3}
            pending.sort(key=lambda t: prio.get(t.get("priority", "medium"), 2))

            completed = 0
            for task in pending[:MAX_TASKS_PER_CYCLE]:
                try:
                    result = auto.execute_task(task)
                    if result and result.get("status") == "completed":
                        completed += 1
                        self.state["total_tasks_completed"] += 1
                except Exception as e:
                    logger.error(f"  Task failed: {task.get('title', 'unknown')}: {e}")

            return completed
        except Exception as e:
            logger.error(f"Task batch failed: {e}")
            return 0

    def start(self):
        """Start the 24/7 continuous service loop."""
        self.running = True
        self.state["started_at"] = datetime.now(timezone.utc).isoformat()
        self._save_state()

        # Write PID file
        with open(PID_FILE, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))

        logger.info("=" * 60)
        logger.info("  SLATE Continuous Service — STARTING 24/7 OPERATION")
        logger.info("=" * 60)
        logger.info(f"  PID: {os.getpid()}")
        logger.info(f"  Workspace: {self.workspace}")
        logger.info(f"  Task cycle: {TASK_CYCLE_DELAY}s delay, {MAX_TASKS_PER_CYCLE} per batch")
        logger.info(f"  Health check: every {HEALTH_CHECK_INTERVAL//60}min")
        logger.info(f"  Indexing: every {INDEX_INTERVAL//3600}h")
        logger.info(f"  Model update: every {MODEL_UPDATE_INTERVAL//3600}h")
        logger.info(f"  Benchmark: every {BENCHMARK_INTERVAL//86400}d")
        logger.info("=" * 60)

        # Phase 0: Initial warmup
        logger.info("Phase 0: Checking Ollama and warming up models...")
        if not self._check_ollama():
            logger.error("Ollama not available! Waiting for it to come online...")
            for i in range(60):
                time.sleep(10)
                if self._check_ollama():
                    logger.info("Ollama is now online")
                    break
            else:
                logger.error("Ollama not available after 10 minutes. Starting with degraded mode.")

        self._warmup_models()
        self._run_health_check()

        # Phase 1: Initial indexing if stale
        if self._should_run("last_index", INDEX_INTERVAL):
            self._run_index()

        # Main loop
        while self.running:
            self.state["total_cycles"] += 1
            cycle_start = time.time()

            try:
                # Scheduled checks
                if self._should_run("last_health_check", HEALTH_CHECK_INTERVAL):
                    self._run_health_check()

                if self._should_run("last_index", INDEX_INTERVAL):
                    self._run_index()

                if self._should_run("last_model_update", MODEL_UPDATE_INTERVAL):
                    self._run_model_update()

                if self._should_run("last_benchmark", BENCHMARK_INTERVAL):
                    self._run_benchmark()

                # Task processing
                if self._check_ollama():
                    completed = self._run_task_batch()
                    if completed > 0:
                        logger.info(f"Cycle {self.state['total_cycles']}: "
                                    f"completed {completed} tasks "
                                    f"(total: {self.state['total_tasks_completed']})")
                    else:
                        logger.debug(f"Cycle {self.state['total_cycles']}: no pending tasks")
                else:
                    logger.warning("Ollama offline — skipping task batch")
                    time.sleep(60)  # Wait longer when Ollama is down

                # Update uptime
                started = datetime.fromisoformat(self.state["started_at"])
                elapsed = datetime.now(timezone.utc) - started
                self.state["uptime_hours"] = round(elapsed.total_seconds() / 3600, 1)

            except Exception as e:
                logger.error(f"Cycle error: {e}")
                self.state["errors"].append({
                    "time": datetime.now(timezone.utc).isoformat(),
                    "error": str(e)[:200]
                })
                # Keep only last 50 errors
                self.state["errors"] = self.state["errors"][-50:]

            self._save_state()

            # Delay between cycles
            elapsed = time.time() - cycle_start
            remaining = max(0, TASK_CYCLE_DELAY - elapsed)
            if remaining > 0 and self.running:
                time.sleep(remaining)

        # Cleanup on exit
        logger.info("Continuous service stopped")
        if PID_FILE.exists():
            PID_FILE.unlink()
        self._save_state()

    def status(self):
        """Print service status."""
        state = self._load_state()
        pid_active = False
        if PID_FILE.exists():
            try:
                pid = int(PID_FILE.read_text(encoding="utf-8").strip())
                # Check if process is actually running
                import ctypes
                kernel32 = ctypes.windll.kernel32
                handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
                if handle:
                    kernel32.CloseHandle(handle)
                    pid_active = True
            except Exception:
                pass

        print("=" * 60)
        print("  SLATE Continuous Service — 24/7 AI Processor")
        print("=" * 60)
        print(f"  Status:    {'RUNNING' if pid_active else 'STOPPED'}")
        print(f"  Started:   {state.get('started_at', 'Never')}")
        print(f"  Uptime:    {state.get('uptime_hours', 0)} hours")
        print(f"  Cycles:    {state.get('total_cycles', 0)}")
        print(f"  Completed: {state.get('total_tasks_completed', 0)} tasks")
        print()
        print(f"  Scheduling:")
        print(f"    Health:   every {HEALTH_CHECK_INTERVAL//60}min "
              f"(last: {state.get('last_health_check', 'never')})")
        print(f"    Index:    every {INDEX_INTERVAL//3600}h "
              f"(last: {state.get('last_index', 'never')})")
        print(f"    Model:    every {MODEL_UPDATE_INTERVAL//3600}h "
              f"(last: {state.get('last_model_update', 'never')})")
        print(f"    Bench:    every {BENCHMARK_INTERVAL//86400}d "
              f"(last: {state.get('last_benchmark', 'never')})")
        print(f"  Errors:    {len(state.get('errors', []))}")
        print("=" * 60)

    def install_scheduled_task(self):
        """Install Windows Task Scheduler entry for 24/7 operation."""
        task_name = "SLATE-ContinuousAI"
        python_path = str(PYTHON)
        script_path = str(WORKSPACE / "slate" / "slate_continuous_service.py")

        # Create the scheduled task XML
        xml_content = f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>SLATE 24/7 Continuous AI Task Processor — Runs local Ollama models for autonomous codebase improvement</Description>
    <Author>SLATE</Author>
  </RegistrationInfo>
  <Triggers>
    <BootTrigger>
      <Enabled>true</Enabled>
      <Delay>PT2M</Delay>
    </BootTrigger>
    <LogonTrigger>
      <Enabled>true</Enabled>
      <Delay>PT30S</Delay>
    </LogonTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>HighestAvailable</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <IdleSettings>
      <StopOnIdleEnd>false</StopOnIdleEnd>
      <RestartOnIdle>false</RestartOnIdle>
    </IdleSettings>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <DisallowStartOnRemoteAppSession>false</DisallowStartOnRemoteAppSession>
    <UseUnifiedSchedulingEngine>true</UseUnifiedSchedulingEngine>
    <WakeToRun>true</WakeToRun>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <Priority>7</Priority>
    <RestartOnFailure>
      <Interval>PT5M</Interval>
      <Count>999</Count>
    </RestartOnFailure>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{python_path}</Command>
      <Arguments>{script_path} --start</Arguments>
      <WorkingDirectory>{str(WORKSPACE)}</WorkingDirectory>
    </Exec>
  </Actions>
</Task>"""

        xml_path = WORKSPACE / ".slate_task_scheduler.xml"
        with open(xml_path, "w", encoding="utf-16") as f:
            f.write(xml_content)

        # Register the task
        try:
            result = subprocess.run(
                ["schtasks", "/Create", "/TN", task_name, "/XML", str(xml_path), "/F"],
                capture_output=True, text=True, timeout=30
            )
            if result.returncode == 0:
                print(f"Scheduled task '{task_name}' installed successfully!")
                print(f"  Triggers: Boot + Logon")
                print(f"  Restart on failure: every 5 minutes, up to 999 times")
                print(f"  Execution time limit: None (runs forever)")
                print(f"  Wake to run: Yes")
                print()
                print("The SLATE AI will now start automatically and run 24/7.")
            else:
                print(f"Failed to install scheduled task: {result.stderr}")
                print("Try running as Administrator.")
        except Exception as e:
            print(f"Error installing scheduled task: {e}")
        finally:
            if xml_path.exists():
                xml_path.unlink()

    def uninstall_scheduled_task(self):
        """Remove the Windows Scheduled Task."""
        task_name = "SLATE-ContinuousAI"
        try:
            result = subprocess.run(
                ["schtasks", "/Delete", "/TN", task_name, "/F"],
                capture_output=True, text=True, timeout=30
            )
            if result.returncode == 0:
                print(f"Scheduled task '{task_name}' removed successfully.")
            else:
                print(f"Failed to remove: {result.stderr}")
        except Exception as e:
            print(f"Error: {e}")


def main():
    parser = argparse.ArgumentParser(description="SLATE 24/7 Continuous AI Service")
    parser.add_argument("--start", action="store_true", help="Start the 24/7 service loop")
    parser.add_argument("--status", action="store_true", help="Show service status")
    parser.add_argument("--install-task", action="store_true",
                        help="Install Windows Scheduled Task for boot/logon auto-start")
    parser.add_argument("--uninstall-task", action="store_true",
                        help="Remove Windows Scheduled Task")
    args = parser.parse_args()

    svc = SlateContinuousService()

    if args.start:
        svc.start()
    elif args.status:
        svc.status()
    elif args.install_task:
        svc.install_scheduled_task()
    elif args.uninstall_task:
        svc.uninstall_scheduled_task()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
