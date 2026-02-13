#!/usr/bin/env python3
# Modified: 2026-02-11T13:10:00-05:00 | Author: Gemini (Antigravity)
# Change: Tests for benchmark_safety.py — thermal guards, VRAM protection, safe runner
# Modified: 2026-02-12T08:00:00Z | Author: COPILOT | Change: Fix Ollama-dependent test — mock urllib.request.urlopen in safe_benchmark_session test
# NOTE: All AIs modifying this file must add a dated comment.
"""Tests for slate/benchmark_safety.py — GPU safety module."""

import time
from unittest.mock import patch, MagicMock
from pathlib import Path

import pytest

SAFETY_PATH = Path(__file__).parent.parent / "slate" / "benchmark_safety.py"

# ─── Module Basics ──────────────────────────────────────────────────────

def test_module_exists():
    assert SAFETY_PATH.exists()

def test_syntax_valid():
    import py_compile
    py_compile.compile(str(SAFETY_PATH), doraise=True)

@patch("subprocess.run")
def test_import_does_not_crash(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="")
    import importlib
    mod = importlib.import_module("slate.benchmark_safety")
    assert hasattr(mod, "GPUGuard")
    assert hasattr(mod, "SafeBenchmarkRunner")
    assert hasattr(mod, "gradual_warmup")

# ─── GPUGuard Preflight ────────────────────────────────────────────────

def _make_gpu_snapshots(temps, vram_used_pcts, vram_total=16303):
    """Helper to create mock nvidia-smi output."""
    lines = []
    for i, (temp, vram_pct) in enumerate(zip(temps, vram_used_pcts)):
        used = int(vram_total * vram_pct / 100)
        free = vram_total - used
        lines.append(f"{i}, {temp}, {used}, {vram_total}, {free}, 10, 50.0")
    return "\n".join(lines)

@patch("subprocess.run")
def test_gpu_guard_preflight_safe(mock_run):
    """Preflight should pass when temps and VRAM are within safe limits."""
    from slate.benchmark_safety import GPUGuard
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=_make_gpu_snapshots([50, 45], [60, 55])
    )
    guard = GPUGuard()
    gpus = guard.preflight_check()
    assert len(gpus) == 2
    assert all(g.temperature_c < 75 for g in gpus)

@patch("subprocess.run")
def test_gpu_guard_preflight_thermal_abort(mock_run):
    """Preflight should raise ThermalAbortError when GPU is too hot."""
    from slate.benchmark_safety import GPUGuard, ThermalAbortError
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=_make_gpu_snapshots([85, 45], [60, 55])
    )
    guard = GPUGuard()
    with pytest.raises(ThermalAbortError, match="temperature 85"):
        guard.preflight_check()

@patch("subprocess.run")
def test_gpu_guard_preflight_vram_abort(mock_run):
    """Preflight should raise VRAMAbortError when VRAM is too full."""
    from slate.benchmark_safety import GPUGuard, VRAMAbortError
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=_make_gpu_snapshots([50, 45], [92, 55])
    )
    guard = GPUGuard()
    with pytest.raises(VRAMAbortError, match="VRAM"):
        guard.preflight_check()

@patch("subprocess.run")
def test_gpu_guard_check_now(mock_run):
    """check_now should return (safe, snapshots) without raising."""
    from slate.benchmark_safety import GPUGuard
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=_make_gpu_snapshots([60, 55], [70, 65])
    )
    guard = GPUGuard()
    safe, gpus = guard.check_now()
    assert safe is True
    assert len(gpus) == 2

@patch("subprocess.run")
def test_gpu_guard_check_now_unsafe(mock_run):
    """check_now should return safe=False when temp exceeds threshold."""
    from slate.benchmark_safety import GPUGuard
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=_make_gpu_snapshots([82, 55], [70, 65])
    )
    guard = GPUGuard()
    safe, gpus = guard.check_now()
    assert safe is False

# ─── SafeBenchmarkRunner ───────────────────────────────────────────────

@patch("subprocess.run")
def test_safe_runner_timeout(mock_run):
    """Tasks exceeding timeout should be caught, not crash the system."""
    from slate.benchmark_safety import SafeBenchmarkRunner, GPUGuard
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=_make_gpu_snapshots([50, 45], [60, 55])
    )
    guard = GPUGuard()
    runner = SafeBenchmarkRunner(guard=guard, timeout_s=1)

    def slow_task():
        time.sleep(5)
        return "should not reach here"

    result = runner.run_task(slow_task)
    assert result is None
    assert runner.report.tasks_timed_out == 1

@patch("subprocess.run")
def test_safe_runner_oom_recovery(mock_run):
    """OOM errors should be caught and recorded, not propagated."""
    from slate.benchmark_safety import SafeBenchmarkRunner, GPUGuard
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=_make_gpu_snapshots([50, 45], [60, 55])
    )
    guard = GPUGuard()
    runner = SafeBenchmarkRunner(guard=guard)

    def oom_task():
        raise MemoryError("CUDA out of memory")

    result = runner.run_task(oom_task)
    assert result is None
    assert runner.report.tasks_oom == 1

@patch("subprocess.run")
def test_safe_runner_success(mock_run):
    """Successful tasks should be tracked and return results."""
    from slate.benchmark_safety import SafeBenchmarkRunner, GPUGuard
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=_make_gpu_snapshots([50, 45], [60, 55])
    )
    guard = GPUGuard()
    runner = SafeBenchmarkRunner(guard=guard)

    def good_task():
        return {"value": 42}

    result = runner.run_task(good_task)
    assert result == {"value": 42}
    assert runner.report.tasks_succeeded == 1

# ─── Stability Score ───────────────────────────────────────────────────

@patch("subprocess.run")
def test_stability_score_starts_at_100(mock_run):
    """Fresh runner should have stability score of 100."""
    from slate.benchmark_safety import SafeBenchmarkRunner, GPUGuard
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=_make_gpu_snapshots([50, 45], [60, 55])
    )
    guard = GPUGuard()
    runner = SafeBenchmarkRunner(guard=guard)
    assert runner.report.stability_score == 100.0

@patch("subprocess.run")
def test_stability_score_deducted_on_timeout(mock_run):
    """Timeout should deduct 15 points from stability score."""
    from slate.benchmark_safety import SafeBenchmarkRunner, GPUGuard
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=_make_gpu_snapshots([50, 45], [60, 55])
    )
    guard = GPUGuard()
    runner = SafeBenchmarkRunner(guard=guard, timeout_s=0.5)

    def slow():
        time.sleep(3)

    runner.run_task(slow)
    assert runner.report.stability_score == 85.0  # 100 - 15 for timeout

@patch("subprocess.run")
def test_stability_score_deducted_on_oom(mock_run):
    """OOM should deduct 25 points from stability score."""
    from slate.benchmark_safety import SafeBenchmarkRunner, GPUGuard
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=_make_gpu_snapshots([50, 45], [60, 55])
    )
    guard = GPUGuard()
    runner = SafeBenchmarkRunner(guard=guard)

    runner.run_task(lambda: (_ for _ in ()).throw(MemoryError("CUDA OOM")))
    assert runner.report.stability_score == 75.0  # 100 - 25 for OOM

@patch("subprocess.run")
def test_stability_score_never_negative(mock_run):
    """Stability score should never go below 0."""
    from slate.benchmark_safety import SafeBenchmarkRunner, GPUGuard
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=_make_gpu_snapshots([50, 45], [60, 55])
    )
    guard = GPUGuard()
    runner = SafeBenchmarkRunner(guard=guard, timeout_s=0.2)

    # Fire 10 timeouts → 10 * 15 = 150 deductions, should floor at 0
    for _ in range(10):
        runner.run_task(lambda: time.sleep(3))

    assert runner.report.stability_score == 0.0

# ─── Warmup Profile ───────────────────────────────────────────────────

@patch("subprocess.run")
def test_warmup_profile_returned(mock_run):
    """Gradual warmup should return a WarmupProfile dataclass."""
    from slate.benchmark_safety import gradual_warmup, WarmupProfile
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=_make_gpu_snapshots([45, 42], [50, 45])
    )
    profile = gradual_warmup()
    assert isinstance(profile, WarmupProfile)
    assert profile.idle_temp_c > 0

# ─── Convenience Functions ─────────────────────────────────────────────

@patch("urllib.request.urlopen")
@patch("subprocess.run")
def test_safe_benchmark_session_and_teardown(mock_run, mock_urlopen):
    """Full session lifecycle should work without crashes."""
    from slate.benchmark_safety import safe_benchmark_session, safe_benchmark_teardown
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=_make_gpu_snapshots([50, 45], [60, 55])
    )
    mock_resp = MagicMock()
    mock_resp.read.return_value = b'{"response": "OK"}'
    mock_urlopen.return_value = mock_resp

    guard, runner, warmup = safe_benchmark_session()
    assert runner.report.preflight_passed is True

    result = runner.run_task(lambda: 42)
    assert result == 42

    report = safe_benchmark_teardown(guard, runner)
    assert report.stability_score >= 90
    assert report.tasks_succeeded == 1
