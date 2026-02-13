#!/usr/bin/env python3
# Modified: 2026-02-13T14:30:00Z | Author: COPILOT | Change: Initial continuous benchmark daemon — keeps SLATE in constant benchmarking state
"""
SLATE Continuous Benchmark Daemon
====================================
Background daemon that keeps the system in a constant state of benchmarking.

This daemon runs lightweight benchmark probes at configurable intervals,
maintaining real-time performance scores that drive GPU/NPU/CPU task routing.
It detects regressions, thermal throttling, and capacity changes — feeding
the NPU runtime's TaskScorer and the unified_ai_backend's routing decisions.

Architecture:
    ┌────────────────────────────────────────────────────────┐
    │  Continuous Benchmark Daemon                           │
    │                                                        │
    │  Every 5 min (configurable):                           │
    │  ┌──────────────────┐                                  │
    │  │ Lightweight Probe │                                  │
    │  │  • CPU single-core ops/s                            │
    │  │  • GPU temperature + utilization                    │
    │  │  • Memory bandwidth sample                          │
    │  │  • Disk I/O latency                                 │
    │  │  • NPU inference latency                            │
    │  └──────────┬───────┘                                  │
    │             │                                          │
    │             ▼                                          │
    │  ┌──────────────────┐                                  │
    │  │ Scorecard Update  │                                  │
    │  │  • GPU score 0-100                                  │
    │  │  • CPU score 0-100                                  │
    │  │  • NPU score 0-100                                  │
    │  │  • Memory score 0-100                               │
    │  │  • Thermal headroom 0-100                           │
    │  │  • Overall score 0-100                              │
    │  └──────────┬───────┘                                  │
    │             │                                          │
    │             ▼                                          │
    │  ┌──────────────────┐                                  │
    │  │ Route to:         │                                  │
    │  │  • routing_scores.json (TaskScorer)                  │
    │  │  • scorecard_history.jsonl (trend)                   │
    │  │  • regression alerts                                │
    │  └──────────────────┘                                  │
    └────────────────────────────────────────────────────────┘

Usage:
    python slate/continuous_benchmark.py --start          # Start daemon
    python slate/continuous_benchmark.py --status         # Current scores
    python slate/continuous_benchmark.py --probe          # Run single probe
    python slate/continuous_benchmark.py --history        # Score history
    python slate/continuous_benchmark.py --regression     # Check for regressions
    python slate/continuous_benchmark.py --json           # JSON output
"""

import argparse
import json
import logging
import os
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add workspace root to path
WORKSPACE_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(WORKSPACE_ROOT))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

logger = logging.getLogger("slate.continuous_benchmark")

# ═══════════════════════════════════════════════════════════════════════════════
# Configuration
# ═══════════════════════════════════════════════════════════════════════════════

ANALYTICS_DIR = WORKSPACE_ROOT / ".slate_analytics"
SCORECARD_FILE = ANALYTICS_DIR / "benchmark_scorecard.json"
SCORECARD_HISTORY = ANALYTICS_DIR / "scorecard_history.jsonl"
ROUTING_SCORES_FILE = ANALYTICS_DIR / "routing_scores.json"
REGRESSION_LOG = ANALYTICS_DIR / "benchmark_regressions.jsonl"

# Default probe interval: 5 minutes
DEFAULT_INTERVAL_SECONDS = 300

# Regression thresholds — % drop that triggers an alert
REGRESSION_THRESHOLD_PCT = 15.0

# Baseline reference scores (from benchmark_suite --quick on reference system)
REFERENCE_BASELINES = {
    "cpu_score": 75.0,
    "gpu_score": 80.0,
    "npu_score": 50.0,  # Will be calibrated when NPU is available
    "memory_score": 70.0,
    "disk_score": 65.0,
    "thermal_headroom": 80.0,
    "overall": 80.3,  # Hardware Score from benchmark_suite
}


@dataclass
class BenchmarkScorecard:
    """
    Real-time system performance scorecard.

    Scores are 0-100 where higher is better.
    Updated by each lightweight probe.
    """
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    cpu_score: float = 0.0         # CPU single-core performance
    cpu_multi_score: float = 0.0   # CPU multi-core performance
    gpu_score: float = 0.0         # GPU inference readiness
    gpu_temp_c: float = 0.0        # GPU temperature (lower = better)
    gpu_util_pct: float = 0.0      # GPU utilization %
    gpu_vram_free_mb: float = 0.0  # Free VRAM in MB
    npu_score: float = 0.0         # NPU inference capability
    memory_score: float = 0.0      # RAM availability
    memory_free_gb: float = 0.0    # Free RAM in GB
    disk_score: float = 0.0        # Disk I/O performance
    thermal_headroom: float = 0.0  # How much thermal headroom (100 = cool, 0 = throttling)
    overall: float = 0.0           # Weighted average of all scores
    probe_duration_ms: float = 0.0 # How long the probe took

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RegressionAlert:
    """Performance regression detection."""
    timestamp: str
    metric: str
    current_value: float
    baseline_value: float
    drop_pct: float
    severity: str  # "warning" or "critical"
    message: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ═══════════════════════════════════════════════════════════════════════════════
# Lightweight Probes
# ═══════════════════════════════════════════════════════════════════════════════

class LightweightProbe:
    """
    Fast system probes that complete in <5 seconds total.

    These are designed to run frequently without impacting workloads.
    They sample, not stress-test.
    """

    def probe_cpu(self) -> Dict[str, float]:
        """Quick CPU performance sample (< 1s)."""
        # Single-core: integer operations
        start = time.time()
        total = 0
        iterations = 500_000
        for i in range(iterations):
            total += i * i
        single_elapsed = time.time() - start
        single_ops_per_sec = iterations / max(single_elapsed, 0.001)

        # Score: normalize against reference (25M ops/s = 100)
        score = min(100, (single_ops_per_sec / 25_000_000) * 100)

        return {
            "cpu_score": round(score, 1),
            "single_ops_per_sec": round(single_ops_per_sec, 0),
        }

    def probe_gpu(self) -> Dict[str, float]:
        """GPU status probe via nvidia-smi (< 1s)."""
        result = {
            "gpu_score": 0.0,
            "gpu_temp_c": 0.0,
            "gpu_util_pct": 0.0,
            "gpu_vram_free_mb": 0.0,
            "thermal_headroom": 100.0,
        }

        try:
            cmd = [
                "nvidia-smi",
                "--query-gpu=temperature.gpu,utilization.gpu,memory.free,memory.total",
                "--format=csv,noheader,nounits",
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if proc.returncode != 0:
                return result

            lines = proc.stdout.strip().splitlines()
            temps = []
            utils = []
            vram_free_total = 0
            vram_total = 0

            for line in lines:
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 4:
                    temps.append(float(parts[0]))
                    utils.append(float(parts[1]))
                    vram_free_total += float(parts[2])
                    vram_total += float(parts[3])

            if temps:
                avg_temp = sum(temps) / len(temps)
                avg_util = sum(utils) / len(utils)

                # GPU score: based on VRAM availability and temperature
                vram_pct_free = (vram_free_total / max(vram_total, 1)) * 100
                temp_penalty = max(0, (avg_temp - 70) * 2)  # Penalize above 70°C
                gpu_score = min(100, vram_pct_free - temp_penalty)

                # Thermal headroom: 100 at 40°C, 0 at 90°C
                thermal = max(0, min(100, ((90 - avg_temp) / 50) * 100))

                result.update({
                    "gpu_score": round(max(0, gpu_score), 1),
                    "gpu_temp_c": round(avg_temp, 1),
                    "gpu_util_pct": round(avg_util, 1),
                    "gpu_vram_free_mb": round(vram_free_total, 0),
                    "thermal_headroom": round(thermal, 1),
                })

        except Exception as e:
            logger.debug(f"GPU probe failed: {e}")

        return result

    def probe_memory(self) -> Dict[str, float]:
        """Memory availability probe (< 0.1s)."""
        result = {"memory_score": 50.0, "memory_free_gb": 0.0}

        try:
            if sys.platform == "win32":
                import ctypes
                class MEMORYSTATUSEX(ctypes.Structure):
                    _fields_ = [
                        ("dwLength", ctypes.c_ulong),
                        ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                    ]
                mem = MEMORYSTATUSEX()
                mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
                ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))

                free_gb = mem.ullAvailPhys / (1024 ** 3)
                total_gb = mem.ullTotalPhys / (1024 ** 3)
                pct_free = (free_gb / max(total_gb, 1)) * 100
                score = min(100, pct_free * 2)  # 50% free = 100 score

                result.update({
                    "memory_score": round(score, 1),
                    "memory_free_gb": round(free_gb, 1),
                })
        except Exception as e:
            logger.debug(f"Memory probe failed: {e}")

        return result

    def probe_disk(self) -> Dict[str, float]:
        """Disk I/O latency probe (< 0.5s)."""
        result = {"disk_score": 50.0}

        try:
            test_file = ANALYTICS_DIR / ".disk_probe_test"
            ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)

            # Write test
            data = b"SLATE_DISK_PROBE" * 1000  # 16KB
            start = time.time()
            for _ in range(10):
                with open(test_file, "wb") as f:
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
            write_elapsed = time.time() - start

            # Read test
            start = time.time()
            for _ in range(10):
                with open(test_file, "rb") as f:
                    _ = f.read()
            time.time() - start

            # Cleanup
            test_file.unlink(missing_ok=True)

            # Score: 10 writes of 16KB in <50ms = NVMe = 100
            write_ms = write_elapsed * 1000
            score = min(100, max(0, 100 - (write_ms - 50) * 2))

            result["disk_score"] = round(score, 1)

        except Exception as e:
            logger.debug(f"Disk probe failed: {e}")

        return result

    def probe_npu(self) -> Dict[str, float]:
        """NPU availability and latency probe."""
        result = {"npu_score": 0.0}

        try:
            from slate.npu_runtime import NPUInferenceEngine, NPUDetector
            detector = NPUDetector()
            status = detector.detect()

            if status.available:
                engine = NPUInferenceEngine(detector)
                # Quick classification benchmark (10 iterations)
                start = time.time()
                for i in range(10):
                    engine.classify(f"Test classification task #{i}")
                elapsed = (time.time() - start) * 1000
                avg_ms = elapsed / 10

                # Score: <1ms = 100, >10ms = 0
                score = max(0, min(100, 100 - (avg_ms * 10)))
                result["npu_score"] = round(score, 1)
        except ImportError:
            logger.debug("NPU runtime not available")
        except Exception as e:
            logger.debug(f"NPU probe failed: {e}")

        return result

    def run_full_probe(self) -> BenchmarkScorecard:
        """Run all probes and return a complete scorecard."""
        start = time.time()

        scorecard = BenchmarkScorecard()

        # Run probes
        cpu = self.probe_cpu()
        gpu = self.probe_gpu()
        mem = self.probe_memory()
        disk = self.probe_disk()
        npu = self.probe_npu()

        # Fill scorecard
        scorecard.cpu_score = cpu.get("cpu_score", 0)
        scorecard.gpu_score = gpu.get("gpu_score", 0)
        scorecard.gpu_temp_c = gpu.get("gpu_temp_c", 0)
        scorecard.gpu_util_pct = gpu.get("gpu_util_pct", 0)
        scorecard.gpu_vram_free_mb = gpu.get("gpu_vram_free_mb", 0)
        scorecard.npu_score = npu.get("npu_score", 0)
        scorecard.memory_score = mem.get("memory_score", 0)
        scorecard.memory_free_gb = mem.get("memory_free_gb", 0)
        scorecard.disk_score = disk.get("disk_score", 0)
        scorecard.thermal_headroom = gpu.get("thermal_headroom", 100)

        # Overall: weighted average
        weights = {
            "cpu": 0.15,
            "gpu": 0.35,
            "npu": 0.10,
            "memory": 0.15,
            "disk": 0.10,
            "thermal": 0.15,
        }
        scorecard.overall = round(
            scorecard.cpu_score * weights["cpu"]
            + scorecard.gpu_score * weights["gpu"]
            + scorecard.npu_score * weights["npu"]
            + scorecard.memory_score * weights["memory"]
            + scorecard.disk_score * weights["disk"]
            + scorecard.thermal_headroom * weights["thermal"],
            1,
        )

        scorecard.probe_duration_ms = round((time.time() - start) * 1000, 1)
        scorecard.timestamp = datetime.now(timezone.utc).isoformat()

        return scorecard


# ═══════════════════════════════════════════════════════════════════════════════
# Regression Detection
# ═══════════════════════════════════════════════════════════════════════════════

class RegressionDetector:
    """
    Detects performance regressions by comparing current scores
    against rolling baselines and reference values.
    """

    def __init__(self, baseline: Optional[Dict[str, float]] = None):
        self._baseline = baseline or self._load_baseline()

    def check(self, scorecard: BenchmarkScorecard) -> List[RegressionAlert]:
        """Check scorecard against baselines and return any regression alerts."""
        alerts = []
        metrics = {
            "cpu_score": scorecard.cpu_score,
            "gpu_score": scorecard.gpu_score,
            "npu_score": scorecard.npu_score,
            "memory_score": scorecard.memory_score,
            "disk_score": scorecard.disk_score,
            "thermal_headroom": scorecard.thermal_headroom,
            "overall": scorecard.overall,
        }

        for metric, current in metrics.items():
            baseline_val = self._baseline.get(metric, 0)
            if baseline_val <= 0:
                continue

            drop_pct = ((baseline_val - current) / baseline_val) * 100
            if drop_pct >= REGRESSION_THRESHOLD_PCT:
                severity = "critical" if drop_pct >= 30 else "warning"
                alert = RegressionAlert(
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    metric=metric,
                    current_value=round(current, 1),
                    baseline_value=round(baseline_val, 1),
                    drop_pct=round(drop_pct, 1),
                    severity=severity,
                    message=f"{metric} dropped {drop_pct:.1f}% "
                            f"({baseline_val:.1f} → {current:.1f})",
                )
                alerts.append(alert)

        return alerts

    def update_baseline(self, scorecard: BenchmarkScorecard):
        """Update rolling baseline with exponential moving average."""
        alpha = 0.1  # Slow adaptation — 10% weight to new values
        metrics = {
            "cpu_score": scorecard.cpu_score,
            "gpu_score": scorecard.gpu_score,
            "npu_score": scorecard.npu_score,
            "memory_score": scorecard.memory_score,
            "disk_score": scorecard.disk_score,
            "thermal_headroom": scorecard.thermal_headroom,
            "overall": scorecard.overall,
        }

        for metric, current in metrics.items():
            old = self._baseline.get(metric, current)
            self._baseline[metric] = round(old * (1 - alpha) + current * alpha, 2)

        self._baseline["last_updated"] = datetime.now(timezone.utc).isoformat()
        self._save_baseline()

    def _load_baseline(self) -> Dict[str, float]:
        """Load baseline from disk or use reference baselines."""
        baseline_file = ANALYTICS_DIR / "benchmark_baseline.json"
        if baseline_file.exists():
            try:
                return json.loads(baseline_file.read_text(encoding="utf-8"))
            except Exception:
                pass
        return dict(REFERENCE_BASELINES)

    def _save_baseline(self):
        """Save baseline to disk."""
        baseline_file = ANALYTICS_DIR / "benchmark_baseline.json"
        ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
        try:
            with open(baseline_file, "w", encoding="utf-8") as f:
                json.dump(self._baseline, f, indent=2)
        except Exception as e:
            logger.error(f"Baseline save failed: {e}")


# ═══════════════════════════════════════════════════════════════════════════════
# Continuous Benchmark Daemon
# ═══════════════════════════════════════════════════════════════════════════════

class ContinuousBenchmarkDaemon:
    """
    Background daemon that keeps the system in a constant state of benchmarking.

    Runs lightweight probes at configurable intervals and maintains:
    1. Real-time scorecard (for task routing)
    2. Score history (for trend analysis)
    3. Regression alerts (for degradation detection)
    4. Routing scores (for NPU/GPU/CPU dispatch)
    """

    def __init__(self, interval_seconds: int = DEFAULT_INTERVAL_SECONDS):
        self.interval = interval_seconds
        self._probe = LightweightProbe()
        self._detector = RegressionDetector()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._probe_count = 0
        self._start_time = time.time()
        self._current_scorecard: Optional[BenchmarkScorecard] = None
        self._alerts: List[RegressionAlert] = []

    def start(self):
        """Start the continuous benchmark daemon."""
        if self._running:
            logger.warning("Benchmark daemon already running")
            return

        self._running = True
        self._thread = threading.Thread(
            target=self._daemon_loop,
            name="continuous-benchmark",
            daemon=True,
        )
        self._thread.start()
        logger.info(f"Continuous benchmark daemon started (interval={self.interval}s)")

    def stop(self):
        """Stop the daemon."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=15)
        logger.info("Continuous benchmark daemon stopped")

    def run_probe(self) -> BenchmarkScorecard:
        """Run a single benchmark probe and update all scores."""
        scorecard = self._probe.run_full_probe()
        self._current_scorecard = scorecard
        self._probe_count += 1

        # Check for regressions
        alerts = self._detector.check(scorecard)
        if alerts:
            self._alerts.extend(alerts)
            self._log_regressions(alerts)
            for alert in alerts:
                logger.warning(f"Regression: {alert.message}")

        # Update rolling baseline
        self._detector.update_baseline(scorecard)

        # Save scorecard
        self._save_scorecard(scorecard)
        self._append_history(scorecard)

        # Update routing scores for TaskScorer
        self._update_routing_scores(scorecard)

        return scorecard

    def get_status(self) -> Dict[str, Any]:
        """Get daemon status and current scores."""
        return {
            "running": self._running,
            "probe_count": self._probe_count,
            "interval_seconds": self.interval,
            "uptime_seconds": round(time.time() - self._start_time, 1),
            "current_scorecard": self._current_scorecard.to_dict() if self._current_scorecard else None,
            "active_alerts": len(self._alerts),
            "recent_alerts": [a.to_dict() for a in self._alerts[-5:]],
        }

    def get_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get score history."""
        if not SCORECARD_HISTORY.exists():
            return []
        try:
            lines = SCORECARD_HISTORY.read_text(encoding="utf-8").strip().splitlines()
            entries = []
            for line in lines[-limit:]:
                try:
                    entries.append(json.loads(line))
                except Exception:
                    continue
            return entries
        except Exception:
            return []

    def _daemon_loop(self):
        """Main daemon loop."""
        logger.info("Benchmark daemon loop started")

        # Run first probe immediately
        self.run_probe()

        while self._running:
            time.sleep(self.interval)
            if not self._running:
                break
            try:
                self.run_probe()
            except Exception as e:
                logger.error(f"Probe failed: {e}")

    def _save_scorecard(self, scorecard: BenchmarkScorecard):
        """Save current scorecard to disk."""
        ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
        try:
            with open(SCORECARD_FILE, "w", encoding="utf-8") as f:
                json.dump(scorecard.to_dict(), f, indent=2)
        except Exception as e:
            logger.error(f"Scorecard save failed: {e}")

    def _append_history(self, scorecard: BenchmarkScorecard):
        """Append scorecard to history ledger."""
        try:
            with open(SCORECARD_HISTORY, "a", encoding="utf-8") as f:
                f.write(json.dumps(scorecard.to_dict(), separators=(",", ":")) + "\n")
        except Exception as e:
            logger.error(f"History append failed: {e}")

    def _update_routing_scores(self, scorecard: BenchmarkScorecard):
        """Update routing scores file consumed by NPU TaskScorer."""
        scores = {
            "npu_score": scorecard.npu_score,
            "gpu_score": scorecard.gpu_score,
            "cpu_score": scorecard.cpu_score,
            "gpu_temp_c": scorecard.gpu_temp_c,
            "gpu_util_pct": scorecard.gpu_util_pct,
            "gpu_vram_free_mb": scorecard.gpu_vram_free_mb,
            "memory_score": scorecard.memory_score,
            "memory_free_gb": scorecard.memory_free_gb,
            "disk_score": scorecard.disk_score,
            "thermal_headroom": scorecard.thermal_headroom,
            "overall": scorecard.overall,
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }
        try:
            with open(ROUTING_SCORES_FILE, "w", encoding="utf-8") as f:
                json.dump(scores, f, indent=2)
        except Exception as e:
            logger.error(f"Routing scores update failed: {e}")

    def _log_regressions(self, alerts: List[RegressionAlert]):
        """Log regression alerts to file."""
        try:
            with open(REGRESSION_LOG, "a", encoding="utf-8") as f:
                for alert in alerts:
                    f.write(json.dumps(alert.to_dict(), separators=(",", ":")) + "\n")
        except Exception as e:
            logger.error(f"Regression log failed: {e}")


# ═══════════════════════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    """CLI: slate benchmark-daemon [--start|--status|--probe|--history|--regression]"""
    parser = argparse.ArgumentParser(description="SLATE Continuous Benchmark Daemon")
    parser.add_argument("--start", action="store_true", help="Start daemon (foreground)")
    parser.add_argument("--status", action="store_true", help="Current scores")
    parser.add_argument("--probe", action="store_true", help="Run single probe")
    parser.add_argument("--history", action="store_true", help="Score history")
    parser.add_argument("--regression", action="store_true", help="Check for regressions")
    parser.add_argument("--interval", type=int, default=DEFAULT_INTERVAL_SECONDS,
                        help=f"Probe interval in seconds (default: {DEFAULT_INTERVAL_SECONDS})")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args()

    daemon = ContinuousBenchmarkDaemon(interval_seconds=args.interval)

    if args.probe:
        scorecard = daemon.run_probe()
        if args.json:
            print(json.dumps(scorecard.to_dict(), indent=2))
        else:
            _print_scorecard(scorecard)

    elif args.status:
        # Load last scorecard from disk
        if SCORECARD_FILE.exists():
            try:
                data = json.loads(SCORECARD_FILE.read_text(encoding="utf-8"))
                if args.json:
                    print(json.dumps(data, indent=2))
                else:
                    scorecard = BenchmarkScorecard(**{
                        k: v for k, v in data.items()
                        if k in BenchmarkScorecard.__dataclass_fields__
                    })
                    _print_scorecard(scorecard)
            except Exception as e:
                print(f"  Error reading scorecard: {e}")
        else:
            print("  No scorecard available. Run --probe first.")

    elif args.history:
        entries = daemon.get_history(20)
        if args.json:
            print(json.dumps(entries, indent=2))
        else:
            print(f"\n  📊 Benchmark Score History (last {len(entries)} probes)")
            print(f"  {'─' * 75}")
            print(f"  {'Timestamp':25s} {'CPU':>6s} {'GPU':>6s} {'NPU':>6s} {'MEM':>6s} {'THM':>6s} {'ALL':>6s}")
            print(f"  {'─' * 75}")
            for e in entries:
                ts = e.get("timestamp", "?")[:19]
                print(f"  {ts:25s} {e.get('cpu_score', 0):6.1f} "
                      f"{e.get('gpu_score', 0):6.1f} {e.get('npu_score', 0):6.1f} "
                      f"{e.get('memory_score', 0):6.1f} "
                      f"{e.get('thermal_headroom', 0):6.1f} "
                      f"{e.get('overall', 0):6.1f}")
            print()

    elif args.regression:
        # Run a probe and check for regressions
        scorecard = daemon.run_probe()
        detector = RegressionDetector()
        alerts = detector.check(scorecard)
        if args.json:
            print(json.dumps([a.to_dict() for a in alerts], indent=2))
        elif alerts:
            print(f"\n  ⚠️ Performance Regressions Detected ({len(alerts)})")
            print(f"  {'─' * 60}")
            for alert in alerts:
                icon = "🔴" if alert.severity == "critical" else "🟡"
                print(f"  {icon} {alert.metric}: {alert.baseline_value:.1f} → "
                      f"{alert.current_value:.1f} ({alert.drop_pct:.1f}% drop)")
        else:
            print(f"\n  ✅ No performance regressions detected")
            print(f"  Overall score: {scorecard.overall:.1f}/100")
        print()

    elif args.start:
        print(f"  Starting continuous benchmark daemon (interval={args.interval}s)")
        print(f"  Press Ctrl+C to stop.\n")
        daemon.start()
        try:
            while True:
                time.sleep(10)
                status = daemon.get_status()
                sc = status.get("current_scorecard", {})
                if sc:
                    sys.stdout.write(
                        f"\r  Probe #{status['probe_count']:3d} | "
                        f"CPU:{sc.get('cpu_score', 0):5.1f} "
                        f"GPU:{sc.get('gpu_score', 0):5.1f} "
                        f"NPU:{sc.get('npu_score', 0):5.1f} "
                        f"MEM:{sc.get('memory_score', 0):5.1f} "
                        f"THM:{sc.get('thermal_headroom', 0):5.1f} "
                        f"ALL:{sc.get('overall', 0):5.1f} "
                        f"| Alerts:{status.get('active_alerts', 0)}"
                    )
                    sys.stdout.flush()
        except KeyboardInterrupt:
            daemon.stop()
            print(f"\n  Daemon stopped. {daemon._probe_count} probes completed.")

    else:
        parser.print_help()


def _print_scorecard(scorecard: BenchmarkScorecard):
    """Pretty-print a benchmark scorecard."""
    def _bar(score: float) -> str:
        filled = int(score / 5)
        return "█" * filled + "░" * (20 - filled)

    print(f"\n  📊 SLATE Benchmark Scorecard")
    print(f"  {'─' * 55}")
    print(f"  Timestamp: {scorecard.timestamp[:19]}")
    print(f"  Probe Duration: {scorecard.probe_duration_ms:.0f}ms")
    print()
    print(f"  CPU          {_bar(scorecard.cpu_score)} {scorecard.cpu_score:5.1f}")
    print(f"  GPU          {_bar(scorecard.gpu_score)} {scorecard.gpu_score:5.1f}")
    print(f"  NPU          {_bar(scorecard.npu_score)} {scorecard.npu_score:5.1f}")
    print(f"  Memory       {_bar(scorecard.memory_score)} {scorecard.memory_score:5.1f}")
    print(f"  Disk         {_bar(scorecard.disk_score)} {scorecard.disk_score:5.1f}")
    print(f"  Thermal      {_bar(scorecard.thermal_headroom)} {scorecard.thermal_headroom:5.1f}")
    print(f"  {'─' * 55}")
    print(f"  Overall      {_bar(scorecard.overall)} {scorecard.overall:5.1f}")
    print()
    if scorecard.gpu_temp_c > 0:
        temp_icon = "🔥" if scorecard.gpu_temp_c > 80 else "✅"
        print(f"  {temp_icon} GPU Temp: {scorecard.gpu_temp_c:.0f}°C | "
              f"Util: {scorecard.gpu_util_pct:.0f}% | "
              f"VRAM Free: {scorecard.gpu_vram_free_mb:.0f}MB")
    if scorecard.memory_free_gb > 0:
        print(f"  💾 RAM Free: {scorecard.memory_free_gb:.1f}GB")
    print()


if __name__ == "__main__":
    main()
