# Modified: 2026-02-11T06:45:00Z | Author: COPILOT | Change: Create concurrent GPU benchmark — parallel inference across dual RTX 5070 Ti
# Modified: 2026-02-12T22:30:00Z | Author: COPILOT | Change: Fix benchmark — use only 3 SLATE models, direct Ollama API, sane concurrency [1,2,3,4]
# Modified: 2026-02-12T23:00:00Z | Author: COPILOT | Change: Fix freeze — shorter timeouts, proper stdout flushing, graceful error handling
"""
SLATE Concurrent GPU Benchmark (Round 4)
=========================================
Direct Ollama HTTP API benchmark. 3 SLATE models only.
Concurrency levels 1→4. No unified_ai_backend overhead.
"""

import json
import os
import subprocess
import time
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parent.parent
os.chdir(WORKSPACE)

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
TASK_TIMEOUT = 60  # seconds per task


def log(msg: str):
    """Print with immediate flush."""
    print(msg, flush=True)


# ── Benchmark Tasks ──────────────────────────────────────────────────────────
QUICK_TASKS = [
    ("slate-coder", "code_gen", "Write a Python decorator that retries on exception. Just code."),
    ("slate-coder", "code_gen", "Write a Python context manager for timing code blocks. Just code."),
    ("slate-coder", "code_gen", "Write a Python generator for fibonacci numbers. Just code."),
    ("slate-coder", "code_gen", "Write a thread-safe counter class in Python. Just code."),
    ("slate-planner", "planning", "List 5 steps for a CI/CD pipeline. Bullet points only."),
    ("slate-planner", "planning", "Outline a local AI orchestration architecture. 5 bullets."),
    ("slate-planner", "planning", "Plan a database migration strategy. 5 steps."),
    ("slate-planner", "planning", "Design a caching strategy for 10K RPM API. 5 bullets."),
    ("slate-fast", "classify", "Classify as bug/feature/docs: 'Login button not responding'. One word."),
    ("slate-fast", "classify", "Classify as bug/feature/docs: 'Add dark mode'. One word."),
    ("slate-fast", "classify", "Classify as bug/feature/docs: 'Update API docs'. One word."),
    ("slate-fast", "classify", "Classify as bug/feature/docs: 'GPU memory leak'. One word."),
]


def ollama_generate(model: str, prompt: str, num_predict: int = 256) -> dict:
    """Single Ollama HTTP call. Returns raw response dict or raises."""
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"num_predict": num_predict, "temperature": 0.7},
    }).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL, data=payload,
        headers={"Content-Type": "application/json"}, method="POST",
    )
    with urllib.request.urlopen(req, timeout=TASK_TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_single_task(model: str, task_type: str, prompt: str, task_id: int) -> dict:
    """Execute a single inference task via direct Ollama HTTP API."""
    start = time.perf_counter()
    try:
        data = ollama_generate(model, prompt, num_predict=256)
        elapsed = time.perf_counter() - start
        gen_tokens = data.get("eval_count", 0)
        prompt_tokens = data.get("prompt_eval_count", 0)
        eval_ns = data.get("eval_duration", 0)
        prompt_ns = data.get("prompt_eval_duration", 0)
        gen_tok_s = round(gen_tokens / (eval_ns / 1e9), 1) if eval_ns > 0 else 0
        prompt_tok_s = round(prompt_tokens / (prompt_ns / 1e9), 1) if prompt_ns > 0 else 0
        return {
            "task_id": task_id, "model": model, "task_type": task_type,
            "gen_tokens": gen_tokens, "prompt_tokens": prompt_tokens,
            "total_tokens": gen_tokens + prompt_tokens,
            "duration_s": round(elapsed, 3),
            "gen_tok_s": gen_tok_s, "prompt_tok_s": prompt_tok_s,
            "success": True, "error": None,
        }
    except Exception:
        elapsed = time.perf_counter() - start
        return {
            "task_id": task_id, "model": model, "task_type": task_type,
            "gen_tokens": 0, "prompt_tokens": 0, "total_tokens": 0,
            "duration_s": round(elapsed, 3),
            "gen_tok_s": 0, "prompt_tok_s": 0,
            "success": False, "error": "Internal server error"[:150],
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
    log("")
    log("  ╔═══════════════════════════════════════════════════════════════════════╗")
    log("  ║   S.L.A.T.E. CONCURRENT GPU BENCHMARK (Round 4)                     ║")
    log("  ║   Dual RTX 5070 Ti • SCHED_SPREAD • Direct Ollama API               ║")
    log("  ║   3 SLATE Models Only • MAX_CONCURRENT_GPU_TASKS=4                   ║")
    log("  ╚═══════════════════════════════════════════════════════════════════════╝")
    log("")

    # Quick connectivity check
    log("  ── Checking Ollama ──")
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=5) as r:
            tags = json.loads(r.read().decode("utf-8"))
            models = [m["name"] for m in tags.get("models", [])]
            slate_models = [m for m in models if m.startswith("slate-")]
            log(f"     Ollama OK — {len(models)} models, SLATE: {slate_models}")
    except Exception as e:
        log(f"     FATAL: Ollama unreachable — {e}")
        return
    log("")

    # Pre-warm each model with a tiny 1-token generation
    log("  ── Pre-warming SLATE models ──")
    for model in ["slate-fast", "slate-planner", "slate-coder"]:
        log(f"     Loading {model}...")
        t0 = time.perf_counter()
        try:
            ollama_generate(model, "hi", num_predict=1)
            log(f"     {model} ready ({time.perf_counter() - t0:.1f}s)")
        except Exception as e:
            log(f"     {model} FAILED ({time.perf_counter() - t0:.1f}s): {e}")
    log("")

    # GPU state after warmup
    log("  ── GPU State After Warmup ──")
    try:
        nv = subprocess.run(
            ["nvidia-smi", "--query-gpu=index,memory.used,memory.total,memory.free,utilization.gpu",
             "--format=csv,noheader"],
            capture_output=True, text=True, timeout=5,
        )
        for line in nv.stdout.strip().split("\n"):
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 5:
                log(f"     GPU {parts[0]}: {parts[1]} used / {parts[2]} total | {parts[3]} free | {parts[4]} util")
    except Exception:
        log("     (nvidia-smi unavailable)")
    log("")

    # Run benchmark levels
    CONCURRENCY_LEVELS = [1, 2, 3, 4]
    batch_results = []

    for level in CONCURRENCY_LEVELS:
        tasks = list(QUICK_TASKS)
        log(f"  ── Concurrency={level} ({'serial' if level == 1 else f'{level} parallel'}) — {len(tasks)} tasks ──")

        batch = run_concurrent_batch(level, tasks)
        batch_results.append(batch)

        log(f"     Pass: {batch['successes']}/{batch['tasks']}")
        log(f"     GenTok: {batch['total_gen_tokens']:,}  Wall: {batch['wall_time_s']:.1f}s  Compute: {batch['compute_time_s']:.1f}s")
        log(f"     Throughput: {batch['throughput_tok_s']:.1f} gen tok/s  AvgPerTask: {batch['avg_gen_tok_s']:.1f} tok/s")
        log(f"     Speedup: {batch['speedup_vs_serial']:.2f}x (compute/wall)")
        if batch["per_model"]:
            for m, s in batch["per_model"].items():
                log(f"       {m}: {s['count']} tasks, {s['gen_tokens']} tok, {s['avg_gen_tok_s']} tok/s")
        if batch["failures"] > 0:
            log(f"     FAIL: {batch['failures']} — {', '.join(batch['failed_models'])}")
            for err in batch["error_details"][:2]:
                log(f"       {err['model']}: {err['error'][:80]}")
        log("")

    # Summary table
    log("  ╔═════════════════════════════════════════════════════════════════════╗")
    log("  ║   CONCURRENCY SCALING RESULTS                                      ║")
    log("  ╚═════════════════════════════════════════════════════════════════════╝")
    log("")
    log(f"  {'Level':>8s} {'Pass':>6s} {'GenTok':>8s} {'Wall':>7s} {'Compute':>8s} {'Tok/s':>8s} {'WallSpd':>8s} {'CmpSpd':>8s}")
    log(f"  {'─' * 8} {'─' * 6} {'─' * 8} {'─' * 7} {'─' * 8} {'─' * 8} {'─' * 8} {'─' * 8}")

    serial_wall = batch_results[0]["wall_time_s"] if batch_results else 1
    for b in batch_results:
        label = "serial" if b["concurrency"] == 1 else f"{b['concurrency']}x par"
        wall_spd = round(serial_wall / b["wall_time_s"], 2) if b["wall_time_s"] > 0 else 0
        log(
            f"  {label:>8s} "
            f"{b['successes']:>3d}/12 "
            f"{b['total_gen_tokens']:>8,} "
            f"{b['wall_time_s']:>6.1f}s "
            f"{b['compute_time_s']:>7.1f}s "
            f"{b['throughput_tok_s']:>6.1f}t/s "
            f"{wall_spd:>6.2f}x "
            f"{b['speedup_vs_serial']:>6.2f}x"
        )
    log("")

    # Token efficiency analysis
    if len(batch_results) >= 2:
        serial = batch_results[0]
        best = max(batch_results, key=lambda b: b["throughput_tok_s"])
        log("  ── TOKEN EFFICIENCY ANALYSIS ──")
        log(f"     Serial baseline:   {serial['throughput_tok_s']:.1f} gen tok/s")
        log(f"     Best concurrent:   {best['throughput_tok_s']:.1f} gen tok/s ({best['concurrency']}x)")
        if serial["throughput_tok_s"] > 0:
            gain = (best["throughput_tok_s"] / serial["throughput_tok_s"] - 1) * 100
            log(f"     Throughput gain:   +{gain:.1f}%")
        if serial["wall_time_s"] > 0 and best["wall_time_s"] > 0:
            saved = serial["wall_time_s"] - best["wall_time_s"]
            pct = (saved / serial["wall_time_s"]) * 100
            log(f"     Wall time saved:   {saved:.1f}s ({pct:.0f}% reduction)")
        tot_tok = sum(b["total_gen_tokens"] for b in batch_results)
        tot_wall = sum(b["wall_time_s"] for b in batch_results)
        log(f"     Total generated:   {tot_tok:,} tokens in {tot_wall:.1f}s")
        log(f"     Cost:              $0.00 (all local)")
        log("")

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
    log(f"  Saved: {out_file}")

    grand_gen = sum(b["total_gen_tokens"] for b in batch_results)
    grand_wall = sum(b["wall_time_s"] for b in batch_results)
    total_ok = sum(b["successes"] for b in batch_results)
    log(f"\n  TOTAL: {total_ok}/48 calls | {grand_gen:,} gen tokens | {grand_wall:.1f}s | $0.00")
    log("")


if __name__ == "__main__":
    main()
