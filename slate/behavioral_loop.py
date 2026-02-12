#!/usr/bin/env python3
"""
SLATE Behavioral Loop Engine
==============================
# Modified: 2026-02-11T23:00:00Z | Author: COPILOT | Change: Create behavioral loop — autonomous stability missions with heartbeat + benchmarking

Autonomous behavioral loop that continuously executes stability missions.
When idle, it discovers work. When frozen, the VS Code heartbeat monitor
triggers it to continue. Fully integrated with the SLATE benchmark system.

Architecture:
    ┌─────────────────────────────────────────────────────────────┐
    │  VS Code Extension (HeartbeatMonitor)                       │
    │    │ reads .slate_heartbeat.json every 30s                  │
    │    │ if 30min silence → triggers continuation               │
    │    │ if loop PID dead → fault recovery                      │
    │    ▼                                                        │
    │  .slate_heartbeat.json ◄──── behavioral_loop.py writes      │
    │                          pulses every mission               │
    │                                                             │
    │  .slate_behavioral_metrics.json ◄── mission results         │
    │                          └──── benchmark_suite.py reads     │
    └─────────────────────────────────────────────────────────────┘

Usage:
    python slate/behavioral_loop.py --start                    # Start loop
    python slate/behavioral_loop.py --start --max-missions 100 # With limit
    python slate/behavioral_loop.py --status                   # Show status
    python slate/behavioral_loop.py --stop                     # Stop loop
    python slate/behavioral_loop.py --metrics                  # Show metrics
    python slate/behavioral_loop.py --benchmark                # Run benchmark mode
    python slate/behavioral_loop.py --single                   # Execute one mission
"""

import argparse
import json
import logging
import os
import random
import signal
import subprocess
import sys
import time
import traceback
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

# Modified: 2026-02-11T23:00:00Z | Author: COPILOT | Change: workspace setup
WORKSPACE_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# ─── File Paths ─────────────────────────────────────────────────────────────
HEARTBEAT_FILE = WORKSPACE_ROOT / ".slate_heartbeat.json"
METRICS_FILE = WORKSPACE_ROOT / ".slate_behavioral_metrics.json"
PID_FILE = WORKSPACE_ROOT / ".slate_behavioral_loop.pid"
STATE_FILE = WORKSPACE_ROOT / ".slate_behavioral_state.json"
ANALYTICS_DIR = WORKSPACE_ROOT / ".slate_analytics"
BENCHMARK_RESULTS_FILE = ANALYTICS_DIR / "behavioral_benchmark.json"
LOG_DIR = WORKSPACE_ROOT / "slate_logs" / "behavioral_loop"

# ─── Constants ──────────────────────────────────────────────────────────────
PULSE_INTERVAL_SEC = 30         # Write heartbeat pulse every 30s
MISSION_COOLDOWN_SEC = 5        # Wait between missions
STALE_THRESHOLD_SEC = 4 * 3600  # 4 hours = stale
MAX_MISSION_DURATION_SEC = 600  # 10 min max per mission
BENCHMARK_MISSIONS = 20         # Number of missions in benchmark mode


# ─── Data Classes ───────────────────────────────────────────────────────────

@dataclass
class MissionResult:
    """Result of a single behavioral mission."""
    mission: str = ""
    category: str = ""
    start_time: str = ""
    end_time: str = ""
    duration_ms: float = 0.0
    success: bool = False
    error: Optional[str] = None
    tool_calls: int = 0
    output_lines: int = 0
    command: str = ""


@dataclass
class LoopState:
    """Persistent state of the behavioral loop."""
    status: str = "stopped"
    pid: Optional[int] = None
    started_at: Optional[str] = None
    stopped_at: Optional[str] = None
    missions_attempted: int = 0
    missions_completed: int = 0
    missions_failed: int = 0
    freezes_recovered: int = 0
    faults_recovered: int = 0
    current_mission: str = ""
    last_mission_time: Optional[str] = None
    total_runtime_sec: float = 0.0
    avg_mission_ms: float = 0.0
    mission_durations: list = field(default_factory=list)


@dataclass
class BenchmarkResult:
    """Benchmark result for behavioral loop performance."""
    timestamp: str = ""
    total_missions: int = 0
    successful_missions: int = 0
    failed_missions: int = 0
    total_duration_sec: float = 0.0
    avg_mission_ms: float = 0.0
    min_mission_ms: float = 0.0
    max_mission_ms: float = 0.0
    p50_mission_ms: float = 0.0
    p95_mission_ms: float = 0.0
    p99_mission_ms: float = 0.0
    success_rate: float = 0.0
    missions_per_minute: float = 0.0
    freeze_recoveries: int = 0
    fault_recoveries: int = 0
    uptime_pct: float = 0.0


# ─── Stability Missions ────────────────────────────────────────────────────

MISSIONS = [
    # ─── Category: stability ──────────────────────────────────────
    {
        "name": "System Health Check",
        "category": "stability",
        "weight": 20,
        "command": "slate/slate_status.py --quick",
        "validation": "healthy",
    },
    {
        "name": "Runtime Integration Verification",
        "category": "stability",
        "weight": 18,
        "command": "slate/slate_runtime.py --check-all",
        "validation": "pass",
    },
    {
        "name": "Workflow Stale Task Cleanup",
        "category": "stability",
        "weight": 16,
        "command": "slate/slate_workflow_manager.py --cleanup",
        "validation": "cleanup",
    },
    # ─── Category: execution ──────────────────────────────────────
    {
        "name": "Workflow Status Report",
        "category": "execution",
        "weight": 15,
        "command": "slate/slate_workflow_manager.py --status",
        "validation": None,
    },
    {
        "name": "Workflow Enforcement",
        "category": "execution",
        "weight": 14,
        "command": "slate/slate_workflow_manager.py --enforce",
        "validation": None,
    },
    {
        "name": "Task Discovery",
        "category": "execution",
        "weight": 13,
        "command": "slate/slate_unified_autonomous.py --discover",
        "validation": None,
    },
    # ─── Category: infrastructure ─────────────────────────────────
    {
        "name": "GPU Status Check",
        "category": "infrastructure",
        "weight": 12,
        "command": "slate/slate_hardware_optimizer.py",
        "validation": "GPU",
    },
    {
        "name": "K8s Cluster Health",
        "category": "infrastructure",
        "weight": 11,
        "command": "slate/slate_k8s_deploy.py --health",
        "validation": None,
    },
    {
        "name": "Orchestrator Status",
        "category": "infrastructure",
        "weight": 10,
        "command": "slate/slate_orchestrator.py status",
        "validation": None,
    },
    # ─── Category: security ───────────────────────────────────────
    {
        "name": "Quality Gate Check",
        "category": "security",
        "weight": 9,
        "command": "slate/slate_quality_gate.py",
        "validation": None,
    },
    # ─── Category: alignment ──────────────────────────────────────
    {
        "name": "Alignment Score",
        "category": "alignment",
        "weight": 8,
        "command": "slate/slate_alignment.py --score",
        "validation": None,
    },
    {
        "name": "Analytics Summary",
        "category": "alignment",
        "weight": 7,
        "command": "slate/slate_analytics.py --summary",
        "validation": None,
    },
    # ─── Category: cicd ───────────────────────────────────────────
    {
        "name": "Runner Status",
        "category": "cicd",
        "weight": 6,
        "command": "slate/slate_runner_manager.py --status",
        "validation": None,
    },
    {
        "name": "Copilot Runner Status",
        "category": "cicd",
        "weight": 5,
        "command": "slate/copilot_slate_runner.py --status",
        "validation": None,
    },
]


# ─── Behavioral Loop Engine ────────────────────────────────────────────────

class BehavioralLoop:
    """
    Autonomous behavioral loop that runs stability missions continuously.
    Writes heartbeat pulses so the VS Code monitor can detect freezes.
    Records metrics for the benchmark system.
    """

    # Modified: 2026-02-11T23:00:00Z | Author: COPILOT | Change: Initial implementation
    def __init__(self):
        self.workspace = WORKSPACE_ROOT
        self.python = self._find_python()
        self.state = self._load_state()
        self._running = True
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)

    def _find_python(self) -> str:
        """Find the venv Python executable."""
        venv_python = self.workspace / ".venv" / "Scripts" / "python.exe"
        if venv_python.exists():
            return str(venv_python)
        venv_python_unix = self.workspace / ".venv" / "bin" / "python"
        if venv_python_unix.exists():
            return str(venv_python_unix)
        return sys.executable

    # ─── State Management ────────────────────────────────────────────

    def _load_state(self) -> LoopState:
        """Load loop state from disk."""
        if STATE_FILE.exists():
            try:
                data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
                state = LoopState()
                for k, v in data.items():
                    if hasattr(state, k):
                        setattr(state, k, v)
                return state
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)
        return LoopState()

    def _save_state(self):
        """Save loop state to disk."""
        try:
            STATE_FILE.write_text(
                json.dumps(asdict(self.state), indent=2, default=str),
                encoding="utf-8",
            )
        except Exception:
            logging.debug("Suppressed state save exception", exc_info=True)

    # ─── Heartbeat ───────────────────────────────────────────────────

    def _write_heartbeat(self, mission: str = ""):
        """Write heartbeat pulse for the VS Code monitor."""
        now = datetime.now(timezone.utc).isoformat()
        heartbeat = {
            "lastPulse": now,
            "loopActive": self._running,
            "currentMission": mission,
            "missionsCompleted": self.state.missions_completed,
            "loopPid": os.getpid(),
            "armed": True,
            "sessionStart": self.state.started_at or now,
            "freezesDetected": self.state.freezes_recovered,
            "faultsDetected": self.state.faults_recovered,
            "lastActivity": now,
            "lastTriggerReason": "",
        }
        try:
            # Merge with existing heartbeat (preserve VS Code-written fields)
            if HEARTBEAT_FILE.exists():
                existing = json.loads(HEARTBEAT_FILE.read_text(encoding="utf-8"))
                existing.update(heartbeat)
                heartbeat = existing
            HEARTBEAT_FILE.write_text(
                json.dumps(heartbeat, indent=2), encoding="utf-8"
            )
        except Exception:
            logging.debug("Suppressed heartbeat write exception", exc_info=True)

    # ─── Mission Execution ───────────────────────────────────────────

    def _select_mission(self) -> dict:
        """Select a mission using weighted random selection."""
        total_weight = sum(m["weight"] for m in MISSIONS)
        rand = random.random() * total_weight
        for mission in MISSIONS:
            rand -= mission["weight"]
            if rand <= 0:
                return mission
        return MISSIONS[0]

    def _execute_mission(self, mission: dict) -> MissionResult:
        """Execute a single stability mission."""
        result = MissionResult(
            mission=mission["name"],
            category=mission["category"],
            start_time=datetime.now(timezone.utc).isoformat(),
            command=mission["command"],
        )

        self.state.current_mission = mission["name"]
        self._save_state()
        self._write_heartbeat(mission["name"])
        self._log(f"Mission: {mission['name']} [{mission['category']}]")

        try:
            cmd = [self.python] + mission["command"].split()
            start = time.monotonic()
            proc = subprocess.run(
                cmd,
                cwd=str(self.workspace),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=MAX_MISSION_DURATION_SEC,
            )
            elapsed = time.monotonic() - start
            result.duration_ms = elapsed * 1000
            result.end_time = datetime.now(timezone.utc).isoformat()
            result.output_lines = len((proc.stdout or "").splitlines())

            # Validate output
            if proc.returncode == 0:
                result.success = True
                if mission.get("validation"):
                    # Check for expected string in output
                    if mission["validation"].lower() not in (proc.stdout or "").lower():
                        result.success = False
                        result.error = f"Validation '{mission['validation']}' not found in output"
            else:
                result.success = False
                result.error = (proc.stderr or "")[:500]

        except subprocess.TimeoutExpired:
            result.success = False
            result.error = f"Timeout after {MAX_MISSION_DURATION_SEC}s"
            result.duration_ms = MAX_MISSION_DURATION_SEC * 1000
            result.end_time = datetime.now(timezone.utc).isoformat()
        except Exception as e:
            result.success = False
            result.error = str(e)[:500]
            result.end_time = datetime.now(timezone.utc).isoformat()

        return result

    def _record_result(self, result: MissionResult):
        """Record mission result to metrics file."""
        try:
            data: dict[str, Any] = {"missionResults": []}
            if METRICS_FILE.exists():
                data = json.loads(METRICS_FILE.read_text(encoding="utf-8"))

            entry = {
                "mission": result.mission,
                "category": result.category,
                "startTime": result.start_time,
                "endTime": result.end_time,
                "durationMs": result.duration_ms,
                "success": result.success,
                "error": result.error,
                "toolCalls": result.tool_calls,
            }
            data["missionResults"].append(entry)

            # Keep last 500
            if len(data["missionResults"]) > 500:
                data["missionResults"] = data["missionResults"][-500:]

            METRICS_FILE.write_text(
                json.dumps(data, indent=2, default=str), encoding="utf-8"
            )
        except Exception:
            logging.debug("Suppressed metrics write exception", exc_info=True)

    # ─── Main Loop ───────────────────────────────────────────────────

    def start(self, max_missions: int = 0):
        """Start the behavioral loop."""
        self.state.status = "running"
        self.state.pid = os.getpid()
        self.state.started_at = datetime.now(timezone.utc).isoformat()
        self.state.stopped_at = None
        self._save_state()

        # Write PID file
        PID_FILE.write_text(str(os.getpid()), encoding="utf-8")

        # Signal handlers
        def _shutdown(sig, frame):
            self._log("Shutdown signal received")
            self._running = False

        signal.signal(signal.SIGINT, _shutdown)
        signal.signal(signal.SIGTERM, _shutdown)

        self._log(f"Behavioral loop started (PID={os.getpid()}, max={max_missions or 'unlimited'})")
        self._write_heartbeat("initializing")

        loop_start = time.monotonic()
        missions_run = 0

        while self._running:
            if max_missions > 0 and missions_run >= max_missions:
                self._log(f"Mission limit reached ({max_missions})")
                break

            # Select and execute mission
            mission = self._select_mission()
            result = self._execute_mission(mission)

            # Update state
            missions_run += 1
            self.state.missions_attempted += 1
            if result.success:
                self.state.missions_completed += 1
                self._log(f"  ✓ {result.mission} ({result.duration_ms:.0f}ms)")
            else:
                self.state.missions_failed += 1
                self._log(f"  ✗ {result.mission}: {result.error or 'unknown error'}")

            # Track durations (keep last 100)
            self.state.mission_durations.append(result.duration_ms)
            if len(self.state.mission_durations) > 100:
                self.state.mission_durations = self.state.mission_durations[-100:]

            # Update averages
            if self.state.mission_durations:
                self.state.avg_mission_ms = (
                    sum(self.state.mission_durations) / len(self.state.mission_durations)
                )

            self.state.last_mission_time = datetime.now(timezone.utc).isoformat()
            self.state.total_runtime_sec = time.monotonic() - loop_start
            self._save_state()

            # Record metrics
            self._record_result(result)

            # Write heartbeat after each mission
            self._write_heartbeat("")

            # Cooldown between missions
            if self._running:
                time.sleep(MISSION_COOLDOWN_SEC)

        # Shutdown
        self.state.status = "stopped"
        self.state.stopped_at = datetime.now(timezone.utc).isoformat()
        self.state.total_runtime_sec = time.monotonic() - loop_start
        self._save_state()
        self._write_heartbeat("")

        if PID_FILE.exists():
            PID_FILE.unlink(missing_ok=True)

        self._log(
            f"Behavioral loop stopped — "
            f"{self.state.missions_completed}/{self.state.missions_attempted} succeeded, "
            f"{self.state.total_runtime_sec:.1f}s runtime"
        )

    def single(self):
        """Execute a single mission and exit."""
        mission = self._select_mission()
        self._write_heartbeat(mission["name"])
        result = self._execute_mission(mission)
        self._record_result(result)
        self._write_heartbeat("")

        status = "✓" if result.success else "✗"
        print(f"{status} {result.mission} [{result.category}] — {result.duration_ms:.0f}ms")
        if result.error:
            print(f"  Error: {result.error}")

    def stop(self):
        """Stop the running loop."""
        if PID_FILE.exists():
            try:
                pid = int(PID_FILE.read_text(encoding="utf-8").strip())
                if sys.platform == "win32":
                    subprocess.run(
                        ["taskkill", "/PID", str(pid), "/F"],
                        capture_output=True, timeout=10,
                    )
                else:
                    os.kill(pid, signal.SIGTERM)
                print(f"Sent stop signal to PID {pid}")
            except (ValueError, ProcessLookupError, OSError) as e:
                print(f"Could not stop PID: {e}")
            finally:
                PID_FILE.unlink(missing_ok=True)

        self.state.status = "stopped"
        self.state.stopped_at = datetime.now(timezone.utc).isoformat()
        self._save_state()
        print("Behavioral loop stopped")

    # ─── Benchmark Mode ──────────────────────────────────────────────

    def benchmark(self, num_missions: int = BENCHMARK_MISSIONS) -> BenchmarkResult:
        """Run benchmark: execute N missions and report performance metrics."""
        self._log(f"Benchmark mode: running {num_missions} missions")
        print(f"\n{'='*60}")
        print(f"  SLATE Behavioral Loop Benchmark")
        print(f"  Missions: {num_missions}")
        print(f"{'='*60}\n")

        results: list[MissionResult] = []
        start_time = time.monotonic()

        for i in range(num_missions):
            mission = self._select_mission()
            print(f"  [{i+1}/{num_missions}] {mission['name']}...", end=" ", flush=True)

            result = self._execute_mission(mission)
            results.append(result)
            self._record_result(result)

            status = "✓" if result.success else "✗"
            print(f"{status} ({result.duration_ms:.0f}ms)")

            if i < num_missions - 1:
                time.sleep(1)  # Short cooldown in benchmark mode

        total_duration = time.monotonic() - start_time
        durations = [r.duration_ms for r in results]
        successful = [r for r in results if r.success]
        failed = [r for r in results if not r.success]

        # Percentiles
        sorted_d = sorted(durations)
        p50 = sorted_d[len(sorted_d) // 2] if sorted_d else 0
        p95 = sorted_d[int(len(sorted_d) * 0.95)] if sorted_d else 0
        p99 = sorted_d[int(len(sorted_d) * 0.99)] if sorted_d else 0

        bench = BenchmarkResult(
            timestamp=datetime.now(timezone.utc).isoformat(),
            total_missions=num_missions,
            successful_missions=len(successful),
            failed_missions=len(failed),
            total_duration_sec=total_duration,
            avg_mission_ms=sum(durations) / len(durations) if durations else 0,
            min_mission_ms=min(durations) if durations else 0,
            max_mission_ms=max(durations) if durations else 0,
            p50_mission_ms=p50,
            p95_mission_ms=p95,
            p99_mission_ms=p99,
            success_rate=len(successful) / num_missions * 100 if num_missions else 0,
            missions_per_minute=num_missions / (total_duration / 60) if total_duration > 0 else 0,
            freeze_recoveries=0,
            fault_recoveries=0,
            uptime_pct=100.0,
        )

        # Save benchmark result
        try:
            ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
            bench_data = asdict(bench)
            bench_data["mission_details"] = [
                {
                    "mission": r.mission,
                    "category": r.category,
                    "duration_ms": r.duration_ms,
                    "success": r.success,
                    "error": r.error,
                }
                for r in results
            ]
            BENCHMARK_RESULTS_FILE.write_text(
                json.dumps(bench_data, indent=2, default=str), encoding="utf-8"
            )
        except Exception as e:
            self._log(f"Failed to save benchmark: {e}")

        # Print results
        print(f"\n{'='*60}")
        print(f"  Benchmark Results")
        print(f"{'='*60}")
        print(f"  Total:       {num_missions} missions in {total_duration:.1f}s")
        print(f"  Success:     {len(successful)}/{num_missions} ({bench.success_rate:.1f}%)")
        print(f"  Failed:      {len(failed)}")
        print(f"  Throughput:  {bench.missions_per_minute:.1f} missions/min")
        print(f"  Avg:         {bench.avg_mission_ms:.0f}ms")
        print(f"  Min:         {bench.min_mission_ms:.0f}ms")
        print(f"  Max:         {bench.max_mission_ms:.0f}ms")
        print(f"  P50:         {bench.p50_mission_ms:.0f}ms")
        print(f"  P95:         {bench.p95_mission_ms:.0f}ms")
        print(f"  P99:         {bench.p99_mission_ms:.0f}ms")

        # Category breakdown
        categories: dict[str, list[MissionResult]] = {}
        for r in results:
            categories.setdefault(r.category, []).append(r)

        print(f"\n  ─── By Category ─────────────────────────────")
        for cat, cat_results in sorted(categories.items()):
            cat_ok = sum(1 for r in cat_results if r.success)
            cat_avg = sum(r.duration_ms for r in cat_results) / len(cat_results)
            print(f"  {cat:20} {cat_ok}/{len(cat_results)} ok  avg={cat_avg:.0f}ms")

        print(f"\n  Results: {BENCHMARK_RESULTS_FILE}")
        print(f"{'='*60}\n")

        return bench

    # ─── Status ──────────────────────────────────────────────────────

    def get_status(self) -> dict:
        """Get current loop status."""
        is_alive = False
        if PID_FILE.exists():
            try:
                pid = int(PID_FILE.read_text(encoding="utf-8").strip())
                if sys.platform == "win32":
                    r = subprocess.run(
                        ["tasklist", "/FI", f"PID eq {pid}"],
                        capture_output=True, text=True, timeout=5,
                    )
                    is_alive = str(pid) in r.stdout
                else:
                    os.kill(pid, 0)
                    is_alive = True
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)

        return {
            "status": "running" if is_alive else self.state.status,
            "pid": self.state.pid,
            "process_alive": is_alive,
            "started_at": self.state.started_at,
            "stopped_at": self.state.stopped_at,
            "missions_attempted": self.state.missions_attempted,
            "missions_completed": self.state.missions_completed,
            "missions_failed": self.state.missions_failed,
            "success_rate": (
                f"{self.state.missions_completed / self.state.missions_attempted * 100:.1f}%"
                if self.state.missions_attempted > 0 else "N/A"
            ),
            "avg_mission_ms": f"{self.state.avg_mission_ms:.0f}ms",
            "total_runtime_sec": f"{self.state.total_runtime_sec:.1f}s",
            "current_mission": self.state.current_mission,
            "last_mission_time": self.state.last_mission_time,
            "freezes_recovered": self.state.freezes_recovered,
            "faults_recovered": self.state.faults_recovered,
        }

    def print_status(self):
        """Print human-readable status."""
        s = self.get_status()
        running = s["status"] == "running" and s.get("process_alive", False)
        print("=" * 60)
        print("  SLATE Behavioral Loop")
        print("=" * 60)
        print(f"\n  Status:        {'RUNNING' if running else 'STOPPED'}")
        print(f"  PID:           {s.get('pid', 'N/A')}")
        print(f"  Started:       {s.get('started_at', 'Never')}")
        print(f"  Runtime:       {s.get('total_runtime_sec', '0s')}")
        print(f"\n  ─── Missions ─────────────────────────────────")
        print(f"  Attempted:     {s['missions_attempted']}")
        print(f"  Completed:     {s['missions_completed']}")
        print(f"  Failed:        {s['missions_failed']}")
        print(f"  Success Rate:  {s['success_rate']}")
        print(f"  Avg Duration:  {s['avg_mission_ms']}")
        print(f"  Current:       {s['current_mission'] or 'None'}")
        print(f"\n  ─── Recovery ─────────────────────────────────")
        print(f"  Freezes:       {s['freezes_recovered']}")
        print(f"  Faults:        {s['faults_recovered']}")
        print("\n" + "=" * 60)

    def print_metrics(self):
        """Print behavioral metrics from the metrics file."""
        if not METRICS_FILE.exists():
            print("No metrics recorded yet.")
            return

        data = json.loads(METRICS_FILE.read_text(encoding="utf-8"))
        results = data.get("missionResults", [])

        if not results:
            print("No mission results recorded.")
            return

        durations = [r["durationMs"] for r in results]
        successful = [r for r in results if r.get("success")]
        failed = [r for r in results if not r.get("success")]

        print("=" * 60)
        print("  SLATE Behavioral Metrics")
        print("=" * 60)
        print(f"\n  Total Missions:  {len(results)}")
        print(f"  Successful:      {len(successful)}")
        print(f"  Failed:          {len(failed)}")
        print(f"  Success Rate:    {len(successful)/len(results)*100:.1f}%")
        print(f"  Avg Duration:    {sum(durations)/len(durations):.0f}ms")
        print(f"  Min Duration:    {min(durations):.0f}ms")
        print(f"  Max Duration:    {max(durations):.0f}ms")

        # Category breakdown
        categories: dict[str, list] = {}
        for r in results:
            categories.setdefault(r.get("category", "unknown"), []).append(r)

        print(f"\n  ─── By Category ─────────────────────────────")
        for cat, cat_results in sorted(categories.items()):
            cat_ok = sum(1 for r in cat_results if r.get("success"))
            cat_durations = [r["durationMs"] for r in cat_results]
            cat_avg = sum(cat_durations) / len(cat_durations)
            print(f"  {cat:20} {cat_ok}/{len(cat_results)} ok  avg={cat_avg:.0f}ms")

        if failed:
            print(f"\n  ─── Recent Failures ─────────────────────────")
            for r in failed[-5:]:
                print(f"  {r.get('mission', '?'):30} {r.get('error', '?')[:50]}")

        print("\n" + "=" * 60)

    # ─── Logging ─────────────────────────────────────────────────────

    def _log(self, msg: str, level: str = "INFO"):
        """Log a message."""
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        line = f"[{ts}] [{level}] {msg}"
        print(line)
        try:
            log_file = LOG_DIR / f"behavioral_{datetime.now().strftime('%Y%m%d')}.log"
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass


# ─── CLI Entry Point ────────────────────────────────────────────────────────

def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="SLATE Behavioral Loop — autonomous stability missions"
    )
    parser.add_argument("--start", action="store_true", help="Start the behavioral loop")
    parser.add_argument("--stop", action="store_true", help="Stop the behavioral loop")
    parser.add_argument("--status", action="store_true", help="Show loop status")
    parser.add_argument("--metrics", action="store_true", help="Show behavioral metrics")
    parser.add_argument("--benchmark", action="store_true", help="Run benchmark mode")
    parser.add_argument("--single", action="store_true", help="Execute a single mission")
    parser.add_argument("--max-missions", type=int, default=0, help="Max missions (0=unlimited)")
    parser.add_argument("--benchmark-count", type=int, default=BENCHMARK_MISSIONS,
                        help="Number of missions for benchmark")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args()

    loop = BehavioralLoop()

    if args.start:
        loop.start(max_missions=args.max_missions)
    elif args.stop:
        loop.stop()
    elif args.benchmark:
        loop.benchmark(num_missions=args.benchmark_count)
    elif args.single:
        loop.single()
    elif args.metrics:
        if args.json:
            if METRICS_FILE.exists():
                print(METRICS_FILE.read_text(encoding="utf-8"))
            else:
                print("{}")
        else:
            loop.print_metrics()
    elif args.json:
        print(json.dumps(loop.get_status(), indent=2, default=str))
    else:
        loop.print_status()


if __name__ == "__main__":
    main()
