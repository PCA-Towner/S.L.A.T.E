# Modified: 2026-02-11T06:45:00Z | Author: COPILOT | Change: Create concurrent GPU benchmark — parallel inference across dual RTX 5070 Ti
"""
SLATE Concurrent GPU Benchmark (Round 3)
=========================================
Exercises both RTX 5070 Ti GPUs simultaneously with parallel inference.
Tests concurrency levels 1→8 to find the throughput sweet spot.

All calls go through unified_ai_backend.execute() with task_type override,
recording traffic to both TokenCounter JSONL and slate_analytics daily JSON.
"""

import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

# Ensure workspace root is on path
WORKSPACE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORKSPACE))
os.chdir(WORKSPACE)

from slate.unified_ai_backend import UnifiedAIBackend


# ── Benchmark Tasks ──────────────────────────────────────────────────────────

# Quick tasks (~50-200 tokens each) to maximize throughput measurement
QUICK_TASKS = [
    ("slate-coder", "code_generation", "Write a Python decorator that retries a function on exception. Just the code."),
    ("slate-coder", "code_generation", "Write a Python context manager for timing code blocks. Just the code."),
    ("slate-coder", "code_generation", "Write a Python generator that yields fibonacci numbers. Just the code."),
    ("slate-coder", "code_generation", "Write a Python class for a thread-safe counter with increment/decrement/get. Just the code."),
    ("slate-planner", "planning", "List 5 steps to implement a CI/CD pipeline for a Python project. Be concise."),
    ("slate-planner", "planning", "Outline the architecture for a local AI agent orchestration system. Brief bullet points."),
    ("slate-planner", "planning", "Plan a database migration strategy for a high-traffic web app. Be concise."),
    ("slate-planner", "planning", "Design a caching strategy for an API with 10K RPM. Brief outline."),
    ("slate-fast", "classification", "Classify this as bug/feature/docs: 'The login button does not respond when clicked'"),
    ("slate-fast", "classification", "Classify this as bug/feature/docs: 'Add dark mode support to the dashboard'"),
    ("slate-fast", "classification", "Classify this as bug/feature/docs: 'Update API reference documentation'"),
    ("slate-fast", "classification", "Classify this as bug/feature/docs: 'GPU memory leak after 1000 inferences'"),
    ("phi", "analysis", "Explain the difference between async and threading in Python. Be brief."),
    ("phi", "analysis", "What are the tradeoffs between REST and gRPC for microservices? Brief answer."),
    ("mistral", "analysis", "Explain container orchestration with Kubernetes in 3 sentences."),
    ("mistral", "analysis", "What is the CAP theorem? Explain in 2 sentences."),
    ("llama2", "analysis", "Explain CUDA unified memory in 2 sentences."),
    ("llama2", "analysis", "What is zero-copy memory? Brief explanation."),
    ("codellama:13b", "code_generation", "Write a Python function to check if a string is a valid IPv4 address. Just code."),
    ("codellama:13b", "code_generation", "Write a Python function to merge two sorted lists. Just code."),
    ("mistral-nemo-8k", "analysis", "Explain transformer attention mechanism in 3 sentences."),
    ("mistral-nemo-8k", "analysis", "What is gradient checkpointing? Brief explanation."),
    ("llama3.2:3b", "classification", "Is this positive or negative sentiment: 'The new GPU is blazing fast but overheats quickly'"),
    ("llama3.2:3b", "classification", "Is this a question or statement: 'How does SLATE handle dual-GPU inference'"),
]


def run_single_task(backend: UnifiedAIBackend, model: str, task_type: str, prompt: str, task_id: int) -> dict:
    """Execute a single inference task and return metrics."""
    start = time.perf_counter()
    try:
        result = backend.execute(
            task=prompt,
            provider_override="ollama",
            model_override=model,
            max_tokens=512,
            temperature=0.7,
            task_type=task_type,
        )
        elapsed = time.perf_counter() - start
        if result.success:
            return {
                "task_id": task_id,
                "model": model,
                "task_type": task_type,
                "tokens": result.tokens,
                "duration_s": round(elapsed, 3),
                "tok_s": round(result.tokens / elapsed, 1) if elapsed > 0 else 0,
                "success": True,
                "error": None,
            }
        else:
            return {
                "task_id": task_id,
                "model": model,
                "task_type": task_type,
                "tokens": 0,
                "duration_s": round(elapsed, 3),
                "tok_s": 0,
                "success": False,
                "error": result.error,
            }
    except Exception as e:
        elapsed = time.perf_counter() - start
        return {
            "task_id": task_id,
            "model": model,
            "task_type": task_type,
            "tokens": 0,
            "duration_s": round(elapsed, 3),
            "tok_s": 0,
            "success": False,
            "error": str(e),
        }


def run_concurrent_batch(backend: UnifiedAIBackend, concurrency: int,
                         tasks: list[tuple[str, str, str]]) -> dict:
    """Run tasks at a given concurrency level and return aggregate metrics."""
    results = []
    batch_start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = {}
        for i, (model, task_type, prompt) in enumerate(tasks):
            f = pool.submit(run_single_task, backend, model, task_type, prompt, i)
            futures[f] = i

        for f in as_completed(futures):
            results.append(f.result())

    batch_elapsed = time.perf_counter() - batch_start

    successes = [r for r in results if r["success"]]
    failures = [r for r in results if not r["success"]]
    total_tokens = sum(r["tokens"] for r in successes)
    total_compute = sum(r["duration_s"] for r in successes)

    return {
        "concurrency": concurrency,
        "tasks": len(tasks),
        "successes": len(successes),
        "failures": len(failures),
        "total_tokens": total_tokens,
        "wall_time_s": round(batch_elapsed, 2),
        "compute_time_s": round(total_compute, 2),
        "throughput_tok_s": round(total_tokens / batch_elapsed, 1) if batch_elapsed > 0 else 0,
        "avg_task_tok_s": round(
            sum(r["tok_s"] for r in successes) / len(successes), 1
        ) if successes else 0,
        "speedup_vs_serial": round(total_compute / batch_elapsed, 2) if batch_elapsed > 0 else 0,
        "failed_models": list(set(r["model"] for r in failures)),
        "results": results,
    }


def main():
    print()
    print("  ╔═══════════════════════════════════════════════════════════════════════╗")
    print("  ║   S.L.A.T.E. CONCURRENT GPU BENCHMARK (Round 3)                     ║")
    print("  ║   Dual RTX 5070 Ti • SCHED_SPREAD • Parallel Inference               ║")
    print("  ╚═══════════════════════════════════════════════════════════════════════╝")
    print()

    backend = UnifiedAIBackend()

    # Test concurrency levels: 1, 2, 4, 6, 8
    CONCURRENCY_LEVELS = [1, 2, 4, 6]
    batch_results = []

    for level in CONCURRENCY_LEVELS:
        # Use all tasks for each concurrency level
        tasks = [(m, t, p) for m, t, p in QUICK_TASKS]

        print(f"  ── Concurrency Level {level} ({'serial' if level == 1 else f'{level} parallel'}) ──")
        print(f"     Running {len(tasks)} tasks with {level} workers...")

        batch = run_concurrent_batch(backend, level, tasks)
        batch_results.append(batch)

        print(f"     ✓ {batch['successes']}/{batch['tasks']} succeeded")
        print(f"       Tokens: {batch['total_tokens']:,}  |  Wall: {batch['wall_time_s']:.1f}s  |  Compute: {batch['compute_time_s']:.1f}s")
        print(f"       Throughput: {batch['throughput_tok_s']:.1f} tok/s  |  Speedup: {batch['speedup_vs_serial']:.2f}x")
        if batch["failures"] > 0:
            print(f"       ✗ Failed models: {', '.join(batch['failed_models'])}")
        print()

    # Summary table
    print("  ╔═════════════════════════════════════════════════════════════════════╗")
    print("  ║   CONCURRENCY SCALING RESULTS                                      ║")
    print("  ╚═════════════════════════════════════════════════════════════════════╝")
    print()
    print(f"  {'Concurrency':>12s} {'Pass/Total':>11s} {'Tokens':>8s} {'Wall(s)':>8s} {'Compute(s)':>11s} {'Throughput':>11s} {'Speedup':>8s}")
    print(f"  {'─' * 12} {'─' * 11} {'─' * 8} {'─' * 8} {'─' * 11} {'─' * 11} {'─' * 8}")

    serial_wall = batch_results[0]["wall_time_s"] if batch_results else 1
    for b in batch_results:
        label = "serial" if b["concurrency"] == 1 else f"{b['concurrency']}x parallel"
        wall_speedup = round(serial_wall / b["wall_time_s"], 2) if b["wall_time_s"] > 0 else 0
        print(
            f"  {label:>12s} "
            f"{b['successes']:>4d}/{b['tasks']:<4d}  "
            f"{b['total_tokens']:>8,} "
            f"{b['wall_time_s']:>8.1f} "
            f"{b['compute_time_s']:>11.1f} "
            f"{b['throughput_tok_s']:>8.1f} t/s "
            f"{wall_speedup:>7.2f}x"
        )

    print()

    # Save results
    out_file = Path(".slate_analytics/benchmark_concurrent_results.json")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    save_data = {
        "benchmark": "concurrent_gpu_r3",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "hardware": "2x RTX 5070 Ti (Blackwell, 16GB each, SCHED_SPREAD)",
        "concurrency_levels": CONCURRENCY_LEVELS,
        "tasks_per_level": len(QUICK_TASKS),
        "results": [{k: v for k, v in b.items() if k != "results"} for b in batch_results],
        "total_tokens": sum(b["total_tokens"] for b in batch_results),
        "total_wall_time_s": sum(b["wall_time_s"] for b in batch_results),
    }
    out_file.write_text(json.dumps(save_data, indent=2), encoding="utf-8")
    print(f"  Results saved to {out_file}")

    # Grand totals
    grand_tokens = sum(b["total_tokens"] for b in batch_results)
    grand_wall = sum(b["wall_time_s"] for b in batch_results)
    total_calls = sum(b["tasks"] for b in batch_results)
    total_success = sum(b["successes"] for b in batch_results)
    print(f"\n  GRAND TOTAL: {total_success}/{total_calls} calls  |  {grand_tokens:,} tokens  |  {grand_wall:.1f}s  |  $0.00")
    print()


if __name__ == "__main__":
    main()
