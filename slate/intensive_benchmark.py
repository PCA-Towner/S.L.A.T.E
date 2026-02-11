#!/usr/bin/env python3
# Modified: 2026-02-11T12:00:00Z | Author: COPILOT | Change: Intensive local AI benchmark — exercises all models via unified_ai_backend with traffic recording
"""
SLATE Intensive Local AI Benchmark
====================================
Runs diverse inference tasks across all Ollama models through the unified_ai_backend,
recording every call in the traffic data pipeline (TokenCounter + slate_analytics).

Purpose: Generate real traffic data and benchmark local hardware capabilities.

Hardware: 2x RTX 5070 Ti (16GB VRAM each), Intel Core Ultra 9 285K (24C/24T), 64GB DDR5-6000
"""

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

WORKSPACE = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE))

from slate.unified_ai_backend import UnifiedAIBackend, InferenceResult
from slate.token_counter import TokenCounter


# ── Benchmark Task Suites ─────────────────────────────────────────────────────

CODE_GEN_TASKS = [
    "Write a Python function that implements binary search on a sorted list. Include type hints and docstring.",
    "Create a Python class called TaskQueue that implements a priority queue with add(), pop(), peek(), and size() methods.",
    "Write a Python decorator that caches function results with a TTL (time-to-live) expiry.",
    "Implement a Python context manager for database connection pooling with max_connections parameter.",
    "Write a Python async generator that yields batched items from an async iterator.",
]

CLASSIFICATION_TASKS = [
    "Classify this as bug/feature/docs/refactor: 'The dashboard fails to load when GPU temperature exceeds 85C'",
    "Classify this as bug/feature/docs/refactor: 'Add dark mode support to the SLATE dashboard'",
    "Classify this as bug/feature/docs/refactor: 'Update README with new K8s deployment instructions'",
    "Classify this as bug/feature/docs/refactor: 'Extract GPU monitoring into a separate module for reuse'",
    "Classify this as critical/high/medium/low: 'Memory leak in autonomous loop after 48 hours of operation'",
]

PLANNING_TASKS = [
    "Create a 5-step implementation plan for adding WebSocket support to the SLATE dashboard.",
    "Break down the task of migrating from Docker Compose to Kubernetes into ordered subtasks.",
    "Plan a testing strategy for a dual-GPU load balancer. List test categories and specific test cases.",
    "Outline an architecture for a plugin system that supports hot-reloading Python modules at runtime.",
    "Design a rollback strategy for failed K8s deployments with zero-downtime requirements.",
]

ANALYSIS_TASKS = [
    "Analyze the trade-offs between using file-based IPC vs Unix domain sockets for inter-process communication in a local AI system.",
    "Compare REST API vs gRPC for internal microservice communication in a K8s cluster. List 5 pros and cons each.",
    "Evaluate the memory efficiency of append-only JSONL logs vs SQLite for storing inference events at 100+ events/second.",
    "Analyze the security implications of running AI inference on localhost:11434 without authentication.",
    "Compare the compute efficiency of running 3B, 7B, and 12B language models on a 16GB VRAM GPU.",
]

SUMMARIZATION_TASKS = [
    "Summarize in 2 sentences: SLATE is a local-first AI agent orchestration framework that coordinates multiple AI providers (Ollama, Claude, Gemini, Copilot) across dual GPUs. It uses Kubernetes for container orchestration, ChromaDB for vector storage, and a self-hosted GitHub Actions runner for CI/CD. The system enforces security through ActionGuard, SDK Source Guard, and PII scanning. All operations are bound to localhost only.",
    "Summarize the key differences between horizontal and vertical scaling for GPU inference workloads in 3 bullet points.",
    "In one paragraph, explain why local-first AI inference is preferred over cloud APIs for development workflows.",
    "Summarize the SOLID principles and how they apply to AI agent architecture in 100 words or less.",
    "Condense this into a one-line commit message: Fixed the dual-GPU load balancer to correctly route slate-fast to GPU 1 and slate-coder to GPU 0 based on VRAM requirements and thermal headroom.",
]

# Model assignments (which models get which tasks)
MODEL_TASK_MAP = {
    "slate-coder": ("code_generation", CODE_GEN_TASKS),
    "slate-fast": ("classification", CLASSIFICATION_TASKS),
    "slate-planner": ("planning", PLANNING_TASKS),
    "mistral-nemo": ("analysis", ANALYSIS_TASKS),
    "mistral": ("analysis", ANALYSIS_TASKS[:3]),
    "llama3.2:3b": ("classification", CLASSIFICATION_TASKS[:3]),
    "llama3.2": ("classification", SUMMARIZATION_TASKS[:3]),
    "phi": ("classification", SUMMARIZATION_TASKS),
    "llama2": ("analysis", ANALYSIS_TASKS[:3]),
    # codellama:13b excluded — known broken (0 tok/s)
    # nomic-embed-text excluded — embedding model, not generative
}


def run_benchmark():
    """Run intensive benchmark across all models."""
    backend = UnifiedAIBackend()
    counter = TokenCounter()

    print(f"\n{'='*70}")
    print(f"  SLATE INTENSIVE LOCAL AI BENCHMARK")
    print(f"  Started: {datetime.now(timezone.utc).isoformat()}")
    print(f"  Hardware: 2x RTX 5070 Ti (16GB each) + Core Ultra 9 285K")
    print(f"  Models: {len(MODEL_TASK_MAP)} generative models")
    total_tasks = sum(len(tasks) for _, tasks in MODEL_TASK_MAP.values())
    print(f"  Tasks: {total_tasks} inference calls")
    print(f"{'='*70}\n")

    results = []
    total_tokens = 0
    total_duration_ms = 0
    total_calls = 0
    errors = 0

    for model, (task_type, tasks) in MODEL_TASK_MAP.items():
        print(f"\n  ── {model} ({task_type}) ──")
        model_tokens = 0
        model_duration = 0

        for i, task in enumerate(tasks):
            start = time.perf_counter()
            result = backend.execute(
                task=task,
                provider_override="ollama",
                model_override=model,
                max_tokens=512,
                temperature=0.7,
            )
            elapsed_ms = (time.perf_counter() - start) * 1000

            total_calls += 1
            tok = result.tokens or 0
            dur = result.duration_ms or elapsed_ms

            entry = {
                "model": model,
                "task_type": task_type,
                "task_num": i + 1,
                "success": result.success,
                "tokens": tok,
                "duration_ms": round(dur, 1),
                "tok_per_sec": round((tok / dur) * 1000, 1) if dur > 0 and tok > 0 else 0,
                "response_len": len(result.response),
            }
            results.append(entry)

            if result.success:
                total_tokens += tok
                total_duration_ms += dur
                model_tokens += tok
                model_duration += dur
                status = "OK"
                tps = entry["tok_per_sec"]
                print(f"    [{i+1}/{len(tasks)}] {status} | {tok:>5} tok | {dur:>7.0f}ms | {tps:>6.1f} tok/s | {len(result.response):>5} chars")
            else:
                errors += 1
                print(f"    [{i+1}/{len(tasks)}] FAIL | {result.error[:60]}")

        # Per-model summary
        if model_duration > 0:
            avg_tps = (model_tokens / model_duration) * 1000
            print(f"    ── {model}: {model_tokens} tokens, {model_duration/1000:.1f}s, avg {avg_tps:.1f} tok/s")

    # ── Final Summary ──────────────────────────────────────────────────────
    elapsed_total = total_duration_ms / 1000 if total_duration_ms > 0 else 0.001
    avg_tps_overall = (total_tokens / total_duration_ms) * 1000 if total_duration_ms > 0 else 0

    print(f"\n{'='*70}")
    print(f"  BENCHMARK RESULTS")
    print(f"{'='*70}")
    print(f"  Total calls:       {total_calls}")
    print(f"  Successful:        {total_calls - errors}")
    print(f"  Failed:            {errors}")
    print(f"  Total tokens:      {total_tokens:,}")
    print(f"  Total duration:    {elapsed_total:.1f}s")
    print(f"  Avg throughput:    {avg_tps_overall:.1f} tok/s")
    print(f"  Cost:              $0.00 (all local inference)")
    print(f"{'='*70}")

    # Per-model summary table
    print(f"\n  {'Model':<20} {'Calls':>6} {'Tokens':>8} {'Avg tok/s':>10} {'Avg ms':>8}")
    print(f"  {'─'*56}")
    model_stats = {}
    for r in results:
        m = r["model"]
        if m not in model_stats:
            model_stats[m] = {"calls": 0, "tokens": 0, "duration": 0, "success": 0}
        model_stats[m]["calls"] += 1
        if r["success"]:
            model_stats[m]["tokens"] += r["tokens"]
            model_stats[m]["duration"] += r["duration_ms"]
            model_stats[m]["success"] += 1

    for m, s in sorted(model_stats.items(), key=lambda x: -x[1]["tokens"]):
        avg_tps = (s["tokens"] / s["duration"]) * 1000 if s["duration"] > 0 else 0
        avg_ms = s["duration"] / s["success"] if s["success"] > 0 else 0
        print(f"  {m:<20} {s['calls']:>6} {s['tokens']:>8,} {avg_tps:>10.1f} {avg_ms:>8.0f}")

    # TokenCounter session stats
    print(f"\n  ── Token Counter Session ──")
    session = counter.get_session_stats()
    print(f"  Session tokens:    {session.get('total_tokens', 0):,}")
    print(f"  Session calls:     {session.get('inference_calls', 0)}")
    print(f"  Current tok/s:     {session.get('current_tps', 0)}")
    print(f"  Energy cost:       ${session.get('energy_cost_usd', 0):.4f}")

    # Save results
    results_path = WORKSPACE / ".slate_analytics" / "benchmark_results.json"
    results_path.parent.mkdir(parents=True, exist_ok=True)
    benchmark_data = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "hardware": "2x RTX 5070 Ti + Core Ultra 9 285K + 64GB DDR5",
        "total_calls": total_calls,
        "total_tokens": total_tokens,
        "total_duration_s": round(elapsed_total, 1),
        "avg_tps": round(avg_tps_overall, 1),
        "errors": errors,
        "cost_usd": 0.00,
        "model_stats": {m: {
            "calls": s["calls"],
            "tokens": s["tokens"],
            "avg_tps": round((s["tokens"] / s["duration"]) * 1000, 1) if s["duration"] > 0 else 0,
        } for m, s in model_stats.items()},
        "results": results,
    }
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(benchmark_data, f, indent=2)
    print(f"\n  Results saved: {results_path}")
    print(f"  Completed: {datetime.now(timezone.utc).isoformat()}\n")

    return benchmark_data


if __name__ == "__main__":
    run_benchmark()
