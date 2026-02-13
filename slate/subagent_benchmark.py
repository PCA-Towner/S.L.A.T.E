#!/usr/bin/env python3
"""SLATE Subagent Benchmark — Tests all 3 local Ollama subagents.
# Modified: 2026-02-11T06:00:00Z | Author: COPILOT | Change: Initial subagent benchmark for local dispatch pipeline
"""

import time
import json
import urllib.request
import os

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"


def benchmark_subagent(model_name: str, prompt: str, max_tokens: int = 150, temperature: float = 0.2) -> dict:
    """Dispatch a prompt to a local Ollama subagent and measure performance."""
    payload = json.dumps({
        "model": model_name,
        "prompt": prompt,
        "stream": False,
        "options": {"num_predict": max_tokens, "temperature": temperature}
    }).encode("utf-8")

    req = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"}
    )

    start = time.perf_counter()
    try:
        resp = urllib.request.urlopen(req, timeout=120)
        result = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        logger.exception("Error: %s", e)

        return {
            "model": model_name,
            "error": "Internal server error",
            "elapsed_s": time.perf_counter() - start,
            "tokens": 0,
            "tok_per_s": 0,
            "response": "",
            "load_duration_s": 0,
            "prompt_eval_s": 0,
        }

    elapsed = time.perf_counter() - start
    eval_count = result.get("eval_count", 0)
    tok_per_s = eval_count / elapsed if elapsed > 0 else 0

    # Ollama timing details (nanoseconds -> seconds)
    load_dur = result.get("load_duration", 0) / 1e9
    prompt_eval = result.get("prompt_eval_duration", 0) / 1e9
    eval_dur = result.get("eval_duration", 0) / 1e9
    pure_tok_per_s = eval_count / eval_dur if eval_dur > 0 else 0

    return {
        "model": model_name,
        "elapsed_s": round(elapsed, 3),
        "tokens": eval_count,
        "tok_per_s": round(tok_per_s, 1),
        "pure_tok_per_s": round(pure_tok_per_s, 1),
        "load_duration_s": round(load_dur, 3),
        "prompt_eval_s": round(prompt_eval, 3),
        "eval_duration_s": round(eval_dur, 3),
        "response": result.get("response", "").strip(),
    }


def run_benchmarks():
    """Run the full subagent benchmark suite."""
    tests = [
        {
            "name": "Classification/Triage",
            "model": "slate-fast",
            "prompt": "Classify this task as one of: code/test/plan/docs/fix. Task: Add error handling to the GPU manager status endpoint. Answer with just the category.",
            "max_tokens": 20,
            "temperature": 0.1,
        },
        {
            "name": "Task Decomposition",
            "model": "slate-planner",
            "prompt": "Break this into 3 implementation steps (be brief): Add dual-GPU load balancing to the Ollama model router so heavy models go to GPU 0 and fast models to GPU 1.",
            "max_tokens": 150,
            "temperature": 0.3,
        },
        {
            "name": "Code Generation",
            "model": "slate-coder",
            "prompt": "Write a Python function called dispatch_to_subagent that takes model_name (str) and prompt (str), calls Ollama at 127.0.0.1:11434, measures response time, and returns a dict with model, elapsed, tokens, speed, response.",
            "max_tokens": 300,
            "temperature": 0.2,
        },
        {
            "name": "Summarization",
            "model": "slate-fast",
            "prompt": "Summarize in one sentence: SLATE is a local-first AI agent orchestration framework that runs on dual GPUs with Kubernetes, supports 11 models via Ollama, and uses ChromaDB for vector storage. It has 30+ Python modules, a VS Code extension, and GitHub Actions CI/CD.",
            "max_tokens": 50,
            "temperature": 0.3,
        },
    ]

    print("=" * 70)
    print("  SLATE SUBAGENT BENCHMARK — Local Ollama Dispatch")
    print("=" * 70)
    print()

    results = []
    for t in tests:
        print(f"  Running: {t['name']} ({t['model']})...")
        r = benchmark_subagent(t["model"], t["prompt"], t["max_tokens"], t["temperature"])
        results.append({"test": t["name"], **r})

        if r.get("error"):
            print(f"    ERROR: {r['error']}")
        else:
            resp_preview = r["response"][:120].replace("\n", " ")
            print(f"    Response: {resp_preview}...")
            print(f"    Wall: {r['elapsed_s']:.2f}s | Tokens: {r['tokens']} | "
                  f"Speed: {r['pure_tok_per_s']:.0f} tok/s (pure) | "
                  f"{r['tok_per_s']:.0f} tok/s (e2e)")
        print()

    # Summary table
    print("=" * 70)
    print("  BENCHMARK RESULTS")
    print("-" * 70)
    print(f"  {'Test':<22} {'Model':<16} {'Time':>6} {'Tokens':>7} {'Pure':>8} {'E2E':>8}")
    print("-" * 70)

    total_time = 0
    total_tokens = 0
    for r in results:
        if not r.get("error"):
            total_time += r["elapsed_s"]
            total_tokens += r["tokens"]
            print(f"  {r['test']:<22} {r['model']:<16} {r['elapsed_s']:>5.2f}s {r['tokens']:>6}  "
                  f"{r['pure_tok_per_s']:>6.0f}/s {r['tok_per_s']:>6.0f}/s")

    print("-" * 70)
    avg_speed = total_tokens / total_time if total_time > 0 else 0
    print(f"  {'TOTAL':<22} {'all':<16} {total_time:>5.2f}s {total_tokens:>6}  "
          f"{'—':>6}   {avg_speed:>6.0f}/s")
    print(f"  Cost: $0.00 (local inference on 2x RTX 5070 Ti)")
    print("=" * 70)

    # Save results for analytics
    output_path = os.path.join(os.path.dirname(__file__), "..", "data", "subagent_benchmarks.json")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "results": results,
            "summary": {
                "total_time_s": round(total_time, 3),
                "total_tokens": total_tokens,
                "avg_tok_per_s": round(avg_speed, 1),
                "cost_usd": 0.00,
                "gpu_count": 2,
                "models_tested": list(set(r["model"] for r in results)),
            }
        }, f, indent=2)
    print(f"\n  Results saved to: data/subagent_benchmarks.json")

    return results


if __name__ == "__main__":
    run_benchmarks()
