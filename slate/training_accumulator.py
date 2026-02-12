#!/usr/bin/env python3
"""SLATE Training Data Accumulator — Generates diverse training pairs at scale.
# Modified: 2026-02-11T09:30:00Z | Author: COPILOT | Change: Initial training accumulator — diverse prompt generation, batch dispatch, progress tracking

Generates training data for fine-tuning SLATE models by dispatching diverse
prompts through the SubagentRouter. Each run produces ~50-80 usable training
pairs across all task types.

Usage:
    python slate/training_accumulator.py --run             # Generate one batch (~60 pairs)
    python slate/training_accumulator.py --run --batches 5  # 5 batches (~300 pairs)
    python slate/training_accumulator.py --status           # Show progress toward 1000 target
    python slate/training_accumulator.py --export           # Export usable pairs as training JSONL
"""

import json
import os
import random
import sys
import time
from typing import Any
from pathlib import Path

WORKSPACE = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, str(WORKSPACE))

from slate.subagent_router import SubagentRouter

TARGET_PAIRS = 1000

# ═══════════════════════════════════════════════════════════════════
# PROMPT TEMPLATES — Diverse prompts for each task type
# Each template has {slot} placeholders filled with random components
# ═══════════════════════════════════════════════════════════════════

CLASSIFY_PROMPTS = [
    "Fix the {component} crash when {action}",
    "Add unit tests for the {component} module",
    "Implement {feature} for the dashboard",
    "Deploy the {component} service to Kubernetes",
    "Document the {component} API endpoints",
    "Design the architecture for {feature}",
    "Debug the memory leak in {component}",
    "Write integration tests for {feature}",
    "Create a {feature} configuration parser",
    "Ship the {component} hotfix to production",
    "Update the README with {feature} usage examples",
    "Analyze performance bottlenecks in {component}",
    "Patch the security vulnerability in {component}",
    "Validate that {feature} passes all edge cases",
    "Build a CLI wrapper for {component}",
    "Release version 2.0 of {component}",
    "Refactor {component} to use async patterns",
    "Plan the migration from {component} to {feature}",
    "Resolve the race condition in {component}",
    "Verify {component} works with dual-GPU setup",
]

PLAN_PROMPTS = [
    "Add {feature} to the {component} service",
    "Migrate {component} from monolith to microservices",
    "Implement caching for the {component} API",
    "Set up CI/CD pipeline for {component}",
    "Add observability (logging, metrics, tracing) to {component}",
    "Design a plugin system for {feature}",
    "Implement role-based access control for {component}",
    "Create an automated rollback system for {component}",
    "Add WebSocket support to {component}",
    "Build a batch processing pipeline for {feature}",
]

CODE_PROMPTS = [
    "Write a Python function called {func_name} that {func_desc}",
    "Create a Python class called {class_name} that {class_desc}",
    "Write a decorator called {func_name} that {func_desc}",
    "Implement a context manager for {func_desc}",
    "Write a generator function that {func_desc}",
]

SUMMARIZE_PROMPTS = [
    "The {component} module in SLATE handles {feature}. It processes incoming requests through a pipeline of validators, transformers, and dispatchers. Each stage can be configured independently via the slate.config.yaml file. The module supports both synchronous and asynchronous execution modes, with automatic fallback when GPU resources are unavailable. Performance metrics are collected at each stage and exported to Prometheus for monitoring.",
    "SLATE's {component} system uses a {feature} architecture. Requests are classified by slate-fast (3B model) in under 50ms, then routed to the appropriate handler. The system processes approximately 1000 tasks per hour on dual RTX 5070 Ti GPUs. Error recovery is handled by the integrated autonomous loop, which retries failed tasks with exponential backoff and logs all outcomes to JSONL for training data collection.",
    "The {feature} implementation in SLATE v3.0 provides automatic {component} management. It monitors resource utilization across both GPUs, dynamically rebalances workloads when one GPU exceeds 80% memory usage, and preloads frequently-used models into VRAM. The system integrates with Kubernetes horizontal pod autoscaling for production deployments.",
]

REVIEW_PROMPTS = [
    "def {func_name}(items, n):\n    result = []\n    for i in range(len(items)):\n        if items[i] > n:\n            result.append(items[i])\n    return result",
    "class {class_name}:\n    def __init__(self):\n        self.data = {{}}\n    def add(self, key, value):\n        self.data[key] = value\n    def get(self, key):\n        return self.data[key]",
    "def {func_name}(path):\n    f = open(path, 'r')\n    data = f.read()\n    return json.loads(data)",
    "async def {func_name}(url):\n    response = await fetch(url)\n    if response.status == 200:\n        return response.json()\n    return None",
]

# Slot fillers for template substitution
COMPONENTS = [
    "GPU manager", "workflow manager", "dashboard", "runner", "orchestrator",
    "autonomous loop", "copilot bridge", "analytics", "benchmark", "router",
    "chromadb", "model trainer", "instruction controller", "security audit",
    "token counter", "energy scheduler", "permission gate", "agent registry",
]

FEATURES = [
    "dual-GPU load balancing", "real-time metrics", "auto-scaling",
    "rate limiting", "request batching", "model preloading", "health checks",
    "error recovery", "JSONL logging", "training data capture",
    "semantic search", "vector indexing", "prompt caching", "token metering",
    "configuration hot-reload", "graceful shutdown", "connection pooling",
]

FUNC_NAMES = [
    "retry_with_backoff", "validate_config", "parse_response", "compute_hash",
    "rate_limit", "batch_process", "filter_valid", "merge_results",
    "health_check", "warmup_models", "count_tokens", "format_output",
]

FUNC_DESCS = [
    "retries a function up to N times with exponential backoff",
    "validates a dictionary against a JSON schema",
    "parses an HTTP response and extracts the JSON body",
    "computes a SHA-256 hash of the input string",
    "limits calls to N per second using a token bucket",
    "processes items in batches of size N",
    "filters a list keeping only items that match a predicate",
    "merges two dictionaries with conflict resolution",
    "checks if a service at the given URL is healthy",
    "sends a warmup request to pre-load a model",
    "counts tokens in a string using a simple whitespace tokenizer",
    "formats structured data as a markdown table",
]

CLASS_NAMES = ["TaskQueue", "ModelPool", "ConfigStore", "MetricsCollector",
               "RequestBatcher", "CacheManager", "EventBus", "RateLimiter"]

CLASS_DESCS = [
    "manages a priority queue of tasks with timeout support",
    "maintains a pool of pre-loaded models with LRU eviction",
    "stores and retrieves configuration with file-watching for changes",
    "collects and aggregates metrics with periodic flush to disk",
    "batches incoming requests by time window or count threshold",
    "provides an in-memory LRU cache with TTL expiration",
    "implements a publish-subscribe event system with async handlers",
    "enforces rate limits using sliding window counters",
]


def _fill(template: str) -> str:
    """Fill template slots with random components."""
    return template.format(
        component=random.choice(COMPONENTS),
        feature=random.choice(FEATURES),
        func_name=random.choice(FUNC_NAMES),
        func_desc=random.choice(FUNC_DESCS),
        class_name=random.choice(CLASS_NAMES),
        class_desc=random.choice(CLASS_DESCS),
        action=random.choice(["processing large batches", "handling concurrent requests",
                               "loading models", "parsing config", "connecting to GPU"]),
    )


def generate_batch(router: SubagentRouter, batch_size: int = 60) -> dict:
    """Generate one batch of diverse training pairs.

    Distribution:
      - 30% classify (18 prompts)
      - 20% plan (12 prompts)
      - 25% code (15 prompts)
      - 15% summarize (9 prompts)
      - 10% review (6 prompts)
    """
    counts = {
        "classify": max(1, int(batch_size * 0.30)),
        "plan": max(1, int(batch_size * 0.20)),
        "code": max(1, int(batch_size * 0.25)),
        "summarize": max(1, int(batch_size * 0.15)),
        "review": max(1, int(batch_size * 0.10)),
    }

    results: dict[str, Any] = {"dispatched": 0, "errors": 0, "by_type": {}}
    start = time.perf_counter()

    for task_type, count in counts.items():
        success = 0
        for _ in range(count):
            try:
                if task_type == "classify":
                    prompt = _fill(random.choice(CLASSIFY_PROMPTS))
                    router.classify(prompt)

                elif task_type == "plan":
                    prompt = _fill(random.choice(PLAN_PROMPTS))
                    router.plan(prompt, num_steps=random.choice([3, 4, 5]))

                elif task_type == "code":
                    prompt = _fill(random.choice(CODE_PROMPTS))
                    router.generate(prompt, max_tokens=400)

                elif task_type == "summarize":
                    prompt = _fill(random.choice(SUMMARIZE_PROMPTS))
                    router.summarize(prompt)

                elif task_type == "review":
                    prompt = _fill(random.choice(REVIEW_PROMPTS))
                    router.review(prompt, context="SLATE project code")

                success += 1
                results["dispatched"] += 1
            except Exception as e:
                results["errors"] += 1

        results["by_type"][task_type] = success

    results["elapsed_s"] = round(time.perf_counter() - start, 2)
    return results


def show_status():
    """Show training data progress."""
    stats = SubagentRouter.get_log_stats()
    total = stats.get("total_dispatches", 0)
    usable = stats.get("usable_training_pairs", 0)
    ratio = stats.get("usable_ratio", 0)
    by_type = stats.get("by_type", {})
    by_model = stats.get("by_model", {})

    print("=" * 60)
    print("  SLATE Training Data Status")
    print("=" * 60)
    print(f"  Total dispatches:      {total}")
    print(f"  Usable training pairs: {usable}")
    print(f"  Usable ratio:          {ratio:.0%}")
    print(f"  Target:                {TARGET_PAIRS}")
    print(f"  Progress:              {usable}/{TARGET_PAIRS} ({usable/TARGET_PAIRS:.0%})")
    print(f"  Remaining:             {max(0, TARGET_PAIRS - usable)}")

    pbar_len = 40
    filled = int(pbar_len * min(usable / TARGET_PAIRS, 1.0))
    bar = "█" * filled + "░" * (pbar_len - filled)
    print(f"  [{bar}]")

    print(f"\n  By task type:")
    for t, c in sorted(by_type.items()):
        print(f"    {t:<12} {c:>5}")

    print(f"\n  By model:")
    for m, info in sorted(by_model.items()):
        avg_tok = round(info["tokens"] / info["count"]) if info["count"] > 0 else 0
        print(f"    {m:<16} {info['count']:>5} dispatches, "
              f"{info['tokens']:>6} tokens, {avg_tok} avg tok/dispatch")

    print("=" * 60)
    return stats


def export_training_data(output_path: str | None = None):
    """Export usable training pairs as clean JSONL for fine-tuning.

    Format: {"prompt": "...", "response": "...", "task_type": "...", "model": "..."}
    """
    log_path = WORKSPACE / "data" / "subagent_dispatch_log.jsonl"
    if not log_path.exists():
        print("No dispatch log found.")
        return

    out = output_path or str(WORKSPACE / "data" / "training_pairs.jsonl")
    count = 0

    with open(log_path, "r", encoding="utf-8") as fin, \
         open(out, "w", encoding="utf-8") as fout:
        for line in fin:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue

            if SubagentRouter._is_usable_pair(entry):
                pair = {
                    "prompt": entry.get("prompt", ""),
                    "response": entry.get("response", ""),
                    "task_type": entry.get("task_type", "generic"),
                    "model": entry.get("model", "unknown"),
                }
                fout.write(json.dumps(pair) + "\n")
                count += 1

    print(f"Exported {count} usable training pairs to {out}")
    return count


def main():
    import argparse
    parser = argparse.ArgumentParser(description="SLATE Training Data Accumulator")
    parser.add_argument("--run", action="store_true", help="Generate training data")
    parser.add_argument("--batches", type=int, default=1, help="Number of batches (default: 1)")
    parser.add_argument("--batch-size", type=int, default=60, help="Prompts per batch (default: 60)")
    parser.add_argument("--status", action="store_true", help="Show training data progress")
    parser.add_argument("--export", action="store_true", help="Export usable pairs")
    parser.add_argument("--export-path", type=str, default=None, help="Custom export path")
    args = parser.parse_args()

    if args.status:
        show_status()
        return

    if args.export:
        export_training_data(args.export_path)
        return

    if args.run:
        router = SubagentRouter(caller="training_accumulator")

        print(f"Warming up models...")
        warm = router.warm_models()
        for m, t in warm.items():
            print(f"  {m}: {t:.2f}s" if t >= 0 else f"  {m}: FAIL")

        total_dispatched = 0
        total_errors = 0
        grand_start = time.perf_counter()

        for batch_num in range(1, args.batches + 1):
            print(f"\n[Batch {batch_num}/{args.batches}]")
            result = generate_batch(router, batch_size=args.batch_size)
            total_dispatched += result["dispatched"]
            total_errors += result["errors"]
            print(f"  Dispatched: {result['dispatched']} | "
                  f"Errors: {result['errors']} | "
                  f"Time: {result['elapsed_s']:.1f}s | "
                  f"By type: {json.dumps(result['by_type'])}")

        grand_elapsed = time.perf_counter() - grand_start
        session = router.session_stats()
        print(f"\n{'='*60}")
        print(f"  Total: {total_dispatched} dispatches in {grand_elapsed:.1f}s")
        print(f"  Tokens: {session['total_tokens']} | Avg: {session['avg_tok_per_s']:.0f} tok/s")
        print(f"  Errors: {total_errors}")
        print(f"  Cost: $0.00")

        # Show updated status
        print()
        show_status()
        return

    parser.print_help()


if __name__ == "__main__":
    main()
