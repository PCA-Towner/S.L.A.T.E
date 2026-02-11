#!/usr/bin/env python3
"""Objective SLATE vs Vanilla Copilot Benchmark.
# Modified: 2026-02-11T09:00:00Z | Author: COPILOT | Change: v3 — add warm-up, parallel chain, expanded tasks (15), batch classify benchmark
"""
import json
import os
import sys
import time

# Add workspace root to path for imports
WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WORKSPACE)

from slate.subagent_router import SubagentRouter

# ═══════════════════════════════════════════════════════════
# BENCHMARK TASKS — All dispatched through SubagentRouter
# so every run generates training data in the JSONL log
# ═══════════════════════════════════════════════════════════

BENCHMARK_TASKS = [
    {
        "id": "T1",
        "name": "Classification (fix)",
        "description": "Classify a bug-fix task",
        "method": "classify",
        "input": "Fix the 403 error in the GitHub API rate limiter by adding retry logic",
        "expected_exact": ["fix"],
        "max_score": 1.0,
    },
    {
        "id": "T2",
        "name": "Classification (code)",
        "description": "Classify a code generation task",
        "method": "classify",
        "input": "Implement a new caching layer for the dashboard metrics endpoint",
        "expected_exact": ["code"],
        "max_score": 1.0,
    },
    {
        "id": "T3",
        "name": "Classification (test)",
        "description": "Classify a testing task",
        "method": "classify",
        "input": "Add unit tests for the SubagentRouter classify method",
        "expected_exact": ["test"],
        "max_score": 1.0,
    },
    {
        "id": "T4",
        "name": "Classification (deploy)",
        "description": "Classify a deployment task",
        "method": "classify",
        "input": "Deploy the SLATE dashboard to the Kubernetes production cluster",
        "expected_exact": ["deploy"],
        "max_score": 1.0,
    },
    {
        "id": "T5",
        "name": "Summarization",
        "description": "Summarize a technical paragraph",
        "method": "summarize",
        "input": "The SubagentRouter class dispatches tasks to three local Ollama models. slate-fast handles classification and triage at 300 tokens per second. slate-planner does task decomposition at 150 tokens per second. slate-coder generates code at 97 tokens per second. All dispatches are logged to JSONL for training analytics. The router supports chaining: classify a task, plan the steps, then generate code for each step. Session statistics track total dispatches, tokens, time, and cost.",
        "expected_contains": ["model", "token"],
        "max_score": 1.0,
    },
    {
        "id": "T6",
        "name": "Planning",
        "description": "Break a task into implementation steps",
        "method": "plan",
        "input": "Add rate limiting to the dashboard API to prevent abuse",
        "expected_min_steps": 3,
        "max_score": 1.0,
    },
    {
        "id": "T7",
        "name": "Code Gen (Simple)",
        "description": "Generate a simple Python function",
        "method": "generate",
        "input": "Write a Python function called is_healthy(url: str) -> bool that makes an HTTP GET request and returns True if status 200, False otherwise. Include error handling.",
        "expected_contains": ["def is_healthy", "return"],
        "max_score": 1.0,
    },
    {
        "id": "T8",
        "name": "Code Gen (Complex)",
        "description": "Generate a class with methods",
        "method": "generate",
        "input": "Write a Python class called TokenBucket for rate limiting with __init__(capacity, refill_rate), consume(tokens=1) -> bool, and wait_and_consume(tokens=1). Use time.monotonic().",
        "expected_contains": ["class TokenBucket", "def consume"],
        "max_score": 1.0,
    },
    {
        "id": "T9",
        "name": "Code Review",
        "description": "Identify a bug in code",
        "method": "review",
        "input": "def divide_list(items, chunk_size):\n    return [items[i:i+chunk_size] for i in range(0, len(items), chunk_size - 1)]",
        "expected_contains": ["chunk_size"],
        "max_score": 1.0,
    },
    {
        "id": "T10",
        "name": "Full Chain",
        "description": "classify then plan then generate chain",
        "method": "chain",
        "input": "Add a health check endpoint to the dashboard API that returns service status",
        "expected_chain_category": ["code"],
        "expected_chain_steps_min": 2,
        "max_score": 2.0,
    },
    # Modified: 2026-02-11T09:00:00Z | Author: COPILOT | Change: Expand benchmark to 15 tasks for more training data
    {
        "id": "T11",
        "name": "Classification (docs)",
        "description": "Classify a documentation task",
        "method": "classify",
        "input": "Update the API reference documentation for the SubagentRouter",
        "expected_exact": ["docs"],
        "max_score": 1.0,
    },
    {
        "id": "T12",
        "name": "Classification (plan)",
        "description": "Classify a planning task",
        "method": "classify",
        "input": "Design the architecture for a multi-tenant GPU scheduling system",
        "expected_exact": ["plan"],
        "max_score": 1.0,
    },
    {
        "id": "T13",
        "name": "Summarization (long)",
        "description": "Summarize a longer technical passage",
        "method": "summarize",
        "input": "SLATE (Synchronized Living Architecture for Transformation and Evolution) is a local-first AI agent orchestration framework running on dual NVIDIA RTX 5070 Ti GPUs with 32 GB total VRAM. It uses three custom Ollama models: slate-coder (12B) for code generation, slate-planner (7B) for task decomposition, and slate-fast (3B) for classification. The system supports Kubernetes deployment with 9 services, GitHub Actions CI/CD on a self-hosted runner, and an autonomous task execution loop. All operations strictly bind to 127.0.0.1 for security.",
        "expected_contains": ["GPU", "model"],
        "max_score": 1.0,
    },
    {
        "id": "T14",
        "name": "Planning (complex)",
        "description": "Plan a multi-step infrastructure task",
        "method": "plan",
        "input": "Migrate the SLATE dashboard from a single-server deployment to a horizontally scaled Kubernetes setup with auto-scaling, persistent storage, and zero-downtime rolling updates",
        "expected_min_steps": 4,
        "max_score": 1.0,
    },
    {
        "id": "T15",
        "name": "Batch Classify",
        "description": "Classify 4 tasks in parallel batch",
        "method": "batch_classify",
        "input": ["Write a caching decorator", "Run the full test suite", "Document the GPU manager API", "Fix the memory leak in the worker pool"],
        "expected_exact": ["code", "test", "docs", "fix"],
        "max_score": 1.0,
    },
]


def check_quality(task, result, elapsed_s):
    """Evaluate response quality with normalized scoring."""
    score = 0.0
    notes = []
    max_score = task.get("max_score", 1.0)
    method = task.get("method", "")

    if isinstance(result, str):
        response_text = result
    elif isinstance(result, dict):
        response_text = json.dumps(result)
    elif isinstance(result, list):
        response_text = "\n".join(str(s) for s in result)
    else:
        response_text = str(result)

    # Modified: 2026-02-11T09:00:00Z | Author: COPILOT | Change: Support batch_classify expected_exact as list-of-lists match
    # Exact match checks (classification — single or batch)
    if "expected_exact" in task:
        if isinstance(result, list) and method == "batch_classify":
            # Batch: compare each result against expected
            expected = task["expected_exact"]
            correct = sum(1 for r, e in zip(result, expected)
                         if str(r).lower().strip() == e.lower())
            ratio = correct / len(expected) if expected else 0
            score += max_score * ratio
            if ratio >= 1.0:
                notes.append(f"PASS: batch {result}")
            else:
                notes.append(f"PARTIAL: got {result}, expected {expected}")
        elif response_text.lower().strip() in [e.lower() for e in task["expected_exact"]]:
            score += max_score
            notes.append(f"PASS: '{response_text.strip()}'")
        else:
            notes.append(f"FAIL: expected {task['expected_exact']}, got '{response_text.strip()}'")

    # Substring checks
    if "expected_contains" in task:
        found = 0
        for substr in task["expected_contains"]:
            if substr.lower() in response_text.lower():
                found += 1
        ratio = found / len(task["expected_contains"])
        score += max_score * ratio
        if ratio < 1:
            missing = [s for s in task["expected_contains"] if s.lower() not in response_text.lower()]
            notes.append(f"PARTIAL: missing {missing}")
        else:
            notes.append("PASS: all expected content")

    # Step count checks
    if "expected_min_steps" in task:
        if isinstance(result, list):
            step_count = len(result)
        else:
            lines = [l for l in response_text.split("\n") if l.strip() and
                      (l.strip()[0].isdigit() or l.strip().startswith("-"))]
            step_count = len(lines)

        if step_count >= task["expected_min_steps"]:
            score += max_score
            notes.append(f"PASS: {step_count} steps")
        else:
            partial = min(step_count / task["expected_min_steps"], 1.0)
            score += max_score * partial
            notes.append(f"PARTIAL: {step_count}/{task['expected_min_steps']} steps")

    # Chain checks
    if "expected_chain_category" in task:
        if isinstance(result, dict):
            cat = result.get("category", "")
            if cat in task["expected_chain_category"]:
                score += 0.5
                notes.append(f"PASS category: {cat}")
            else:
                notes.append(f"FAIL category: expected {task['expected_chain_category']}, got '{cat}'")
            steps = result.get("steps", [])
            if len(steps) >= task.get("expected_chain_steps_min", 2):
                score += 0.5
                notes.append(f"PASS steps: {len(steps)}")
            else:
                notes.append(f"PARTIAL: {len(steps)} chain steps")
            if result.get("code"):
                score += 1.0
                notes.append("PASS: code generated")
            else:
                notes.append("FAIL: no code in chain")

    # Empty/garbage check
    if not response_text or len(response_text.strip()) < 2:
        score = 0
        notes = ["EMPTY response"]

    return round(min(score, max_score), 2), notes


def run_benchmarks():
    """Run all benchmark tasks through SubagentRouter."""
    router = SubagentRouter(caller="benchmark")

    # Modified: 2026-02-11T09:00:00Z | Author: COPILOT | Change: Pre-warm models to measure true dispatch latency
    print("  Warming up models...")
    warm_times = router.warm_models()
    for m, t in warm_times.items():
        status = f"{t:.2f}s" if t >= 0 else "FAIL"
        print(f"    {m}: {status}")
    print()

    results = []
    for task in BENCHMARK_TASKS:
        method = task["method"]
        inp = task["input"]

        start = time.perf_counter()
        try:
            if method == "classify":
                output = router.classify(inp)
            elif method == "summarize":
                output = router.summarize(inp)
            elif method == "plan":
                output = router.plan(inp, num_steps=5)
            elif method == "generate":
                output = router.generate(inp)
            elif method == "review":
                output = router.review(inp)
            elif method == "chain":
                output = router.chain(inp)
            elif method == "batch_classify":
                output = router.batch_classify(inp)
            else:
                output = f"Unknown method: {method}"
            error = None
        except Exception as e:
            output = ""
            error = str(e)

        elapsed = time.perf_counter() - start
        quality_score, quality_notes = check_quality(task, output, elapsed)

        results.append({
            "task_id": task["id"],
            "name": task["name"],
            "method": method,
            "elapsed_s": round(elapsed, 3),
            "output_preview": str(output)[:200] if output else "",
            "quality_score": quality_score,
            "max_score": task.get("max_score", 1.0),
            "quality_pct": round(quality_score / task.get("max_score", 1.0) * 100) if task.get("max_score", 1.0) > 0 else 0,
            "quality_notes": quality_notes,
            "error": error,
        })

    return results, router.session_stats()


def main():
    print("=" * 80)
    print("  SLATE BENCHMARK v3 — Warm-up, Parallel Chain, Expanded Tasks (15)")
    print("  All tasks route through SubagentRouter -> JSONL training data")
    print("=" * 80)

    # ── Part 1: Run benchmarks ──
    print("\n[1/3] Running benchmarks through SubagentRouter...")
    results, session = run_benchmarks()

    print(f"\n{'ID':<5} {'Task':<25} {'Method':<10} {'Time':>7} {'Score':>6} {'Max':>5} {'Pct':>5}  {'Notes'}")
    print("-" * 105)

    total_score = 0
    total_max = 0
    total_time = 0
    passes = 0
    fails = 0

    for r in results:
        total_score += r["quality_score"]
        total_max += r["max_score"]
        total_time += r["elapsed_s"]
        if r["quality_pct"] >= 100:
            passes += 1
        elif r["quality_pct"] == 0:
            fails += 1

        notes = "; ".join(r["quality_notes"][:2])
        print(f"{r['task_id']:<5} {r['name']:<25} {r['method']:<10} "
              f"{r['elapsed_s']:>6.2f}s {r['quality_score']:>5.1f} {r['max_score']:>5.1f} "
              f"{r['quality_pct']:>4}%  {notes}")

    overall_pct = round(total_score / total_max * 100) if total_max > 0 else 0
    print("-" * 105)
    print(f"{'':5} {'TOTAL':<25} {'':10} {total_time:>6.1f}s {total_score:>5.1f} "
          f"{total_max:>5.1f} {overall_pct:>4}%")
    print(f"\n  Results: {passes} PASS, {fails} FAIL, {len(results) - passes - fails} PARTIAL")

    # ── Part 2: Training Data Quality ──
    print("\n[2/3] Training data quality (from SubagentRouter dispatch log)...")
    log_stats = SubagentRouter.get_log_stats()
    print(f"  Total dispatches logged:    {log_stats.get('total_dispatches', 0)}")
    print(f"  Usable training pairs:      {log_stats.get('usable_training_pairs', 0)}")
    print(f"  Usable ratio:               {log_stats.get('usable_ratio', 0):.0%}")
    print(f"  Total tokens generated:     {log_stats.get('total_tokens', 0)}")
    print(f"  Errors:                     {log_stats.get('errors', 0)}")
    print(f"  By type:                    {json.dumps(log_stats.get('by_type', {}))}")

    # ── Part 3: Session Stats ──
    print(f"\n[3/3] Session stats (this benchmark run)...")
    print(f"  Dispatches:     {session['dispatches']}")
    print(f"  Total tokens:   {session['total_tokens']}")
    print(f"  Total time:     {session['total_time_s']:.1f}s")
    print(f"  Avg tok/s:      {session['avg_tok_per_s']:.0f}")
    print(f"  Cost:           ${session['cost_usd']:.2f}")

    # ── Verdict ──
    print()
    print("=" * 80)
    grade = ("A" if overall_pct >= 90 else "B" if overall_pct >= 75 else
             "C" if overall_pct >= 60 else "D" if overall_pct >= 40 else "F")
    print(f"  GRADE: {grade} ({overall_pct}%)")
    print(f"  Quality: {total_score:.1f}/{total_max:.1f} across {len(results)} tasks")
    print(f"  Training pairs this run: {session['dispatches']} dispatches -> JSONL log")
    usable = log_stats.get("usable_training_pairs", 0)
    if usable >= 100:
        print(f"  Training data: {usable} usable pairs — GROWING")
    else:
        print(f"  Training data: {usable} usable — need {1000 - usable} more for fine-tuning")
    print("=" * 80)

    # Save results
    output = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "version": "v3",
        "results": results,
        "session": session,
        "log_stats": log_stats,
        "summary": {
            "total_score": round(total_score, 2),
            "total_max": round(total_max, 2),
            "overall_pct": overall_pct,
            "grade": grade,
            "passes": passes,
            "fails": fails,
            "total_time_s": round(total_time, 2),
        },
    }
    out_path = os.path.join(WORKSPACE, "data", "slate_vs_vanilla_benchmark.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, default=str)
    print(f"\n  Raw data: data/slate_vs_vanilla_benchmark.json")


if __name__ == "__main__":
    main()
