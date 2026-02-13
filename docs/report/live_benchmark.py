#!/usr/bin/env python3
# Modified: 2026-02-11T13:12:00-05:00 | Author: Gemini (Antigravity)
# Change: Wire benchmark_safety.py guards into live benchmark — thermal preflight,
#         per-task timeout, VRAM monitoring, cooldown, stability scoring
# NOTE: All AIs modifying this file must add a dated comment.
"""
Live Multi-Agent Benchmark (Safety-Hardened)
=============================================

Captures system performance while multiple AI agents operate concurrently.
Now protected by GPUGuard thermal/VRAM monitoring, per-task timeouts,
OOM recovery, gradual warmup, and stability scoring.
"""

import json
import os
import subprocess
import sys
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Add workspace root to path so we can import slate modules
WORKSPACE = Path(__file__).parent.parent.parent
sys.path.insert(0, str(WORKSPACE))

_raw_ollama = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
OLLAMA = _raw_ollama if _raw_ollama.startswith("http") else f"http://{_raw_ollama}"
RESULTS_DIR = Path(__file__).parent

# Import safety module
try:
    from slate.benchmark_safety import (
        GPUGuard, SafeBenchmarkRunner, gradual_warmup,
        safe_benchmark_session, safe_benchmark_teardown,
        BenchmarkSafetyError, query_gpus
    )
    SAFETY_AVAILABLE = True
except ImportError:
    SAFETY_AVAILABLE = False
    print("  [WARN] benchmark_safety module not available — running unprotected")

# Import hallucination validator
try:
    from slate.hallucination_validator import validate_benchmark_results
    HALLUCINATION_CHECK_AVAILABLE = True
except ImportError:
    HALLUCINATION_CHECK_AVAILABLE = False
    print("  [WARN] hallucination_validator not available — skipping quality checks")


def get_gpu_info():
    """Get detailed GPU info from nvidia-smi."""
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=index,name,memory.used,memory.total,memory.free,temperature.gpu,utilization.gpu,utilization.memory,power.draw,power.limit,fan.speed,pstate",
             "--format=csv,noheader"],
            capture_output=True, text=True, timeout=10
        )
        gpus = []
        for line in result.stdout.strip().split("\n"):
            parts = [p.strip().replace(" MiB","").replace(" %","").replace(" W","") for p in line.split(",")]
            if len(parts) >= 12:
                gpus.append({
                    "index": int(parts[0]),
                    "name": parts[1],
                    "memory_used_mb": int(parts[2]),
                    "memory_total_mb": int(parts[3]),
                    "memory_free_mb": int(parts[4]),
                    "temperature_c": int(parts[5]),
                    "utilization_gpu_pct": int(parts[6]),
                    "utilization_mem_pct": int(parts[7]),
                    "power_draw_w": float(parts[8]),
                    "power_limit_w": float(parts[9]),
                    "fan_speed_pct": int(parts[10]),
                    "pstate": parts[11]
                })
        return gpus
    except Exception as e:
        return [{"error": "Internal server error"}]


def get_loaded_models():
    """Get currently loaded Ollama models."""
    try:
        resp = urllib.request.urlopen(f"{OLLAMA}/api/ps", timeout=5)
        data = json.loads(resp.read())
        models = []
        for m in data.get("models", []):
            models.append({
                "name": m.get("name", "?"),
                "size_gb": round(m.get("size", 0) / 1e9, 2),
                "vram_gb": round(m.get("size_vram", 0) / 1e9, 2),
                "processor": m.get("details", {}).get("processor", "unknown"),
            })
        return models
    except Exception as e:
        return [{"error": "Internal server error"}]


def benchmark_inference(model, prompt, max_tokens=50):
    """Run a single inference benchmark with timeout protection."""
    try:
        payload = json.dumps({
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"num_predict": max_tokens}
        }).encode()

        req = urllib.request.Request(
            f"{OLLAMA}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"}
        )

        start = time.time()
        # Use 30s timeout instead of 120s — fail fast, don't hang
        resp = urllib.request.urlopen(req, timeout=30)
        result = json.loads(resp.read())
        wall_time = time.time() - start

        eval_count = result.get("eval_count", 0)
        eval_dur = result.get("eval_duration", 1) / 1e9
        prompt_dur = result.get("prompt_eval_duration", 1) / 1e9
        prompt_count = result.get("prompt_eval_count", 0)
        tps = eval_count / eval_dur if eval_dur > 0 else 0
        ttft = prompt_dur

        return {
            "model": model,
            "wall_time_s": round(wall_time, 3),
            "tokens_generated": eval_count,
            "tokens_per_second": round(tps, 1),
            "prompt_tokens": prompt_count,
            "time_to_first_token_s": round(ttft, 3),
            "response_preview": result.get("response", "")[:200],
            "error": None
        }
    except Exception as e:
        return {"model": model, "error": "Internal server error"}


def get_system_resources():
    """Get CPU/RAM usage."""
    try:
        import psutil
        cpu_pct = psutil.cpu_percent(interval=1)
        mem = psutil.virtual_memory()
        python_procs = len([p for p in psutil.process_iter(["name"])
                           if "python" in (p.info["name"] or "").lower()])
        ollama_procs = len([p for p in psutil.process_iter(["name"])
                           if "ollama" in (p.info["name"] or "").lower()])
        return {
            "cpu_percent": cpu_pct,
            "ram_used_gb": round(mem.used / 1e9, 1),
            "ram_total_gb": round(mem.total / 1e9, 1),
            "ram_percent": mem.percent,
            "python_processes": python_procs,
            "ollama_processes": ollama_procs,
        }
    except Exception as e:
        return {"error": "Internal server error"}


def main():
    timestamp = datetime.now(timezone.utc).isoformat()
    print(f"\n{'='*60}")
    print(f"  SLATE Live Multi-Agent Benchmark (Safety-Hardened)")
    print(f"  {timestamp}")
    print(f"  Concurrent agents: Antigravity + Claude Code + VSCode ML")
    print(f"{'='*60}\n")

    # ── Safety Phase: Preflight + Warmup ────────────────────────────────
    guard = None
    runner = None
    warmup_profile = None
    safety_report_data = {}

    if SAFETY_AVAILABLE:
        print("[0/5] Safety Preflight & Warmup...")
        try:
            guard, runner, warmup_profile = safe_benchmark_session()
            safety_report_data["warmup"] = asdict(warmup_profile)
        except BenchmarkSafetyError as e:
            print(f"  [SAFETY] ⛔ Cannot benchmark: {e}")
            print(f"  Exiting safely — no risk to system.")
            return {"error": "Internal server error", "aborted": True}
    else:
        print("[0/5] Safety module not available — running unprotected")

    # ── Phase 1: GPU State ──────────────────────────────────────────────
    print("\n[1/5] GPU State...")
    gpus = get_gpu_info()
    for g in gpus:
        if "error" not in g:
            print(f"  GPU {g['index']}: {g['name']}")
            print(f"    VRAM: {g['memory_used_mb']}MB / {g['memory_total_mb']}MB ({g['memory_free_mb']}MB free)")
            print(f"    Temp: {g['temperature_c']}C  |  Util: {g['utilization_gpu_pct']}%  |  Power: {g['power_draw_w']}W / {g['power_limit_w']}W")
            print(f"    P-State: {g['pstate']}  |  Fan: {g['fan_speed_pct']}%")

    # ── Phase 2: Loaded Models ──────────────────────────────────────────
    print("\n[2/5] Loaded Ollama Models...")
    models = get_loaded_models()
    for m in models:
        if "error" not in m:
            print(f"  {m['name']}: {m['size_gb']}GB ({m['vram_gb']}GB VRAM)")

    # ── Phase 3: Inference Benchmarks (Safety-Wrapped) ──────────────────
    print("\n[3/5] Inference Benchmarks (safety-guarded)...")
    benchmarks = []
    test_cases = [
        ("slate-fast:latest", "Classify this as bug/feature/performance: 'The GPU memory leaks when running concurrent agents'", 20),
        ("slate-fast:latest", "Summarize: SLATE is a multi-agent AI framework using local GPUs for inference", 50),
        ("slate-coder:latest", "Write a Python function to check GPU temperature using subprocess", 100),
        ("slate-planner:latest", "Plan the steps to benchmark a multi-agent system running on dual GPUs", 100),
    ]

    for i, (model, prompt, max_tok) in enumerate(test_cases):
        # Safety check between tasks
        if runner and i > 0:
            if not runner.check_between_tasks():
                print(f"  [SAFETY] ⛔ Aborting remaining benchmarks — GPU unsafe")
                break
            # Check if guard triggered abort
            if guard and guard.is_aborted():
                print(f"  [SAFETY] ⛔ GPU guard abort — stopping benchmarks")
                break

        # Run inference (wrapped in safety runner if available)
        if runner:
            result = runner.run_task(benchmark_inference, model, prompt, max_tok)
            if result is None:
                result = {"model": model, "error": "Safety runner aborted (timeout/OOM)"}
        else:
            result = benchmark_inference(model, prompt, max_tok)

        benchmarks.append(result)
        if result.get("error"):
            print(f"  {model}: ERROR - {result['error']}")
        else:
            print(f"  {model}: {result['tokens_per_second']} tok/s, {result['wall_time_s']}s wall, TTFT={result['time_to_first_token_s']}s")

    # ── Phase 4: System Resources ───────────────────────────────────────
    print("\n[4/5] System Resources...")
    resources = get_system_resources()
    if "error" not in resources:
        print(f"  CPU: {resources['cpu_percent']}%")
        print(f"  RAM: {resources['ram_used_gb']}GB / {resources['ram_total_gb']}GB ({resources['ram_percent']}%)")
        print(f"  Python processes: {resources['python_processes']}")
        print(f"  Ollama processes: {resources['ollama_processes']}")

    # ── Phase 5: Post-benchmark GPU state ───────────────────────────────
    print("\n[5/5] GPU State After Benchmarks...")
    gpus_after = get_gpu_info()
    for g in gpus_after:
        if "error" not in g:
            print(f"  GPU {g['index']}: {g['temperature_c']}C  |  {g['utilization_gpu_pct']}%  |  {g['power_draw_w']}W  |  {g['pstate']}")

    # ── Phase 6: Hallucination Detection ──────────────────────────────
    hallucination_data = {}
    if HALLUCINATION_CHECK_AVAILABLE and benchmarks:
        print("\n[6/6] Hallucination Detection...")
        hallucination_data = validate_benchmark_results(benchmarks)
        score = hallucination_data.get("avg_grounding_score", 0)
        detected = hallucination_data.get("hallucination_detected", False)
        status = "⛔" if detected else "✓"
        print(f"  {status} Grounding Score: {score:.1%}")
        print(f"  Tasks checked: {hallucination_data.get('tasks_checked', 0)}")
        if detected:
            print(f"  ⚠ Hallucination detected in one or more responses")
        for r in hallucination_data.get("reports", []):
            if r.get("skipped"):
                print(f"    [{r.get('model', '?')}] Skipped: {r.get('reason', '?')}")
            else:
                risk = r.get("risk_level", "?")
                icon = {"low": "✓", "medium": "⚠", "high": "⛔", "critical": "💀"}.get(risk, "?")
                print(f"    [{r.get('model', '?')}] {icon} {r.get('hallucination_score', 0):.1%} grounded (risk: {risk})")
    else:
        print("\n[6/6] Hallucination Detection — skipped (module unavailable)")

    # ── Safety Teardown ─────────────────────────────────────────────────
    if guard and runner:
        safety_report = safe_benchmark_teardown(guard, runner)
        safety_report_data["report"] = asdict(safety_report)
    else:
        safety_report_data["report"] = {"stability_score": -1, "note": "safety module unavailable"}

    # ── Compile Report ──────────────────────────────────────────────────
    report = {
        "timestamp": timestamp,
        "context": "multi_agent_concurrent_benchmark_v3_safety_hallucination",
        "agents_active": ["antigravity_gemini", "claude_code_github_pages", "vscode_ml_analysis"],
        "safety": safety_report_data,
        "gpu_before": gpus,
        "loaded_models": models,
        "inference_benchmarks": benchmarks,
        "system_resources": resources,
        "gpu_after": gpus_after,
        "hallucination": hallucination_data,
    }

    valid_benchmarks = [b for b in benchmarks if not b.get("error")]
    if valid_benchmarks:
        avg_tps = sum(b["tokens_per_second"] for b in valid_benchmarks) / len(valid_benchmarks)
        avg_wall = sum(b["wall_time_s"] for b in valid_benchmarks) / len(valid_benchmarks)
        total_tokens = sum(b["tokens_generated"] for b in valid_benchmarks)
        stability = safety_report_data.get("report", {}).get("stability_score", -1)

        report["summary"] = {
            "avg_tokens_per_second": round(avg_tps, 1),
            "avg_wall_time_s": round(avg_wall, 2),
            "total_tokens_generated": total_tokens,
            "successful_benchmarks": len(valid_benchmarks),
            "failed_benchmarks": len(benchmarks) - len(valid_benchmarks),
            "stability_score": stability,
            "local_cost_usd": 0.0,
        }
        print(f"\n{'='*60}")
        print(f"  SUMMARY")
        print(f"  Avg tokens/sec: {avg_tps:.1f}")
        print(f"  Avg wall time: {avg_wall:.2f}s")
        print(f"  Total tokens: {total_tokens}")
        print(f"  Stability: {stability}/100")
        print(f"  Local cost: $0.00")
        print(f"{'='*60}")

    # Save results
    out_file = RESULTS_DIR / f"multiagent_benchmark_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(out_file, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\nResults saved to: {out_file}")

    return report


if __name__ == "__main__":
    main()
