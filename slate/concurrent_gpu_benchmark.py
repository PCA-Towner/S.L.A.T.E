# Modified: 2026-02-11T06:45:00Z | Author: COPILOT | Change: Create concurrent GPU benchmark — parallel inference across dual RTX 5070 Ti
# Modified: 2026-02-12T22:30:00Z | Author: COPILOT | Change: Fix benchmark — use only 3 SLATE models, direct Ollama API, sane concurrency [1,2,3,4]
"""
SLATE Concurrent GPU Benchmark (Round 4)
=========================================
Exercises both RTX 5070 Ti GPUs simultaneously with parallel inference.
Uses ONLY the 3 SLATE custom models (slate-fast, slate-planner, slate-coder)
via direct Ollama HTTP API to eliminate unified_ai_backend overhead.
Tests concurrency levels 1→4 (MAX_CONCURRENT_GPU_TASKS=4).
"""

import json
import os
import sys
import time
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

# Ensure workspace root is on path
WORKSPACE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORKSPACE))
os.chdir(WORKSPACE)

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"


# ── Benchmark Tasks ──────────────────────────────────────────────────────────
# 12 tasks across 3 SLATE models only — no VRAM eviction thrashing
QUICK_TASKS = [
    ("slate-coder", "code_generation", "Write a Python decorator that retries a function on exception with exponential backoff. Just the code, no explanation."),
    ("slate-coder", "code_generation", "Write a Python context manager for timing code blocks that prints elapsed. Just the code."),
    ("slate-coder", "code_generation", "Write a Python async generator that yields fibonacci numbers up to N. Just the code."),
    ("slate-coder", "code_generation", "Write a thread-safe LRU cache class in Python with get/put methods. Just the code."),
    ("slate-planner", "planning", "List 5 steps to implement a CI/CD pipeline for a Python project. Be concise, bullet points only."),
    ("slate-planner", "planning", "Outline the architecture for a local AI agent orchestration system in 5 bullet points."),
    ("slate-planner", "planning", "Plan a database migration strategy for a production app. 5 steps, concise."),
    ("slate-planner", "planning", "Design a caching strategy for an API with 10K RPM. 5 bullet points."),
    ("slate-fast", "classification", "Classify as bug/feature/docs: 'The login button does not respond when clicked'. One word answer."),
    ("slate-fast", "classification", "Classify as bug/feature/docs: 'Add dark mode support to the dashboard'. One word answer."),
    ("slate-fast", "classification", "Classify as bug/feature/docs: 'Update API reference for v3 endpoints'. One word answer."),
    ("slate-fast", "classification", "Classify as bug/feature/docs: 'GPU memory leak after 1000 inferences'. One word answer."),
]


def run_single_task(model: str, task_type: str, prompt: str, task_id: int) -> dict:
    """Execute a single inference task via direct Ollama HTTP API and return metrics."""
    start = time.perf_counter()
    try:
        payload = json.dumps({
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"num_predict": 256, "temperature": 0.7},
        }).encode("utf-8")
        req = urllib.request.Request(
            OLLAMA_URL,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        elapsed = time.perf_counter() - start
        gen_tokens = data.get("eval_count", 0)
        prompt_tokens = data.get("prompt_eval_count", 0)
        eval_ns = data.get("eval_duration", 0)
        prompt_ns = data.get("prompt_eval_duration", 0)
        gen_tok_s = round(gen_tokens / (eval_ns / 1e9), 1) if eval_ns > 0 else 0
        prompt_tok_s = round(prompt_tokens / (prompt_ns / 1e9), 1) if prompt_ns > 0 else 0

        return {
            "task_id": task_id,
            "model": model,
            "task_type": task_type,
            "gen_tokens": gen_tokens,
            "prompt_tokens": prompt_tokens,
            "total_tokens": gen_tokens + prompt_tokens,
            "duration_s": round(elapsed, 3),
            "gen_tok_s": gen_tok_s,
            "prompt_tok_s": prompt_tok_s,
            "success": True,
            "error": None,
        }
    except Exception as e:
        elapsed = time.perf_counter() - start
        return {
            "task_id": task_id,
            "model": model,
            "task_type": task_type,
            "gen_tokens": 0,
            "prompt_tokens": 0,
            "total_tokens": 0,
            "duration_s": round(elapsed, 3),
            "gen_tok_s": 0,
            "prompt_tok_s": 0,
            "success": False,
            "error": str(e)[:200],
        }


def run_concurrent_batch(concurrency: int,
                         tasks: list[tuple[str, str, str]]) -> dict:
    """Run tasks at a given concurrency level and return aggregate metrics."""
    results = []
    batch_start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = {}
        for i, (model, task_type, prompt) in enumerate(tasks):
            f = pool.submit(run_single_task, model, task_type, prompt, i)
            futures[f] = i

        for f in as_completed(futures):
            results.append(f.result())

    batch_elapsed = time.perf_counter() - batch_start

    successes = [r for r in results if r["success"]]
    failures = [r for r in results if not r["success"]]
    total_gen_tokens = sum(r["gen_tokens"] for r in successes)
    total_prompt_tokens = sum(r["prompt_tokens"] for r in successes)
    total_tokens = total_gen_tokens + total_prompt_tokens
    total_compute = sum(r["duration_s"] for r in successes)
    avg_gen_tok_s = round(
        sum(r["gen_tok_s"] for r in successes) / len(successes), 1
    ) if successes else 0

    return {
        "concurrency": concurrency,
        "tasks": len(tasks),
        "successes": len(successes),
        "failures": len(failures),
        "total_gen_tokens": total_gen_tokens,
        "total_prompt_tokens": total_prompt_tokens,
        "total_tokens": total_tokens,
        "wall_time_s": round(batch_elapsed, 2),
        "compute_time_s": round(total_compute, 2),
        "throughput_tok_s": round(total_gen_tokens / batch_elapsed, 1) if batch_elapsed > 0 else 0,
        "avg_gen_tok_s": avg_gen_tok_s,
        "speedup_vs_serial": round(total_compute / batch_elapsed, 2) if batch_elapsed > 0 else 0,
        "failed_models": list(set(r["model"] for r in failures)),
        "error_details": [{"model": r["model"], "error": r["error"]} for r in failures],
        "per_model": _per_model_stats(successes),
        "results": results,
    }


def _per_model_stats(successes: list[dict]) -> dict:
    """Break down stats per model."""
    models = {}
    for r in successes:
        m = r["model"]
        if m not in models:
            models[m] = {"count": 0, "gen_tokens": 0, "gen_tok_s_sum": 0}
        models[m]["count"] += 1
        models[m]["gen_tokens"] += r["gen_tokens"]
        models[m]["gen_tok_s_sum"] += r["gen_tok_s"]
    for m in models:
        models[m]["avg_gen_tok_s"] = round(
            models[m]["gen_tok_s_sum"] / models[m]["count"], 1
        )
        del models[m]["gen_tok_s_sum"]
    return models


def main():
    print()
    print("  ╔═══════════════════════════════════════════════════════════════════════╗")
    print("  ║   S.L.A.T.E. CONCURRENT GPU BENCHMARK (Round 4)                     ║")
    print("  ║   Dual RTX 5070 Ti • SCHED_SPREAD • Direct Ollama API               ║")
    print("  ║   3 SLATE Models Only • MAX_CONCURRENT_GPU_TASKS=4                   ║")
    print("  ╚═══════════════════════════════════════════════════════════════════════╝")
    print()

    # Warm up all 3 models first
    print("  ── Pre-warming SLATE models ──")
    for model in ["slate-fast", "slate-planner", "slate-coder"]:
        print(f"     Loading {model}...", end=" ", flush=True)
        start = time.perf_counter()
        try:
            payload = json.dumps({
                "model": model, "prompt": "hello", "stream": False,
                "options": {"num_predict": 1},
            }).encode("utf-8")
            req = urllib.request.Request(OLLAMA_URL, data=payload,
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as resp:
                resp.read()
            elapsed = time.perf_counter() - start
            print(f"ready ({elapsed:.1f}s)")
        except Exception as e:
            print(f"FAILED: {e}")
    print()

    # Check VRAM after warmup
    print("  ── GPU State After Warmup ──")
    try:
        import subprocess
        nv = subprocess.run(
            ["nvidia-smi", "--query-gpu=index,memory.used,memory.total,memory.free,utilization.gpu",
             "--format=csv,noheader"],
            capture_output=True, text=True, timeout=5
        )
        for line in nv.stdout.strip().split("\n"):
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 5:
                print(f"     GPU {parts[0]}: {parts[1]} used / {parts[2]} total ({parts[4]} util)")
    except Exception:
        print("     (nvidia-smi unavailable)")
    print()

    # Test concurrency levels: 1, 2, 3, 4
    CONCURRENCY_LEVELS = [1, 2, 3, 4]
    batch_results = []

    for level in CONCURRENCY_LEVELS:
        tasks = [(m, t, p) for m, t, p in QUICK_TASKS]

        print(f"  ── Concurrency Level {level} ({'serial' if level == 1 else f'{level} parallel'}) ──")
        print(f"     Running {len(tasks)} tasks with {level} workers...")

        batch = run_concurrent_batch(level, tasks)
        batch_results.append(batch)

        print(f"     ✓ {batch['successes']}/{batch['tasks']} succeeded")
        print(f"       Gen Tokens: {batch['total_gen_tokens']:,}  |  Wall: {batch['wall_time_s']:.1f}s  |  Compute: {batch['compute_time_s']:.1f}s")
        print(f"       Throughput: {batch['throughput_tok_s']:.1f} gen tok/s  |  Avg per-task: {batch['avg_gen_tok_s']:.1f} tok/s")
        print(f"       Speedup:   {batch['speedup_vs_serial']:.2f}x (compute/wall)")
        if batch["per_model"]:
            for m, s in batch["per_model"].items():
                print(f"         {m}: {s['count']} tasks, {s['gen_tokens']} tok, {s['avg_gen_tok_s']} tok/s")
        if batch["failures"] > 0:
            print(f"       ✗ Failed: {batch['failures']} — {', '.join(batch['failed_models'])}")
            for err in batch["error_details"][:3]:
                print(f"         {err['model']}: {err['error'][:100]}")
        print()

    # Summary table
    print("  ╔═════════════════════════════════════════════════════════════════════╗")
    print("  ║   CONCURRENCY SCALING RESULTS                                      ║")
    print("  ╚═════════════════════════════════════════════════════════════════════╝")
    print()
    print(f"  {'Level':>8s} {'Pass':>6s} {'GenTok':>8s} {'Wall(s)':>8s} {'Compute':>8s} {'GenTok/s':>10s} {'WallSpd':>8s} {'ComputeSpd':>11s}")
    print(f"  {'─' * 8} {'─' * 6} {'─' * 8} {'─' * 8} {'─' * 8} {'─' * 10} {'─' * 8} {'─' * 11}")

    serial_wall = batch_results[0]["wall_time_s"] if batch_results else 1
    for b in batch_results:
        label = "serial" if b["concurrency"] == 1 else f"{b['concurrency']}x par"
        wall_speedup = round(serial_wall / b["wall_time_s"], 2) if b["wall_time_s"] > 0 else 0
        print(
            f"  {label:>8s} "
            f"{b['successes']:>4d}/12 "
            f"{b['total_gen_tokens']:>8,} "
            f"{b['wall_time_s']:>8.1f} "
            f"{b['compute_time_s']:>8.1f} "
            f"{b['throughput_tok_s']:>7.1f} t/s "
            f"{wall_speedup:>7.2f}x "
            f"{b['speedup_vs_serial']:>10.2f}x"
        )

    print()

    # Token compression analysis
    if len(batch_results) >= 2:
        serial = batch_results[0]
        best = max(batch_results, key=lambda b: b["throughput_tok_s"])
        print("  ── TOKEN EFFICIENCY ANALYSIS ──")
        print(f"     Serial baseline:      {serial['throughput_tok_s']:.1f} gen tok/s")
        print(f"     Best concurrent:      {best['throughput_tok_s']:.1f} gen tok/s ({best['concurrency']}x parallel)")
        if serial["throughput_tok_s"] > 0:
            improvement = (best["throughput_tok_s"] / serial["throughput_tok_s"] - 1) * 100
            print(f"     Throughput gain:      +{improvement:.1f}%")
        if serial["wall_time_s"] > 0 and best["wall_time_s"] > 0:
            time_saved = serial["wall_time_s"] - best["wall_time_s"]
            pct_saved = (time_saved / serial["wall_time_s"]) * 100
            print(f"     Wall time saved:      {time_saved:.1f}s ({pct_saved:.0f}% reduction)")
        total_tokens_all = sum(b["total_gen_tokens"] for b in batch_results)
        total_wall_all = sum(b["wall_time_s"] for b in batch_results)
        print(f"     Total generated:      {total_tokens_all:,} tokens in {total_wall_all:.1f}s")
        print(f"     Cost:                 $0.00 (all local Ollama)")
        print()

    # Save results
    out_file = Path(".slate_analytics/benchmark_concurrent_r4.json")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    save_data = {
        "benchmark": "concurrent_gpu_r4",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "hardware": "2x RTX 5070 Ti (Blackwell, 16GB each, SCHED_SPREAD)",
        "max_concurrent_gpu_tasks": 4,
        "models": ["slate-fast", "slate-planner", "slate-coder"],
        "concurrency_levels": CONCURRENCY_LEVELS,
        "tasks_per_level": len(QUICK_TASKS),
        "results": [{k: v for k, v in b.items() if k != "results"} for b in batch_results],
        "total_gen_tokens": sum(b["total_gen_tokens"] for b in batch_results),
        "total_wall_time_s": sum(b["wall_time_s"] for b in batch_results),
    }
    out_file.write_text(json.dumps(save_data, indent=2), encoding="utf-8")
    print(f"  Results saved to {out_file}")

    # Grand totals
    grand_gen = sum(b["total_gen_tokens"] for b in batch_results)
    grand_wall = sum(b["wall_time_s"] for b in batch_results)
    total_calls = sum(b["tasks"] for b in batch_results)
    total_success = sum(b["successes"] for b in batch_results)
    print(f"\n  GRAND TOTAL: {total_success}/{total_calls} calls  |  {grand_gen:,} gen tokens  |  {grand_wall:.1f}s  |  $0.00")
    print()


if __name__ == "__main__":
    main()
