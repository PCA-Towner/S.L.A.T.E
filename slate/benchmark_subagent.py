#!/usr/bin/env python3
# Modified: 2026-02-11T09:25:00-05:00 | Author: Gemini (Antigravity)
# Benchmark: 3-pattern subagent delegation comparison
# AI Note: When modifying this file, add a dated comment with your agent name.
"""
SLATE Subagent Pipeline Benchmark
==================================
Compares three inference patterns on identical tasks:

  Pattern A: Antigravity → Ollama (subagent API call) → process response
  Pattern B: Antigravity → Gemini (direct API call) → done
  Pattern C: Antigravity → Gemini API → Ollama subagent (refine/expand) → merge

Each pattern runs the same 3 tasks and measures total latency, 
quality (response length/completeness), and throughput.
"""

import json
import time
import sys
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

WORKSPACE = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE))

# ── Tasks ────────────────────────────────────────────────────────────────────
TASKS = [
    {
        "id": "code_gen",
        "name": "Code Generation",
        "prompt": "Write a Python class called `RateLimiter` that uses a sliding window to enforce requests-per-minute limits. Include __init__(max_rpm), allow() -> bool, and wait_time() -> float methods. No explanation, just the code.",
        "system": "You are a senior Python engineer. Write clean, production-ready code.",
    },
    {
        "id": "analysis",
        "name": "Code Analysis",
        "prompt": "Analyze this function for bugs, performance issues, and edge cases:\n```python\ndef merge_sorted(a, b):\n    result = []\n    i = j = 0\n    while i < len(a) and j < len(b):\n        if a[i] <= b[j]:\n            result.append(a[i])\n            i += 1\n        else:\n            result.append(b[j])\n            j += 1\n    return result\n```\nBe specific and concise.",
        "system": "You are a code reviewer. Be thorough but concise.",
    },
    {
        "id": "planning",
        "name": "Architecture Planning",
        "prompt": "Design a task queue system for an AI agent orchestrator. It needs: priority scheduling, retry with backoff, dead letter queue, and max concurrency. Describe the components and their interactions in under 200 words.",
        "system": "You are a software architect. Be specific and practical.",
    },
]


def call_ollama(prompt: str, system: str = "", model: str = "slate-fast:latest",
                max_tokens: int = 512, timeout: int = 60) -> dict:
    """Direct Ollama API call."""
    url = "http://127.0.0.1:11434/api/generate"
    full_prompt = f"{system}\n\n{prompt}" if system else prompt
    payload = json.dumps({
        "model": model,
        "prompt": full_prompt,
        "stream": False,
        "options": {"temperature": 0.5, "num_predict": max_tokens}
    }).encode("utf-8")

    start = time.time()
    try:
        req = urllib.request.Request(url, data=payload,
                                     headers={"Content-Type": "application/json"})
        resp = urllib.request.urlopen(req, timeout=timeout)
        data = json.loads(resp.read().decode("utf-8"))
        elapsed = (time.time() - start) * 1000

        text = data.get("response", "").strip()
        eval_count = data.get("eval_count", 0)
        eval_duration = data.get("eval_duration", 1)
        tok_per_sec = (eval_count / (eval_duration / 1e9)) if eval_duration > 0 else 0

        return {
            "ok": True, "content": text, "model": model,
            "latency_ms": round(elapsed, 1), "tokens": eval_count,
            "tok_per_sec": round(tok_per_sec, 1), "source": "ollama",
            "char_count": len(text),
        }
    except Exception as e:
        logger.exception("Error: %s", e)

        return {"ok": False, "content": "", "model": model,
                "latency_ms": round((time.time() - start) * 1000, 1),
                "tokens": 0, "tok_per_sec": 0, "source": "ollama",
                "error": "Internal server error", "char_count": 0}


def call_gemini(prompt: str, system: str = "", model: str = "gemini-2.5-flash-lite",
                max_tokens: int = 512) -> dict:
    """Direct Gemini API call with rate limit awareness."""
    from slate.slate_gemini import get_gemini_client
    client = get_gemini_client()

    # Respect rate limits
    wait = client.seconds_until_capacity(model)
    waited = 0
    if wait > 0:
        print(f"      ⏳ RPM limit — waiting {wait:.0f}s...")
        time.sleep(wait + 1)
        waited = wait + 1
    elif wait < 0:
        return {"ok": False, "content": "", "model": model,
                "latency_ms": 0, "tokens": 0, "tok_per_sec": 0,
                "source": "gemini", "error": "Daily limit exhausted", "char_count": 0}

    # Force model
    original = client._select_model
    client._select_model = lambda tt: model

    start = time.time()
    resp = client.chat(prompt, system=system, max_tokens=max_tokens, temperature=0.5)
    elapsed = (time.time() - start) * 1000
    client._select_model = original

    tokens = resp.usage.get("total_tokens", 0) if resp.usage else 0
    content = resp.content.strip() if resp.content else ""
    tok_per_sec = (tokens / (elapsed / 1000)) if elapsed > 0 and tokens > 0 else 0

    return {
        "ok": resp.ok, "content": content, "model": model,
        "latency_ms": round(elapsed, 1), "tokens": tokens,
        "tok_per_sec": round(tok_per_sec, 1), "source": "gemini",
        "error": resp.error, "char_count": len(content), "waited_s": round(waited, 1),
    }


# ══════════════════════════════════════════════════════════════════════════════
# PATTERN A: Antigravity → Ollama subagent → process response
# ══════════════════════════════════════════════════════════════════════════════
def pattern_a(task: dict) -> dict:
    """
    I (Antigravity) dispatch to Ollama as a subagent.
    Ollama generates the response, I process and validate the result.
    """
    t0 = time.time()

    # Step 1: Call Ollama
    ollama_result = call_ollama(task["prompt"], system=task["system"])

    # Step 2: I (Antigravity) process the response — simulate validation
    processing_start = time.time()
    response = ollama_result["content"]
    # Validation: check if response is non-empty, has code blocks if code task, etc.
    has_code = "```" in response or "def " in response or "class " in response
    word_count = len(response.split())
    quality_score = min(10, (word_count // 10)) + (3 if has_code and task["id"] == "code_gen" else 0)
    processing_ms = (time.time() - processing_start) * 1000

    total_ms = (time.time() - t0) * 1000

    return {
        "pattern": "A",
        "pattern_name": "Antigravity → Ollama subagent",
        "ok": ollama_result["ok"],
        "total_ms": round(total_ms, 1),
        "steps": [
            {"name": "Ollama generate", "ms": ollama_result["latency_ms"],
             "tok_per_sec": ollama_result["tok_per_sec"]},
            {"name": "Antigravity process", "ms": round(processing_ms, 1)},
        ],
        "content": response,
        "char_count": len(response),
        "word_count": word_count,
        "quality_score": quality_score,
        "tokens": ollama_result["tokens"],
        "model_chain": [ollama_result["model"]],
    }


# ══════════════════════════════════════════════════════════════════════════════
# PATTERN B: Antigravity → Gemini API (direct) → done
# ══════════════════════════════════════════════════════════════════════════════
def pattern_b(task: dict) -> dict:
    """
    I (Antigravity) call Gemini API directly. No subagent.
    Single hop, cloud inference only.
    """
    t0 = time.time()
    gemini_result = call_gemini(task["prompt"], system=task["system"])
    total_ms = (time.time() - t0) * 1000

    response = gemini_result["content"]
    has_code = "```" in response or "def " in response or "class " in response
    word_count = len(response.split())
    quality_score = min(10, (word_count // 10)) + (3 if has_code and task["id"] == "code_gen" else 0)

    return {
        "pattern": "B",
        "pattern_name": "Direct Gemini API",
        "ok": gemini_result["ok"],
        "total_ms": round(total_ms, 1),
        "steps": [
            {"name": "Gemini API call", "ms": gemini_result["latency_ms"],
             "tok_per_sec": gemini_result["tok_per_sec"]},
        ],
        "content": response,
        "char_count": len(response),
        "word_count": word_count,
        "quality_score": quality_score,
        "tokens": gemini_result["tokens"],
        "model_chain": [gemini_result["model"]],
        "waited_s": gemini_result.get("waited_s", 0),
    }


# ══════════════════════════════════════════════════════════════════════════════
# PATTERN C: Antigravity → Gemini API → Ollama subagent (refine) → merge
# ══════════════════════════════════════════════════════════════════════════════
def pattern_c(task: dict) -> dict:
    """
    I (Antigravity) call Gemini for the initial response,
    then dispatch to Ollama as a subagent to refine/expand,
    then merge both results.
    """
    t0 = time.time()

    # Step 1: Gemini generates initial response
    gemini_result = call_gemini(task["prompt"], system=task["system"])
    gemini_content = gemini_result["content"]

    if not gemini_result["ok"]:
        return {
            "pattern": "C", "pattern_name": "Gemini → Ollama subagent",
            "ok": False, "total_ms": round((time.time() - t0) * 1000, 1),
            "steps": [{"name": "Gemini (failed)", "ms": gemini_result["latency_ms"]}],
            "content": "", "char_count": 0, "word_count": 0, "quality_score": 0,
            "tokens": 0, "model_chain": [],
            "error": gemini_result.get("error", "Gemini failed"),
        }

    # Step 2: Ollama refines/reviews what Gemini produced
    refine_prompt = f"""Review and improve the following response. Fix any issues, add missing details, and output only the improved version:

---
{gemini_content[:1500]}
---

Output ONLY the improved version, no commentary."""

    ollama_result = call_ollama(refine_prompt, system=task["system"])

    # Step 3: Merge — take the refined version if better, otherwise keep original
    merge_start = time.time()
    refined = ollama_result["content"] if ollama_result["ok"] else ""
    # Use refined if it's substantive, otherwise keep Gemini's
    if len(refined) > len(gemini_content) * 0.5:
        final_content = refined
        merge_source = "ollama_refined"
    else:
        final_content = gemini_content
        merge_source = "gemini_original"
    merge_ms = (time.time() - merge_start) * 1000

    total_ms = (time.time() - t0) * 1000
    has_code = "```" in final_content or "def " in final_content or "class " in final_content
    word_count = len(final_content.split())
    quality_score = min(10, (word_count // 10)) + (3 if has_code and task["id"] == "code_gen" else 0)

    return {
        "pattern": "C",
        "pattern_name": "Gemini → Ollama subagent (refine)",
        "ok": True,
        "total_ms": round(total_ms, 1),
        "steps": [
            {"name": "Gemini generate", "ms": gemini_result["latency_ms"],
             "tok_per_sec": gemini_result["tok_per_sec"]},
            {"name": "Ollama refine", "ms": ollama_result["latency_ms"],
             "tok_per_sec": ollama_result["tok_per_sec"]},
            {"name": "Merge/select", "ms": round(merge_ms, 1),
             "source": merge_source},
        ],
        "content": final_content,
        "char_count": len(final_content),
        "word_count": word_count,
        "quality_score": quality_score,
        "tokens": (gemini_result.get("tokens", 0) + ollama_result.get("tokens", 0)),
        "model_chain": [gemini_result["model"], ollama_result["model"]],
    }


def print_result(result: dict, task_name: str):
    """Pretty-print a single pattern result."""
    status = "✅" if result["ok"] else "❌"
    steps = " → ".join(f"{s['name']}({s['ms']:.0f}ms)" for s in result["steps"])
    preview = result["content"][:80].replace("\n", " ") if result["content"] else "(empty)"
    print(f"  {status} [{result['pattern']}] {result['pattern_name']}")
    print(f"     Pipeline: {steps}")
    print(f"     Total: {result['total_ms']:.0f}ms | {result['char_count']} chars | {result['word_count']} words | quality: {result['quality_score']}/13")
    print(f"     Preview: {preview}...")


def main():
    print("╔══════════════════════════════════════════════════════════════════════════╗")
    print("║      SLATE Subagent Pipeline Benchmark — 3 Pattern Comparison          ║")
    print("║  A: Antigravity→Ollama  B: Direct Gemini  C: Gemini→Ollama refine     ║")
    print("╚══════════════════════════════════════════════════════════════════════════╝")
    print(f"  Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Models: Ollama=slate-fast | Gemini=flash-lite")
    print()

    all_results = []

    for task in TASKS:
        print(f"{'━' * 75}")
        print(f"  Task: {task['name']} ({task['id']})")
        print(f"{'━' * 75}")

        # Run all three patterns
        for pattern_fn, label in [
            (pattern_a, "A"),
            (pattern_b, "B"),
            (pattern_c, "C"),
        ]:
            try:
                result = pattern_fn(task)
                result["task_id"] = task["id"]
                result["task_name"] = task["name"]
                print_result(result, task["name"])
                all_results.append(result)
            except Exception as e:
                logger.exception("Error: %s", e)

                print(f"  ❌ [{label}] ERROR: {e}")
                all_results.append({
                    "pattern": label, "ok": False, "error": "Internal server error",
                    "task_id": task["id"], "total_ms": 0,
                })

            time.sleep(0.3)  # Small breather between calls
        print()

    # ── Aggregate Summary ─────────────────────────────────────────────────────
    print("═" * 75)
    print("  AGGREGATE RESULTS")
    print("═" * 75)

    pattern_stats = {}
    for r in all_results:
        p = r["pattern"]
        if p not in pattern_stats:
            pattern_stats[p] = {
                "name": r.get("pattern_name", p),
                "latencies": [], "chars": [], "words": [],
                "quality": [], "ok": 0, "fail": 0,
            }
        if r.get("ok"):
            pattern_stats[p]["latencies"].append(r["total_ms"])
            pattern_stats[p]["chars"].append(r.get("char_count", 0))
            pattern_stats[p]["words"].append(r.get("word_count", 0))
            pattern_stats[p]["quality"].append(r.get("quality_score", 0))
            pattern_stats[p]["ok"] += 1
        else:
            pattern_stats[p]["fail"] += 1

    print(f"\n  {'Pattern':45s} | {'Avg Time':>10s} | {'Avg Chars':>10s} | {'Quality':>8s} | {'Pass':>5s}")
    print(f"  {'─' * 45}-+-{'─' * 10}-+-{'─' * 10}-+-{'─' * 8}-+-{'─' * 5}")

    for p in ["A", "B", "C"]:
        s = pattern_stats.get(p, {})
        if not s:
            continue
        name = f"[{p}] {s['name']}"
        if s["latencies"]:
            avg_t = sum(s["latencies"]) / len(s["latencies"])
            avg_c = sum(s["chars"]) / len(s["chars"])
            avg_q = sum(s["quality"]) / len(s["quality"])
        else:
            avg_t = avg_c = avg_q = 0
        total = s["ok"] + s["fail"]
        print(f"  {name:45s} | {avg_t:>8.0f}ms | {avg_c:>8.0f}ch | {avg_q:>6.1f}/13 | {s['ok']}/{total}")

    # Determine winner
    print()
    winners = {}
    for metric in ["latencies", "chars", "quality"]:
        best_p = None
        best_val = None
        for p, s in pattern_stats.items():
            if not s[metric]:
                continue
            avg = sum(s[metric]) / len(s[metric])
            if metric == "latencies":
                if best_val is None or avg < best_val:
                    best_val = avg
                    best_p = p
            else:
                if best_val is None or avg > best_val:
                    best_val = avg
                    best_p = p
        if best_p:
            winners[metric] = (best_p, pattern_stats[best_p]["name"])

    print("  🏆 Winners:")
    labels = {"latencies": "Fastest", "chars": "Most Detailed", "quality": "Highest Quality"}
    for metric, (p, name) in winners.items():
        print(f"     {labels[metric]:20s}: [{p}] {name}")

    # Save
    output = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "results": all_results,
        "summary": {
            p: {
                "name": s["name"],
                "avg_latency_ms": round(sum(s["latencies"]) / len(s["latencies"]), 1) if s["latencies"] else 0,
                "avg_chars": round(sum(s["chars"]) / len(s["chars"]), 1) if s["chars"] else 0,
                "avg_quality": round(sum(s["quality"]) / len(s["quality"]), 1) if s["quality"] else 0,
                "success": f"{s['ok']}/{s['ok'] + s['fail']}",
            }
            for p, s in pattern_stats.items()
        },
        "winners": {labels.get(m, m): f"[{p}] {n}" for m, (p, n) in winners.items()},
    }
    out_path = WORKSPACE / ".slate_subagent_benchmark.json"
    out_path.write_text(json.dumps(output, indent=2, default=str), encoding="utf-8")
    print(f"\n  Results saved → {out_path.name}")
    print("  Benchmark complete.\n")


if __name__ == "__main__":
    main()
