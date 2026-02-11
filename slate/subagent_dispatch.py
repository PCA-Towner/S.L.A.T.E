#!/usr/bin/env python3
"""Dispatch to slate-planner for task priority analysis.
# Modified: 2026-02-11T06:05:00Z | Author: COPILOT | Change: Local subagent dispatch for task prioritization
"""
import json
import urllib.request
import time
import os

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def dispatch_to_model(model: str, prompt: str, max_tokens: int = 300, temperature: float = 0.3) -> dict:
    """Generic dispatch to a local Ollama model."""
    payload = json.dumps({
        "model": model,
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
    resp = urllib.request.urlopen(req, timeout=120)
    result = json.loads(resp.read().decode("utf-8"))
    elapsed = time.perf_counter() - start

    eval_count = result.get("eval_count", 0)
    eval_dur = result.get("eval_duration", 0) / 1e9

    return {
        "model": model,
        "response": result.get("response", "").strip(),
        "elapsed_s": round(elapsed, 3),
        "tokens": eval_count,
        "pure_tok_per_s": round(eval_count / eval_dur, 1) if eval_dur > 0 else 0,
    }


def analyze_tasks():
    """Use slate-planner to analyze current task queue."""
    tasks_path = os.path.join(WORKSPACE, "current_tasks.json")
    with open(tasks_path, "r", encoding="utf-8") as f:
        tasks = json.load(f)

    task_list = tasks.get("tasks", [])
    task_summary = []
    for t in task_list[:20]:
        task_summary.append(f"- [{t.get('status', '?')}] {t.get('title', '?')}")
    task_text = "\n".join(task_summary)

    prompt = f"""Analyze this SLATE task queue and identify the top 3 priorities. For each, state: task name, why it matters, and what agent should handle it (ALPHA=coding, BETA=testing, GAMMA=planning, COPILOT=orchestration).

Current tasks:
{task_text}

Respond in this format:
PRIORITY 1: [task] | Reason: [why] | Agent: [which]
PRIORITY 2: [task] | Reason: [why] | Agent: [which]
PRIORITY 3: [task] | Reason: [why] | Agent: [which]"""

    print("=" * 70)
    print("  Dispatching to slate-planner for task analysis...")
    print("=" * 70)

    result = dispatch_to_model("slate-planner", prompt, max_tokens=300, temperature=0.3)

    print(f"\n  SLATE-PLANNER ANALYSIS ({result['tokens']} tokens, "
          f"{result['elapsed_s']:.1f}s, {result['pure_tok_per_s']:.0f} tok/s)")
    print("-" * 70)
    print(result["response"])
    print("=" * 70)

    return result


def classify_task(task_description: str) -> dict:
    """Use slate-fast to classify a task."""
    prompt = (
        f"Classify this task as exactly one of: code/test/plan/docs/fix/deploy. "
        f"Task: {task_description}. Answer with just the category word."
    )

    result = dispatch_to_model("slate-fast", prompt, max_tokens=10, temperature=0.1)
    return result


def generate_code(code_prompt: str) -> dict:
    """Use slate-coder for code generation."""
    result = dispatch_to_model("slate-coder", code_prompt, max_tokens=500, temperature=0.2)
    return result


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--classify":
        task = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else "Add tests for GPU manager"
        r = classify_task(task)
        print(f"Classification: {r['response']} ({r['elapsed_s']:.2f}s)")
    elif len(sys.argv) > 1 and sys.argv[1] == "--code":
        prompt = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else "Write a health check function"
        r = generate_code(prompt)
        print(f"\n{r['response']}")
        print(f"\n({r['tokens']} tokens, {r['elapsed_s']:.1f}s, {r['pure_tok_per_s']:.0f} tok/s)")
    else:
        analyze_tasks()
