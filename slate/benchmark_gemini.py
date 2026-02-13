#!/usr/bin/env python3
# Modified: 2026-02-11T09:08:00-05:00 | Author: Gemini (Antigravity)
# Benchmark: Gemini Flash-Lite / Flash / Pro + Ollama subagent delegation
# AI Note: When modifying this file, add a dated comment with your agent name.
"""
SLATE Gemini vs Ollama Benchmark
================================
Tests all 3 Gemini models + Ollama on identical prompts.
Includes a "subagent" test: Ollama generates code → Gemini reviews it.
"""

import json
import time
import sys
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

WORKSPACE = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE))

# ── Prompts for benchmarking ──────────────────────────────────────────────────
BENCHMARKS = [
    {
        "id": "classify",
        "name": "Task Classification",
        "prompt": "Classify this task into exactly one category (code/debug/docs/test/plan): 'Add rate limiting to the REST API endpoints'. Reply with ONLY the category word.",
        "expect_short": True,
    },
    {
        "id": "code",
        "name": "Code Generation",
        "prompt": "Write a Python function called `fibonacci_memo` that returns the nth Fibonacci number using memoization. Include a docstring. No explanation, just the function.",
        "expect_short": False,
    },
    {
        "id": "reason",
        "name": "Reasoning",
        "prompt": "A farmer has 17 sheep. All but 9 run away. How many sheep does the farmer have left? Think step by step, then give the final answer as a single number on the last line.",
        "expect_short": False,
    },
    {
        "id": "summarize",
        "name": "Summarization",
        "prompt": "Summarize in exactly one sentence: SLATE is a Synchronized Living Architecture for Technology Enhancement. It provides local-first AI orchestration with GPU scheduling, multi-agent task routing, prompt compression, and cross-device sync via Firestore. It integrates with GitHub Actions, Ollama, and multiple IDEs.",
        "expect_short": True,
    },
]


def call_ollama(prompt: str, model: str = "slate-fast:latest", timeout: int = 30) -> dict:
    """Call Ollama API directly and return timing + response."""
    url = "http://127.0.0.1:11434/api/generate"
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.5, "num_predict": 256}
    }).encode("utf-8")

    start = time.time()
    try:
        req = urllib.request.Request(url, data=payload,
                                     headers={"Content-Type": "application/json"})
        resp = urllib.request.urlopen(req, timeout=timeout)
        data = json.loads(resp.read().decode("utf-8"))
        elapsed = (time.time() - start) * 1000

        response_text = data.get("response", "").strip()
        eval_count = data.get("eval_count", 0)
        eval_duration = data.get("eval_duration", 1)  # nanoseconds
        tok_per_sec = (eval_count / (eval_duration / 1e9)) if eval_duration > 0 else 0

        return {
            "ok": True,
            "content": response_text,
            "model": model,
            "latency_ms": round(elapsed, 1),
            "tokens": eval_count,
            "tok_per_sec": round(tok_per_sec, 1),
            "source": "ollama",
        }
    except Exception as e:
        logger.exception("Error: %s", e)

        elapsed = (time.time() - start) * 1000
        return {"ok": False, "content": "", "model": model,
                "latency_ms": round(elapsed, 1), "tokens": 0,
                "tok_per_sec": 0, "source": "ollama", "error": "Internal server error"}


def call_gemini(prompt: str, model_name: str = None, task_type: str = "general") -> dict:
    """Call Gemini API via our client, respecting rate limits."""
    from slate.slate_gemini import get_gemini_client
    client = get_gemini_client()

    # Check rate limits and wait if needed
    if model_name:
        wait = client.seconds_until_capacity(model_name)
        if wait > 0:
            print(f"    ⏳ Rate limit — waiting {wait:.0f}s for {model_name}...")
            time.sleep(wait + 1)  # +1s safety margin
        elif wait < 0:
            return {"ok": False, "content": "", "model": model_name,
                    "latency_ms": 0, "tokens": 0, "tok_per_sec": 0,
                    "source": "gemini", "error": "Daily limit exhausted"}

    start = time.time()
    # Force specific model if provided
    if model_name:
        original_select = client._select_model
        client._select_model = lambda tt: model_name
    
    resp = client.chat(prompt, task_type=task_type, max_tokens=256, temperature=0.5)

    if model_name:
        client._select_model = original_select

    elapsed = (time.time() - start) * 1000
    tokens = resp.usage.get("candidates_token_count", 0) if resp.usage else 0
    tok_per_sec = (tokens / (elapsed / 1000)) if elapsed > 0 and tokens > 0 else 0

    return {
        "ok": resp.ok,
        "content": resp.content.strip() if resp.content else "",
        "model": resp.model,
        "latency_ms": round(elapsed, 1),
        "tokens": tokens,
        "tok_per_sec": round(tok_per_sec, 1),
        "source": "gemini",
        "error": resp.error,
    }


def run_subagent_test() -> dict:
    """Subagent delegation: Ollama writes code → Gemini reviews it."""
    print("\n" + "=" * 70)
    print("  SUBAGENT TEST: Ollama generates → Gemini reviews")
    print("=" * 70)

    # Step 1: Ollama generates code
    ollama_prompt = "Write a Python function called `is_palindrome` that checks if a string is a palindrome. Include edge cases. Return only the code."
    print("\n  [1/3] Calling Ollama (slate-fast) to generate code...")
    t0 = time.time()
    ollama_result = call_ollama(ollama_prompt, model="slate-fast:latest", timeout=60)
    step1_ms = (time.time() - t0) * 1000

    if not ollama_result["ok"]:
        print(f"  ❌ Ollama failed: {ollama_result.get('error')}")
        return {"ok": False, "error": "Ollama generation failed"}

    generated_code = ollama_result["content"]
    print(f"  ✅ Ollama generated {len(generated_code)} chars in {step1_ms:.0f}ms")
    print(f"     Preview: {generated_code[:100]}...")

    # Step 2: Gemini reviews the code
    review_prompt = f"""Review this Python code for correctness, edge cases, and style. 
Give a score from 1-10 and list any bugs found. Be concise.

```python
{generated_code}
```"""

    print("\n  [2/3] Calling Gemini (flash-lite) to review the code...")
    t1 = time.time()
    gemini_result = call_gemini(review_prompt, model_name="gemini-2.5-flash-lite", task_type="code")
    step2_ms = (time.time() - t1) * 1000

    if not gemini_result["ok"]:
        print(f"  ❌ Gemini review failed: {gemini_result.get('error')}")
        return {"ok": False, "error": "Gemini review failed"}

    review = gemini_result["content"]
    print(f"  ✅ Gemini reviewed in {step2_ms:.0f}ms")
    print(f"     Review: {review[:200]}...")

    # Step 3: Summary
    total_ms = step1_ms + step2_ms
    print(f"\n  [3/3] Subagent pipeline complete!")
    print(f"     Total round-trip: {total_ms:.0f}ms")
    print(f"     Ollama (generate): {step1_ms:.0f}ms | {ollama_result['tok_per_sec']} tok/s")
    print(f"     Gemini (review):   {step2_ms:.0f}ms | {gemini_result['tok_per_sec']} tok/s")

    return {
        "ok": True,
        "total_ms": round(total_ms, 1),
        "ollama_generate": {
            "latency_ms": round(step1_ms, 1),
            "tokens": ollama_result["tokens"],
            "tok_per_sec": ollama_result["tok_per_sec"],
            "code_length": len(generated_code),
        },
        "gemini_review": {
            "latency_ms": round(step2_ms, 1),
            "tokens": gemini_result["tokens"],
            "tok_per_sec": gemini_result["tok_per_sec"],
            "review_preview": review[:300],
        },
        "generated_code": generated_code[:500],
        "review": review[:500],
    }


def main():
    print("╔══════════════════════════════════════════════════════════════════════╗")
    print("║          SLATE Inference Benchmark — Gemini vs Ollama              ║")
    print("║          Flash-Lite · Flash · Pro · Ollama (slate-fast)            ║")
    print("╚══════════════════════════════════════════════════════════════════════╝")
    print(f"  Timestamp: {datetime.now(timezone.utc).isoformat()}")

    models = [
        ("gemini-2.5-flash-lite", "gemini"),
        ("gemini-2.5-flash", "gemini"),
        ("gemini-2.5-pro", "gemini"),
        ("slate-fast:latest", "ollama"),
    ]

    results = []

    for bench in BENCHMARKS:
        print(f"\n{'─' * 70}")
        print(f"  Benchmark: {bench['name']} ({bench['id']})")
        print(f"{'─' * 70}")

        for model_name, source in models:
            label = f"{model_name:30s}"
            try:
                if source == "gemini":
                    r = call_gemini(bench["prompt"], model_name=model_name, task_type=bench["id"])
                else:
                    r = call_ollama(bench["prompt"], model=model_name)

                status = "✅" if r["ok"] else "❌"
                preview = r["content"][:60].replace("\n", " ") if r["content"] else "(empty)"
                print(f"  {status} {label} | {r['latency_ms']:>8.0f}ms | {r['tokens']:>4} tok | {r['tok_per_sec']:>6.1f} t/s | {preview}")

                results.append({
                    "benchmark": bench["id"],
                    "benchmark_name": bench["name"],
                    "model": model_name,
                    "source": source,
                    **r,
                })
            except Exception as e:
                print(f"  ❌ {label} | ERROR: {e}")
                results.append({
                    "benchmark": bench["id"],
                    "model": model_name,
                    "source": source,
                    "ok": False,
                    "error": "Internal server error",
                })

            # Small delay between API calls
            time.sleep(0.5)

    # ── Subagent delegation test ──────────────────────────────────────────────
    subagent_result = run_subagent_test()

    # ── Summary ───────────────────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("  SUMMARY")
    print("=" * 70)

    # Group by model
    model_stats = {}
    for r in results:
        m = r["model"]
        if m not in model_stats:
            model_stats[m] = {"latencies": [], "tokens": [], "tok_per_sec": [], "ok": 0, "fail": 0}
        if r.get("ok"):
            model_stats[m]["latencies"].append(r["latency_ms"])
            model_stats[m]["tokens"].append(r.get("tokens", 0))
            model_stats[m]["tok_per_sec"].append(r.get("tok_per_sec", 0))
            model_stats[m]["ok"] += 1
        else:
            model_stats[m]["fail"] += 1

    print(f"\n  {'Model':30s} | {'Avg Latency':>12s} | {'Avg Tok/s':>10s} | {'Success':>8s}")
    print(f"  {'─' * 30}-+-{'─' * 12}-+-{'─' * 10}-+-{'─' * 8}")
    for model, stats in model_stats.items():
        if stats["latencies"]:
            avg_lat = sum(stats["latencies"]) / len(stats["latencies"])
            avg_tps = sum(stats["tok_per_sec"]) / len(stats["tok_per_sec"])
        else:
            avg_lat = 0
            avg_tps = 0
        total = stats["ok"] + stats["fail"]
        print(f"  {model:30s} | {avg_lat:>10.0f}ms | {avg_tps:>8.1f}/s | {stats['ok']}/{total}")

    # Save results
    output = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "benchmarks": results,
        "subagent_test": subagent_result,
        "summary": {
            model: {
                "avg_latency_ms": round(sum(s["latencies"]) / len(s["latencies"]), 1) if s["latencies"] else 0,
                "avg_tok_per_sec": round(sum(s["tok_per_sec"]) / len(s["tok_per_sec"]), 1) if s["tok_per_sec"] else 0,
                "success_rate": f"{s['ok']}/{s['ok'] + s['fail']}",
            }
            for model, s in model_stats.items()
        },
    }
    out_file = WORKSPACE / ".slate_gemini_benchmark.json"
    out_file.write_text(json.dumps(output, indent=2, default=str), encoding="utf-8")
    print(f"\n  Results saved to: {out_file.name}")
    print("  Benchmark complete.\n")


if __name__ == "__main__":
    main()
