#!/usr/bin/env python3
# Modified: 2026-02-11T13:00:00Z | Author: COPILOT | Change: Round 2 intensive benchmark — 80 calls, 2048 max_tokens, sustained GPU throughput
"""
SLATE Intensive Benchmark — Round 2
=====================================
Extended benchmark: 80 inference calls across 8 working models with 2048 max_tokens.
Exercises both GPUs (GPU 0: heavy models, GPU 1: slate-fast) with sustained load.

Previous round: 32/37 calls, 7,538 tokens, 57.8 avg tok/s, 130.4s
Target: 80 calls, 30,000+ tokens, sustained throughput over 300+ seconds
"""

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

WORKSPACE = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE))

from slate.unified_ai_backend import UnifiedAIBackend

MAX_TOKENS = 2048

# ── Extended Task Suites ──────────────────────────────────────────────────────

DEEP_CODE_TASKS = [
    "Write a complete Python module implementing a thread-safe LRU cache with TTL expiry, eviction callbacks, and hit/miss statistics. Include full docstrings and type hints for every method.",
    "Implement a Python class called AsyncTaskScheduler that manages a priority queue of async coroutines with dependency resolution, retry logic, and timeout handling. Include proper exception handling.",
    "Write a Python decorator factory called rate_limit that supports both per-second and per-minute limits, burst allowance, and async/sync function signatures. Include usage examples.",
    "Create a complete Python implementation of a persistent key-value store using memory-mapped files (mmap). Support get, set, delete, iterate, and compaction operations.",
    "Implement a Python class called CircuitBreaker that follows the circuit breaker pattern with configurable failure thresholds, recovery timeouts, half-open state, and event callbacks.",
    "Write a complete Python module for a simple but correct implementation of the Raft consensus algorithm. Include leader election, log replication, and state machine application.",
    "Create a Python class implementing a B+ tree index structure with insert, search, range_query, and delete operations. Support configurable branching factor.",
    "Write a Python module implementing a connection pool with health checking, automatic reconnection, max idle timeout, and metrics reporting. Support both sync and async usage.",
    "Implement a Python diff algorithm (Myers diff) that computes the minimal edit distance between two sequences and outputs unified diff format.",
    "Write a complete Python test harness class that supports test discovery, fixtures, parametrization, timeout, retry on flaky, and JUnit XML output.",
]

EXTENDED_CLASSIFICATION = [
    "Classify this GitHub issue as one of [bug, feature, performance, security, documentation, infrastructure, testing]: 'The ChromaDB indexer runs out of memory when processing repositories with more than 50,000 files. It should use streaming/chunked processing instead of loading all files into memory at once.'",
    "Classify this as [critical, high, medium, low] severity and explain your reasoning in one sentence: 'GPU 1 reports temperature of 92C under sustained inference load, throttling begins at 83C'",
    "Classify this as [critical, high, medium, low] severity: 'Dashboard CSS is slightly misaligned on Firefox when viewport width is between 1200-1300px'",
    "Classify this pull request as [feature, bugfix, refactor, infra, docs] and estimate review complexity [simple, moderate, complex]: 'Refactored the agent routing system to use a strategy pattern instead of if-else chains. Changed 12 files, added 45 new tests, removed 200 lines of duplicated routing logic.'",
    "Given this error log, classify the root cause as [configuration, resource_exhaustion, network, code_bug, external_dependency]: 'ConnectionRefusedError: [Errno 111] Connection refused at 127.0.0.1:11434 - Ollama service unavailable after system reboot'",
    "Classify this code change as [safe, risky, dangerous] for production deployment: 'Modified the ActionGuard validation regex to allow eval() calls within test files only'",
    "Classify this task for agent routing: [ALPHA, BETA, GAMMA, DELTA, COPILOT]: 'Investigate why the nightly health check workflow has been failing for the past 3 days'",
    "Classify this as [duplicate, unique] and explain: Issue A: 'Ollama returns HTTP 500 for mistral-nemo model'. Issue B: 'mistral-nemo inference fails with internal server error'",
    "Classify this commit message quality as [good, needs_improvement, bad]: 'fixed stuff'",
    "Classify this as [unit_test, integration_test, e2e_test, benchmark, load_test]: 'Test that verifies the full pipeline from user request through agent routing to Ollama inference and back to dashboard display'",
]

EXTENDED_PLANNING = [
    "Create a detailed 10-step implementation plan for building a real-time inference monitoring dashboard using WebSockets. Include specific Python/TypeScript code references and estimated effort per step.",
    "Design a comprehensive migration plan for moving from a single-node Ollama setup to a distributed inference cluster with 4 nodes. Include networking, load balancing, model sharding, and failover strategies.",
    "Plan a complete CI/CD pipeline for a dual-GPU AI inference system. Cover: build stages, test parallelism, GPU test isolation, model validation, canary deployment, and rollback triggers.",
    "Create a detailed disaster recovery plan for a Kubernetes-hosted AI inference system. Cover: data backup (ChromaDB, JSONL ledgers), config restoration (K8s ConfigMaps), model re-deployment, and RTO/RPO targets.",
    "Plan a performance optimization sprint for an AI inference backend. Identify 10 potential bottlenecks, propose measurement methods, and suggest optimization techniques for each.",
    "Design an observability stack for a multi-model AI inference system. Cover: metrics (Prometheus), logs (Loki), traces (Jaeger), alerts (PagerDuty), and dashboards (Grafana). Include specific metric names.",
    "Plan a load testing strategy for an Ollama-based inference API serving 100 concurrent users. Include: tool selection, test scenarios, success criteria, bottleneck identification, and capacity planning.",
    "Create a dependency upgrade plan for a Python 3.11 project with 50+ packages. Cover: risk assessment, compatibility testing, rollback strategy, and staged rollout.",
    "Plan the implementation of a model A/B testing framework that routes traffic between model versions based on confidence scores. Include: traffic splitting, metric collection, and automatic promotion.",
    "Design a multi-tenant isolation architecture for a shared GPU inference platform. Cover: resource quotas, namespace isolation, queue priority, billing, and fair scheduling.",
]

EXTENDED_ANALYSIS = [
    "Perform a detailed analysis of the performance characteristics of JSONL vs Parquet vs SQLite for storing 10 million inference events. Compare: write throughput, read latency, storage efficiency, query capabilities, and operational complexity. Provide specific numbers where possible.",
    "Analyze the memory allocation patterns of running 3 Ollama models simultaneously (3B, 7B, 12B) on a 16GB VRAM GPU. Calculate: KV cache requirements, model weight memory, activation memory, and available headroom at different batch sizes.",
    "Compare the architecture trade-offs between running GPU inference as a Kubernetes DaemonSet vs Deployment vs StatefulSet. Analyze: resource utilization, scheduling guarantees, update strategies, and failure domains.",
    "Analyze the security attack surface of a localhost-only AI inference system. Cover: prompt injection, model extraction, side-channel attacks through GPU timing, local privilege escalation, and supply chain risks.",
    "Evaluate the total cost of ownership for local dual-GPU inference vs cloud API calls for a team generating 1M tokens/day. Include: hardware amortization, electricity, cooling, maintenance, versus API pricing for Claude, GPT-4, and Gemini.",
    "Analyze the latency breakdown of a typical Ollama inference request. Decompose into: HTTP overhead, model loading (cold vs warm), prompt tokenization, attention computation, sampling, detokenization, and response serialization.",
    "Compare the reliability characteristics of file-based task queues (JSONL) vs Redis vs RabbitMQ for a local AI agent orchestration system. Analyze: durability, ordering guarantees, at-least-once delivery, and operational overhead.",
    "Perform a roofline analysis of RTX 5070 Ti for transformer inference. Calculate: peak FLOPS, memory bandwidth, arithmetic intensity of attention and FFN layers, and whether the workload is compute-bound or memory-bound.",
    "Analyze the impact of quantization (F16, Q8, Q4) on inference quality for the three SLATE custom models (3B, 7B, 12B). Compare: perplexity degradation, speed improvement, VRAM savings, and quality thresholds.",
    "Evaluate the scaling limits of the current SLATE architecture. Identify: maximum concurrent models, maximum throughput, storage growth rate, and at what point each subsystem becomes a bottleneck.",
]

EXTENDED_SUMMARIZATION = [
    "Summarize the entire Kubernetes deployment architecture of SLATE in a concise technical paragraph. Cover: namespace, deployments, services, CronJobs, ConfigMaps, port mappings, and GPU scheduling.",
    "Write a 200-word executive summary of SLATE's dual-GPU AI inference system for a non-technical stakeholder. Focus on: business value, cost savings vs cloud APIs, reliability, and security.",
    "Condense the following technical specification into 5 key bullet points: The ActionGuard system validates all bash commands before execution by checking against a blocklist of dangerous patterns including rm -rf, format, del /s, 0.0.0.0 bindings, eval(), exec(), and base64.b64decode. It integrates as a PreToolUse hook in the Copilot SDK and as a pre-execution validator in the K8s copilot-bridge. Violations are logged, blocked, and reported to the Problems panel via slateDiagnostics.ts.",
    "In exactly 3 sentences, explain the difference between the TokenCounter (JSONL per-call metering) and slate_analytics (daily aggregate JSON) systems in SLATE.",
    "Write a one-paragraph changelog entry for: Added traffic data collection to unified_ai_backend.py. Every successful inference call now records an InferenceEvent to the JSONL token ledger and updates the daily analytics JSON. Uses 30/70 prompt/completion token split heuristic. GPU ID assigned based on model routing (slate-fast to GPU 1, all others to GPU 0). Best-effort recording — never blocks inference.",
    "Summarize the agent routing system in SLATE: 8 agents (ALPHA, BETA, GAMMA, DELTA, COPILOT_CHAT, COPILOT, ANTIGRAVITY, CLAUDECODE) are routed by task pattern matching from slate.config.yaml. Each agent has specific capabilities, GPU access levels, and tool permissions.",
    "Write a technical abstract (150 words) for a paper titled: 'Local-First AI Agent Orchestration: A Framework for Privacy-Preserving Multi-Model Inference on Consumer Hardware'",
    "Summarize the differences between the 3 SLATE custom models (slate-coder 12B, slate-planner 7B, slate-fast 3B) in terms of: base model, purpose, GPU assignment, throughput, and recommended use cases.",
    "In one tweet (280 chars max), describe what SLATE does and why it matters.",
    "Write a haiku about dual-GPU AI inference.",
]

# Model assignments — 10 tasks per model, 80 total
# Excluding mistral-nemo (HTTP 500) and codellama:13b (0 tok/s)
MODEL_TASK_MAP = {
    "slate-coder":   ("code_generation",   DEEP_CODE_TASKS),        # 10 tasks, 12B model, GPU 0
    "slate-planner": ("planning",          EXTENDED_PLANNING),      # 10 tasks, 7B model, GPU 0
    "slate-fast":    ("classification",    EXTENDED_CLASSIFICATION), # 10 tasks, 3B model, GPU 1
    "mistral":       ("analysis",          EXTENDED_ANALYSIS[:5]),   # 5 tasks, 7B model
    "llama2":        ("analysis",          EXTENDED_ANALYSIS[5:]),   # 5 tasks, 7B model
    "phi":           ("summarization",     EXTENDED_SUMMARIZATION),  # 10 tasks, 2.7B model
    "llama3.2":      ("summarization",     EXTENDED_SUMMARIZATION[:5]), # 5 tasks, 3B model
    "llama3.2:3b":   ("classification",    EXTENDED_CLASSIFICATION[:5]), # 5 tasks, 3B model
}


def run_benchmark():
    """Run extended round 2 benchmark."""
    backend = UnifiedAIBackend()

    total_tasks = sum(len(tasks) for _, tasks in MODEL_TASK_MAP.values())
    print(f"\n{'='*70}")
    print(f"  SLATE INTENSIVE BENCHMARK — ROUND 2")
    print(f"  Started: {datetime.now(timezone.utc).isoformat()}")
    print(f"  Hardware: 2x RTX 5070 Ti (16GB each) + Core Ultra 9 285K")
    print(f"  Models: {len(MODEL_TASK_MAP)} working models (excl. mistral-nemo, codellama)")
    print(f"  Tasks: {total_tasks} inference calls @ max_tokens={MAX_TOKENS}")
    print(f"  Target: 30,000+ tokens, sustained throughput > 300s")
    print(f"{'='*70}\n")

    results = []
    total_tokens = 0
    total_duration_ms = 0
    total_calls = 0
    errors = 0
    benchmark_start = time.perf_counter()

    for model, (task_type, tasks) in MODEL_TASK_MAP.items():
        print(f"\n  ── {model} ({task_type}, {len(tasks)} tasks, max_tokens={MAX_TOKENS}) ──")
        model_tokens = 0
        model_duration = 0

        for i, task in enumerate(tasks):
            start = time.perf_counter()
            result = backend.execute(
                task=task,
                provider_override="ollama",
                model_override=model,
                max_tokens=MAX_TOKENS,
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
                tps = entry["tok_per_sec"]
                print(f"    [{i+1:>2}/{len(tasks)}] OK | {tok:>5} tok | {dur:>8.0f}ms | {tps:>6.1f} tok/s | {len(result.response):>6} chars")
            else:
                errors += 1
                err_msg = result.error[:80] if result.error else "Unknown"
                print(f"    [{i+1:>2}/{len(tasks)}] FAIL | {err_msg}")

        if model_duration > 0:
            avg_tps = (model_tokens / model_duration) * 1000
            print(f"    summary: {model_tokens:,} tokens, {model_duration/1000:.1f}s, avg {avg_tps:.1f} tok/s")

    wall_time = time.perf_counter() - benchmark_start
    compute_time = total_duration_ms / 1000 if total_duration_ms > 0 else 0.001
    avg_tps = (total_tokens / total_duration_ms) * 1000 if total_duration_ms > 0 else 0

    print(f"\n{'='*70}")
    print(f"  ROUND 2 BENCHMARK RESULTS")
    print(f"{'='*70}")
    print(f"  Total calls:       {total_calls}")
    print(f"  Successful:        {total_calls - errors}")
    print(f"  Failed:            {errors}")
    print(f"  Total tokens:      {total_tokens:,}")
    print(f"  Compute time:      {compute_time:.1f}s (sum of inference)")
    print(f"  Wall time:         {wall_time:.1f}s")
    print(f"  Avg throughput:    {avg_tps:.1f} tok/s")
    print(f"  Token rate:        {total_tokens / wall_time:.0f} tok/s (wall clock)")
    print(f"  Cost:              $0.00 (all local inference)")
    print(f"{'='*70}")

    # Per-model table
    print(f"\n  {'Model':<20} {'OK':>4} {'Fail':>4} {'Tokens':>8} {'Avg tok/s':>10} {'Avg ms':>8}")
    print(f"  {'─'*58}")
    model_stats = {}
    for r in results:
        m = r["model"]
        if m not in model_stats:
            model_stats[m] = {"calls": 0, "tokens": 0, "duration": 0, "success": 0, "fail": 0}
        model_stats[m]["calls"] += 1
        if r["success"]:
            model_stats[m]["tokens"] += r["tokens"]
            model_stats[m]["duration"] += r["duration_ms"]
            model_stats[m]["success"] += 1
        else:
            model_stats[m]["fail"] += 1

    for m, s in sorted(model_stats.items(), key=lambda x: -x[1]["tokens"]):
        avg_tps_m = (s["tokens"] / s["duration"]) * 1000 if s["duration"] > 0 else 0
        avg_ms = s["duration"] / s["success"] if s["success"] > 0 else 0
        print(f"  {m:<20} {s['success']:>4} {s['fail']:>4} {s['tokens']:>8,} {avg_tps_m:>10.1f} {avg_ms:>8.0f}")

    # Save to analytics
    results_path = WORKSPACE / ".slate_analytics" / "benchmark_round2_results.json"
    results_path.parent.mkdir(parents=True, exist_ok=True)
    benchmark_data = {
        "round": 2,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "hardware": "2x RTX 5070 Ti + Core Ultra 9 285K + 64GB DDR5",
        "max_tokens": MAX_TOKENS,
        "total_calls": total_calls,
        "successful": total_calls - errors,
        "failed": errors,
        "total_tokens": total_tokens,
        "compute_time_s": round(compute_time, 1),
        "wall_time_s": round(wall_time, 1),
        "avg_tps": round(avg_tps, 1),
        "wall_tps": round(total_tokens / wall_time, 1),
        "cost_usd": 0.00,
        "model_stats": {m: {
            "success": s["success"],
            "fail": s["fail"],
            "tokens": s["tokens"],
            "avg_tps": round((s["tokens"] / s["duration"]) * 1000, 1) if s["duration"] > 0 else 0,
            "avg_ms": round(s["duration"] / s["success"], 0) if s["success"] > 0 else 0,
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
