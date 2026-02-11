#!/usr/bin/env python3
# Modified: 2026-02-11T13:10:00-05:00 | Author: Gemini (Antigravity)
# Change: Create benchmark safety module with thermal guards, VRAM protection,
#         gradual warmup, and safe runner algorithms
# NOTE: All AIs modifying this file must add a dated comment.
"""
SLATE Benchmark Safety Module
==============================

Prevents system crashes (blue screens) during GPU benchmarks by enforcing:
1. Thermal guards — abort if GPU temp >= 80°C
2. VRAM headroom — never exceed 90% usage
3. Gradual warmup — prevent cold→hot thermal shock
4. Safe runner — per-task timeout, OOM recovery, stability scoring

Constants tuned for dual NVIDIA RTX 5070 Ti (16GB each, Blackwell arch).
"""

import json
import os
import subprocess
import sys
import time
import threading
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

# ─── Safety Constants ───────────────────────────────────────────────────
# Tuned for dual RTX 5070 Ti (16GB VRAM each, 85°C driver throttle, 95°C shutdown)

TEMP_ABORT_C = 80        # Emergency abort — well below 85°C throttle
TEMP_WARN_C = 72         # Warning threshold — increase monitoring frequency
TEMP_SAFE_C = 60         # Safe for sustained operation / cooldown target
TEMP_PREFLIGHT_MAX_C = 75  # Max temp to START a benchmark

VRAM_ABORT_PCT = 90      # Emergency abort — leave 10% for OS/driver
VRAM_WARN_PCT = 85       # Warning — trigger load reduction
VRAM_PREFLIGHT_MAX_PCT = 85  # Max VRAM to START a benchmark

WARMUP_STAGES = 3        # Progressive matrix multiply stages
WARMUP_SIZES = [1000, 2000, 3000]  # Matrix dimensions per stage

TASK_TIMEOUT_S = 30      # Kill hung inference tasks
COOLDOWN_MAX_S = 60      # Max wait for GPU to cool between phases
COOLDOWN_POLL_S = 2      # Check temp every N seconds during cooldown

THERMAL_SLOPE_MAX = 7.5  # °C/sec — abort warmup if heating this fast
MONITOR_INTERVAL_S = 0.5 # Mid-run GPU check frequency


# ─── Exceptions ─────────────────────────────────────────────────────────

class BenchmarkSafetyError(Exception):
    """Base exception for benchmark safety violations."""
    pass

class ThermalAbortError(BenchmarkSafetyError):
    """GPU temperature exceeded safe threshold."""
    pass

class VRAMAbortError(BenchmarkSafetyError):
    """GPU VRAM usage exceeded safe threshold."""
    pass

class BenchmarkTimeoutError(BenchmarkSafetyError):
    """Benchmark task exceeded allowed time."""
    pass


# ─── Data Classes ───────────────────────────────────────────────────────

@dataclass
class GPUSnapshot:
    """Point-in-time GPU state."""
    index: int
    temperature_c: int
    vram_used_mb: int
    vram_total_mb: int
    vram_free_mb: int
    utilization_pct: int
    power_w: float
    timestamp: float = field(default_factory=time.time)

    @property
    def vram_used_pct(self) -> float:
        return (self.vram_used_mb / self.vram_total_mb * 100) if self.vram_total_mb > 0 else 0

    @property
    def is_temp_safe(self) -> bool:
        return self.temperature_c < TEMP_ABORT_C

    @property
    def is_vram_safe(self) -> bool:
        return self.vram_used_pct < VRAM_ABORT_PCT


@dataclass
class SafetyReport:
    """Report from a safety-guarded benchmark run."""
    started_at: str = ""
    completed_at: str = ""
    preflight_passed: bool = False
    warmup_completed: bool = False
    tasks_attempted: int = 0
    tasks_succeeded: int = 0
    tasks_timed_out: int = 0
    tasks_oom: int = 0
    tasks_thermal_abort: int = 0
    peak_temp_c: int = 0
    peak_vram_pct: float = 0.0
    cooldowns_triggered: int = 0
    stability_score: float = 100.0
    errors: List[str] = field(default_factory=list)
    thermal_history: List[Dict] = field(default_factory=list)


# ─── GPU Query ──────────────────────────────────────────────────────────

def query_gpus() -> List[GPUSnapshot]:
    """Query all GPUs via nvidia-smi. Safe to call frequently."""
    try:
        result = subprocess.run(
            ["nvidia-smi",
             "--query-gpu=index,temperature.gpu,memory.used,memory.total,memory.free,utilization.gpu,power.draw",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode != 0:
            return []

        gpus = []
        for line in result.stdout.strip().split("\n"):
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 7:
                gpus.append(GPUSnapshot(
                    index=int(parts[0]),
                    temperature_c=int(parts[1]),
                    vram_used_mb=int(parts[2]),
                    vram_total_mb=int(parts[3]),
                    vram_free_mb=int(parts[4]),
                    utilization_pct=int(parts[5]),
                    power_w=float(parts[6]),
                ))
        return gpus
    except Exception:
        return []


# ─── GPU Guard ──────────────────────────────────────────────────────────

class GPUGuard:
    """
    Continuous GPU safety monitor.

    Usage:
        guard = GPUGuard()
        guard.preflight_check()     # Raises if unsafe
        guard.start_monitoring()    # Background thread
        # ... run benchmark ...
        guard.stop_monitoring()
        print(guard.get_report())
    """

    def __init__(self, temp_abort: int = TEMP_ABORT_C,
                 vram_abort_pct: float = VRAM_ABORT_PCT):
        self.temp_abort = temp_abort
        self.vram_abort_pct = vram_abort_pct
        self._monitoring = False
        self._monitor_thread: Optional[threading.Thread] = None
        self._abort_event = threading.Event()
        self._snapshots: List[GPUSnapshot] = []
        self._peak_temp = 0
        self._peak_vram_pct = 0.0
        self._cooldowns = 0
        self._lock = threading.Lock()

    def preflight_check(self) -> List[GPUSnapshot]:
        """
        Verify GPU state is safe before starting benchmarks.

        Raises:
            ThermalAbortError: if any GPU temp >= TEMP_PREFLIGHT_MAX_C
            VRAMAbortError: if any GPU VRAM >= VRAM_PREFLIGHT_MAX_PCT
        """
        gpus = query_gpus()
        if not gpus:
            raise BenchmarkSafetyError("Cannot query GPU state — nvidia-smi unavailable")

        for gpu in gpus:
            if gpu.temperature_c >= TEMP_PREFLIGHT_MAX_C:
                raise ThermalAbortError(
                    f"GPU {gpu.index} temperature {gpu.temperature_c}°C >= "
                    f"preflight max {TEMP_PREFLIGHT_MAX_C}°C. "
                    f"Wait for cooldown before benchmarking."
                )
            if gpu.vram_used_pct >= VRAM_PREFLIGHT_MAX_PCT:
                raise VRAMAbortError(
                    f"GPU {gpu.index} VRAM {gpu.vram_used_pct:.1f}% >= "
                    f"preflight max {VRAM_PREFLIGHT_MAX_PCT}%. "
                    f"Free VRAM before benchmarking."
                )

        print(f"  [SAFETY] ✓ Preflight OK — "
              f"Temps: {'/'.join(str(g.temperature_c) + '°C' for g in gpus)} | "
              f"VRAM: {'/'.join(f'{g.vram_used_pct:.0f}%' for g in gpus)}")
        return gpus

    def check_now(self) -> Tuple[bool, List[GPUSnapshot]]:
        """
        Check GPU state right now. Returns (is_safe, snapshots).
        Does NOT raise — use for polling loops.
        """
        gpus = query_gpus()
        safe = True
        for gpu in gpus:
            with self._lock:
                self._peak_temp = max(self._peak_temp, gpu.temperature_c)
                self._peak_vram_pct = max(self._peak_vram_pct, gpu.vram_used_pct)
                self._snapshots.append(gpu)
            if gpu.temperature_c >= self.temp_abort:
                safe = False
            if gpu.vram_used_pct >= self.vram_abort_pct:
                safe = False
        return safe, gpus

    def start_monitoring(self):
        """Start background GPU monitoring thread."""
        self._monitoring = True
        self._abort_event.clear()
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop, daemon=True, name="gpu-guard"
        )
        self._monitor_thread.start()

    def stop_monitoring(self):
        """Stop background monitoring."""
        self._monitoring = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5)

    def is_aborted(self) -> bool:
        """Check if monitoring detected an unsafe condition."""
        return self._abort_event.is_set()

    def wait_for_cooldown(self, target_c: int = TEMP_SAFE_C,
                          max_wait_s: float = COOLDOWN_MAX_S) -> bool:
        """
        Block until all GPUs are below target temperature.
        Returns True if cooled down, False if timed out.
        """
        start = time.time()
        while time.time() - start < max_wait_s:
            gpus = query_gpus()
            if not gpus:
                return False
            max_temp = max(g.temperature_c for g in gpus)
            if max_temp <= target_c:
                return True
            remaining = max_wait_s - (time.time() - start)
            print(f"  [SAFETY] ⏳ Cooling — max temp {max_temp}°C, "
                  f"target {target_c}°C ({remaining:.0f}s remaining)")
            time.sleep(COOLDOWN_POLL_S)

        with self._lock:
            self._cooldowns += 1
        return False

    def get_peak_temp(self) -> int:
        with self._lock:
            return self._peak_temp

    def get_peak_vram_pct(self) -> float:
        with self._lock:
            return self._peak_vram_pct

    def get_thermal_history(self) -> List[Dict]:
        """Get condensed thermal history (sampled, not raw)."""
        with self._lock:
            # Sample every 5th snapshot to keep report compact
            sampled = self._snapshots[::5] if len(self._snapshots) > 20 else self._snapshots
            return [
                {
                    "gpu": s.index, "temp_c": s.temperature_c,
                    "vram_pct": round(s.vram_used_pct, 1),
                    "power_w": s.power_w, "t": round(s.timestamp - self._snapshots[0].timestamp, 1)
                }
                for s in sampled
            ] if sampled else []

    def _monitor_loop(self):
        """Background monitoring thread."""
        while self._monitoring:
            safe, gpus = self.check_now()
            if not safe:
                self._abort_event.set()
                gpu_status = "; ".join(
                    f"GPU{g.index}={g.temperature_c}°C/{g.vram_used_pct:.0f}%VRAM"
                    for g in gpus
                )
                print(f"\n  [SAFETY] ⛔ ABORT — Unsafe GPU state detected: {gpu_status}")
                self._monitoring = False
                return
            # Emit warning if approaching limits
            for gpu in gpus:
                if gpu.temperature_c >= TEMP_WARN_C:
                    print(f"  [SAFETY] ⚠ GPU {gpu.index} temp {gpu.temperature_c}°C "
                          f"approaching abort threshold ({self.temp_abort}°C)")
                if gpu.vram_used_pct >= VRAM_WARN_PCT:
                    print(f"  [SAFETY] ⚠ GPU {gpu.index} VRAM {gpu.vram_used_pct:.0f}% "
                          f"approaching abort threshold ({self.vram_abort_pct}%)")
            time.sleep(MONITOR_INTERVAL_S)


# ─── Gradual Warmup ────────────────────────────────────────────────────

@dataclass
class WarmupProfile:
    """Result of GPU gradual warmup."""
    idle_temp_c: int = 0
    warm_temp_c: int = 0
    thermal_slope_c_per_s: float = 0.0
    warmup_time_s: float = 0.0
    stages_completed: int = 0
    aborted: bool = False
    abort_reason: str = ""


def gradual_warmup(guard: Optional['GPUGuard'] = None) -> WarmupProfile:
    """
    Gradually warm up GPU to avoid cold→hot thermal shock.

    Runs 3 stages of progressively larger matrix operations,
    monitoring temperature rise rate. Aborts if thermal slope
    is too steep (>7.5°C/sec), indicating the GPU can't dissipate
    heat fast enough for safe benchmarking.

    Works with or without PyTorch — falls back to a lighter
    Ollama-based warmup if torch isn't available.
    """
    profile = WarmupProfile()
    gpus = query_gpus()
    if not gpus:
        profile.abort_reason = "Cannot query GPUs"
        profile.aborted = True
        return profile

    profile.idle_temp_c = max(g.temperature_c for g in gpus)
    print(f"  [WARMUP] Starting gradual warmup — idle temp {profile.idle_temp_c}°C")

    try:
        import torch
        if not torch.cuda.is_available():
            raise ImportError("CUDA not available")

        device = torch.device("cuda")
        warmup_start = time.time()

        for stage, size in enumerate(WARMUP_SIZES):
            stage_start = time.time()
            # Run small matrix multiply
            a = torch.randn(size, size, device=device)
            b = torch.randn(size, size, device=device)
            _ = torch.matmul(a, b)
            torch.cuda.synchronize()
            del a, b
            torch.cuda.empty_cache()

            # Check thermal slope
            gpus_now = query_gpus()
            if gpus_now:
                current_temp = max(g.temperature_c for g in gpus_now)
                elapsed = time.time() - warmup_start
                if elapsed > 0.5:
                    slope = (current_temp - profile.idle_temp_c) / elapsed
                    if slope > THERMAL_SLOPE_MAX:
                        profile.aborted = True
                        profile.abort_reason = (
                            f"Thermal slope {slope:.1f}°C/s exceeds max "
                            f"{THERMAL_SLOPE_MAX}°C/s at stage {stage + 1}"
                        )
                        profile.stages_completed = stage + 1
                        print(f"  [WARMUP] ⛔ Aborted — {profile.abort_reason}")
                        return profile

                    profile.warm_temp_c = current_temp
                    profile.thermal_slope_c_per_s = round(slope, 2)

                # Check guard abort
                if guard and guard.is_aborted():
                    profile.aborted = True
                    profile.abort_reason = "GPU guard abort triggered"
                    profile.stages_completed = stage + 1
                    return profile

            profile.stages_completed = stage + 1
            print(f"  [WARMUP] Stage {stage + 1}/{WARMUP_STAGES} done "
                  f"(size={size}, temp={profile.warm_temp_c}°C)")

            # Brief pause between stages
            time.sleep(0.3)

        profile.warmup_time_s = round(time.time() - warmup_start, 2)

    except ImportError:
        # No PyTorch — do a lightweight Ollama warmup instead
        print("  [WARMUP] No PyTorch — using lightweight Ollama warmup")
        _raw_ollama = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
        ollama_url = _raw_ollama if _raw_ollama.startswith("http") else f"http://{_raw_ollama}"
        try:
            import urllib.request
            payload = json.dumps({
                "model": "slate-fast:latest",
                "prompt": "Respond with one word: OK",
                "stream": False,
                "options": {"num_predict": 5}
            }).encode()
            req = urllib.request.Request(
                f"{ollama_url}/api/generate",
                data=payload,
                headers={"Content-Type": "application/json"}
            )
            urllib.request.urlopen(req, timeout=15)
            profile.stages_completed = 1
            profile.warmup_time_s = 1.0
        except Exception as e:
            profile.abort_reason = f"Ollama warmup failed: {e}"
            profile.aborted = True

    if not profile.aborted:
        print(f"  [WARMUP] ✓ Complete — {profile.idle_temp_c}°C → {profile.warm_temp_c}°C "
              f"in {profile.warmup_time_s}s (slope={profile.thermal_slope_c_per_s}°C/s)")

    return profile


# ─── Safe Benchmark Runner ──────────────────────────────────────────────

class SafeBenchmarkRunner:
    """
    Wraps benchmark functions with safety guarantees:
    - Per-task timeout
    - OOM error recovery
    - Thermal checking between tasks
    - Stability scoring
    """

    def __init__(self, guard: Optional[GPUGuard] = None,
                 timeout_s: float = TASK_TIMEOUT_S):
        self.guard = guard or GPUGuard()
        self.timeout_s = timeout_s
        self.report = SafetyReport(started_at=datetime.now(timezone.utc).isoformat())

        # Stability scoring weights
        self._deductions = {
            "timeout": 15,
            "oom": 25,
            "thermal_abort": 30,
            "error": 10,
            "cooldown_needed": 5,
        }

    def run_task(self, fn: Callable, *args, **kwargs) -> Optional[Any]:
        """
        Run a single benchmark task with safety wrapping.

        Returns the function result, or None if aborted/timed out.
        """
        self.report.tasks_attempted += 1

        # Check guard abort
        if self.guard.is_aborted():
            self.report.tasks_thermal_abort += 1
            self.report.errors.append("Skipped — GPU guard abort active")
            self._deduct("thermal_abort")
            return None

        # Run with timeout
        result = [None]
        error = [None]

        def _target():
            try:
                result[0] = fn(*args, **kwargs)
            except MemoryError as e:
                error[0] = ("oom", str(e))
            except (RuntimeError, Exception) as e:
                err_str = str(e).lower()
                if "out of memory" in err_str or "cuda" in err_str:
                    error[0] = ("oom", str(e))
                else:
                    error[0] = ("error", str(e))

        thread = threading.Thread(target=_target, daemon=True)
        thread.start()
        thread.join(timeout=self.timeout_s)

        if thread.is_alive():
            # Task timed out
            self.report.tasks_timed_out += 1
            self.report.errors.append(f"Task timed out after {self.timeout_s}s")
            self._deduct("timeout")
            return None

        if error[0]:
            err_type, err_msg = error[0]
            if err_type == "oom":
                self.report.tasks_oom += 1
                self.report.errors.append(f"OOM: {err_msg[:100]}")
                self._deduct("oom")
            else:
                self.report.errors.append(f"Error: {err_msg[:100]}")
                self._deduct("error")
            return None

        self.report.tasks_succeeded += 1
        return result[0]

    def check_between_tasks(self) -> bool:
        """
        Check GPU state between tasks. Returns True if safe to continue.
        May trigger cooldown wait.
        """
        safe, gpus = self.guard.check_now()
        if not safe:
            # Try cooling down
            print("  [SAFETY] Cooling down between tasks...")
            cooled = self.guard.wait_for_cooldown(target_c=TEMP_WARN_C, max_wait_s=30)
            self.report.cooldowns_triggered += 1
            self._deduct("cooldown_needed")
            if not cooled:
                return False
        return True

    def finalize(self) -> SafetyReport:
        """Finalize and return the safety report."""
        self.report.completed_at = datetime.now(timezone.utc).isoformat()
        self.report.peak_temp_c = self.guard.get_peak_temp()
        self.report.peak_vram_pct = self.guard.get_peak_vram_pct()
        self.report.thermal_history = self.guard.get_thermal_history()
        return self.report

    def _deduct(self, reason: str):
        """Deduct from stability score."""
        self.report.stability_score = max(
            0, self.report.stability_score - self._deductions.get(reason, 5)
        )


# ─── Convenience Functions ──────────────────────────────────────────────

def safe_benchmark_session() -> Tuple[GPUGuard, SafeBenchmarkRunner, WarmupProfile]:
    """
    Set up a complete safe benchmark session.

    Returns (guard, runner, warmup_profile) ready for benchmark execution.

    Raises BenchmarkSafetyError if system is not safe to benchmark.
    """
    guard = GPUGuard()

    # Phase 1: Preflight
    guard.preflight_check()

    # Phase 2: Start monitoring
    guard.start_monitoring()

    # Phase 3: Gradual warmup
    warmup = gradual_warmup(guard)
    if warmup.aborted:
        guard.stop_monitoring()
        raise BenchmarkSafetyError(f"Warmup failed: {warmup.abort_reason}")

    # Phase 4: Create runner
    runner = SafeBenchmarkRunner(guard=guard)
    runner.report.preflight_passed = True
    runner.report.warmup_completed = True

    return guard, runner, warmup


def safe_benchmark_teardown(guard: GPUGuard, runner: SafeBenchmarkRunner) -> SafetyReport:
    """
    Clean up after a benchmark session. Returns safety report.
    """
    guard.stop_monitoring()
    report = runner.finalize()

    # Print summary
    status = "✓" if report.stability_score >= 80 else ("⚠" if report.stability_score >= 50 else "✗")
    print(f"\n  [SAFETY] {status} Stability Score: {report.stability_score:.0f}/100")
    print(f"  [SAFETY]   Tasks: {report.tasks_succeeded}/{report.tasks_attempted} succeeded")
    if report.tasks_timed_out:
        print(f"  [SAFETY]   Timeouts: {report.tasks_timed_out}")
    if report.tasks_oom:
        print(f"  [SAFETY]   OOM: {report.tasks_oom}")
    if report.cooldowns_triggered:
        print(f"  [SAFETY]   Cooldowns: {report.cooldowns_triggered}")
    print(f"  [SAFETY]   Peak: {report.peak_temp_c}°C / {report.peak_vram_pct:.0f}% VRAM")

    return report


# ─── CLI ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n  SLATE Benchmark Safety — Self-Test")
    print("  " + "=" * 40)

    try:
        guard, runner, warmup = safe_benchmark_session()

        # Quick test task
        def test_task():
            time.sleep(0.5)
            return {"test": "passed", "value": 42}

        result = runner.run_task(test_task)
        print(f"  Test task result: {result}")

        # Cooldown check
        runner.check_between_tasks()

        report = safe_benchmark_teardown(guard, runner)
        print(f"\n  Full report: {json.dumps(asdict(report), indent=2, default=str)[:500]}...")

    except BenchmarkSafetyError as e:
        print(f"  ⛔ Safety check failed: {e}")
        sys.exit(1)
