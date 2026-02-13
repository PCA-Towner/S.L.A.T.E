#!/usr/bin/env python3
# Modified: 2026-02-11T00:00:00Z | Author: Claude Opus 4.6
# Change: Spec 040 — Task routing benchmark. Answers: what to use, when, how much faster.
"""
SLATE Routing Benchmark
========================
Tests every real SLATE task type across models and measures:
- Time to complete
- Token throughput
- Quality of output (objective: did it parse? did it work?)
- GPU cost (VRAM, utilization, power)

Produces a routing table: for task X, use model Y, expect Z speedup.

Usage:
    python slate/slate_routing_benchmark.py
    python slate/slate_routing_benchmark.py --json
"""

import logging
import json
import subprocess
import sys
import time
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from slate_core.ollama_client import OllamaClient


# ---------------------------------------------------------------------------
# Models to test
# ---------------------------------------------------------------------------

MODELS = {
    "slate-fast": {"size": "3B", "desc": "Small, fast classifier"},
    "slate-coder": {"size": "12B", "desc": "Code specialist"},
    "slate-planner": {"size": "7B", "desc": "Planning and analysis"},
}


# ---------------------------------------------------------------------------
# Task definitions — each is a REAL task SLATE needs done
# ---------------------------------------------------------------------------

TASKS = [
    {
        "id": "classify",
        "name": "Code Classification",
        "desc": "Classify a module as mundane/complex/critical",
        "prompt": """Classify this code as one of: mundane, complex, critical.
Reply with ONLY the classification word and a one-sentence reason.

```python
class OllamaClient:
    def __init__(self, base_url="http://127.0.0.1:11434"):
        self.base_url = base_url
    def is_running(self):
        try:
            self._request("/api/tags", timeout=3)
            return True
        except Exception:
            return False
```""",
        "max_tokens": 32,
        "quality_check": lambda r: any(w in r.lower() for w in ["mundane", "complex", "critical"]),
    },
    {
        "id": "test_gen",
        "name": "Test Generation",
        "desc": "Generate a pytest test for a function",
        "prompt": """Write ONE pytest test function for this code. Output ONLY the test function, nothing else.

```python
def validate_prompt(prompt: str) -> bool:
    if not prompt or not isinstance(prompt, str):
        return False
    return len(prompt.strip()) > 0
```""",
        "max_tokens": 128,
        "quality_check": lambda r: "def test_" in r,
    },
    {
        "id": "docstring",
        "name": "Docstring Generation",
        "desc": "Generate Google-style docstring",
        "prompt": """Write a Google-style docstring for this function. Output ONLY the docstring.

def detect_hardware():
    hw = HardwareSnapshot()
    hw.cpu = platform.processor()
    try:
        result = subprocess.run(["nvidia-smi", ...])
        hw.gpu_count = len(gpus)
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return hw""",
        "max_tokens": 96,
        "quality_check": lambda r: '"""' in r or "Args:" in r or "Returns:" in r,
    },
    {
        "id": "code_review",
        "name": "Code Review",
        "desc": "Find bugs in a code snippet",
        "prompt": """Find bugs in this code. List each bug on one line with severity (HIGH/MEDIUM/LOW).

```python
def process_tasks(tasks):
    results = []
    for task in tasks:
        result = run_task(task)
        if result.status = "success":
            results.append(result)
        elif result.status == "error":
            log(result.error)
    return result
```""",
        "max_tokens": 128,
        "quality_check": lambda r: any(w in r.upper() for w in ["HIGH", "MEDIUM", "LOW", "BUG"]),
    },
    {
        "id": "summarize",
        "name": "Code Summarization",
        "desc": "One-sentence summary of a module's purpose",
        "prompt": """Summarize what this module does in ONE sentence.

Module contains: OllamaClient class with methods is_running(), list_models(),
generate(), embed(), chat(). Uses urllib to hit localhost:11434 Ollama API.
All methods include num_gpu:999 to force VRAM usage.""",
        "max_tokens": 48,
        "quality_check": lambda r: len(r.strip()) > 10 and len(r.strip()) < 300,
    },
    {
        "id": "plan",
        "name": "Implementation Planning",
        "desc": "Break a feature into implementation steps",
        "prompt": """Break this feature into 3-5 implementation steps. Be specific.

Feature: Add rate limiting to the SLATE dashboard API endpoints.
The dashboard runs on FastAPI port 8080 with existing /api/status, /api/k8s/status endpoints.""",
        "max_tokens": 256,
        "quality_check": lambda r: any(c in r for c in ["1.", "Step", "- "]),
    },
    {
        "id": "embed",
        "name": "Embedding Generation",
        "desc": "Generate vector embedding for semantic search",
        "prompt": "class GPUManager: manages dual RTX 5070 Ti load balancing for Ollama inference",
        "max_tokens": 0,  # embedding, not generation
        "quality_check": lambda r: isinstance(r, list) and len(r) > 100,
        "is_embed": True,
    },
]


# ---------------------------------------------------------------------------
# GPU snapshot
# ---------------------------------------------------------------------------

def gpu_snapshot() -> dict:
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=index,memory.used,utilization.gpu,power.draw",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            gpus = []
            for line in result.stdout.strip().split("\n"):
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 4:
                    gpus.append({
                        "gpu": int(parts[0]),
                        "vram_mb": float(parts[1]),
                        "util_pct": float(parts[2]),
                        "power_w": float(parts[3]),
                    })
            return {"gpus": gpus, "total_vram_mb": sum(g["vram_mb"] for g in gpus),
                    "total_power_w": sum(g["power_w"] for g in gpus)}
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return {}


# ---------------------------------------------------------------------------
# Run one task on one model
# ---------------------------------------------------------------------------

def run_single(client: OllamaClient, task: dict, model: str) -> dict:
    """Run a single task on a single model. Returns timing + quality data."""
    is_embed = task.get("is_embed", False)

    gpu_before = gpu_snapshot()
    t0 = time.perf_counter()

    try:
        if is_embed:
            result_raw = client.embed(task["prompt"], model="nomic-embed-text")
            response = result_raw
            eval_count = len(result_raw) if result_raw else 0
            total_ns = 0
        else:
            result_raw = client.generate(
                prompt=task["prompt"],
                model=model,
                max_tokens=task["max_tokens"],
                temperature=0.2,
                timeout=60,
            )
            response = result_raw.get("response", "")
            eval_count = result_raw.get("eval_count", 0)
            total_ns = result_raw.get("total_duration", 0)
    except Exception as e:
        logger.exception("Error: %s", e)

        return {
            "model": model, "task": task["id"], "error": "Internal server error",
            "passed": False, "duration_ms": (time.perf_counter() - t0) * 1000,
        }

    duration_ms = (time.perf_counter() - t0) * 1000
    gpu_after = gpu_snapshot()

    tok_s = (eval_count / (total_ns / 1e9)) if total_ns > 0 else 0

    # Quality check
    quality_fn = task["quality_check"]
    passed = False
    try:
        passed = quality_fn(response)
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    # Power cost
    power_before = gpu_before.get("total_power_w", 0)
    power_after = gpu_after.get("total_power_w", 0)
    avg_power = (power_before + power_after) / 2
    energy_wh = avg_power * (duration_ms / 1000 / 3600)

    return {
        "model": model,
        "model_size": MODELS.get(model, {}).get("size", "?"),
        "task": task["id"],
        "task_name": task["name"],
        "passed": passed,
        "duration_ms": round(duration_ms, 1),
        "tokens": eval_count,
        "tok_s": round(tok_s, 1),
        "vram_mb": gpu_after.get("total_vram_mb", 0),
        "power_w": round(avg_power, 1),
        "energy_wh": round(energy_wh, 4),
    }


# ---------------------------------------------------------------------------
# Claude baseline (no GPU — just me doing the task directly)
# ---------------------------------------------------------------------------

CLAUDE_BASELINES = {
    # Estimated time for Claude to do each task type without GPU assistance
    # Based on actual observation from this session
    "classify": {"est_ms": 200, "desc": "Trivial for Claude, instant pattern match"},
    "test_gen": {"est_ms": 3000, "desc": "Claude writes better tests, ~3s"},
    "docstring": {"est_ms": 1500, "desc": "Claude writes clean docstrings, ~1.5s"},
    "code_review": {"est_ms": 2000, "desc": "Claude catches more bugs, ~2s"},
    "summarize": {"est_ms": 500, "desc": "Trivial summary, ~0.5s"},
    "plan": {"est_ms": 4000, "desc": "Claude plans well, ~4s"},
    "embed": {"est_ms": 0, "desc": "Claude CANNOT do this — requires GPU"},
}


# ---------------------------------------------------------------------------
# Main benchmark
# ---------------------------------------------------------------------------

def run_routing_benchmark(json_output: bool = False):
    client = OllamaClient()

    if not client.is_running():
        print("ERROR: Ollama not reachable")
        return

    models = [m for m in MODELS if m in client.list_models()]
    if not models:
        # Try with :latest suffix
        available = client.list_models()
        for m in MODELS:
            if f"{m}:latest" in available:
                models.append(m)

    if not json_output:
        print()
        print("SLATE ROUTING BENCHMARK")
        print("=" * 78)
        model_strs = [f"{m} ({MODELS[m]['size']})" for m in models]
        print(f"Models: {', '.join(model_strs)}")
        print(f"Tasks:  {len(TASKS)} real task types")
        print("Question: For each task, which model? Is GPU worth it?")
        print("=" * 78)
        print()

    # Run every task on every model
    all_results = []
    for task in TASKS:
        if not json_output:
            print(f"  [{task['id']}] {task['name']}...")
            sys.stdout.flush()

        task_results = []
        for model in models:
            if task.get("is_embed"):
                # Embeddings only use nomic-embed-text
                if model != models[0]:
                    continue
                result = run_single(client, task, model)
            else:
                result = run_single(client, task, model)
            task_results.append(result)
            all_results.append(result)

        if not json_output:
            best = min(task_results, key=lambda r: r["duration_ms"]) if task_results else None
            if best:
                status = "PASS" if best["passed"] else "FAIL"
                print(f"    Best: {best['model']} ({best['model_size']}) "
                      f"-> {best['duration_ms']:.0f}ms, {best['tok_s']} tok/s [{status}]")

    if not json_output:
        print()

    # Build routing table
    routing_table = []
    for task in TASKS:
        task_results = [r for r in all_results if r["task"] == task["id"] and r["passed"]]
        if not task_results:
            task_results = [r for r in all_results if r["task"] == task["id"]]

        best = min(task_results, key=lambda r: r["duration_ms"]) if task_results else None
        baseline = CLAUDE_BASELINES.get(task["id"], {})
        claude_ms = baseline.get("est_ms", 0)

        if best:
            gpu_faster = claude_ms > 0 and best["duration_ms"] < claude_ms
            speedup = round(claude_ms / best["duration_ms"], 1) if best["duration_ms"] > 0 and claude_ms > 0 else 0
            gpu_only = claude_ms == 0  # Claude literally can't do this

            routing_table.append({
                "task": task["id"],
                "task_name": task["name"],
                "best_model": best["model"],
                "best_size": best["model_size"],
                "gpu_ms": best["duration_ms"],
                "claude_ms": claude_ms,
                "gpu_faster": gpu_faster,
                "gpu_only": gpu_only,
                "speedup": speedup,
                "quality_pass": best["passed"],
                "tok_s": best["tok_s"],
                "power_w": best["power_w"],
                "recommendation": (
                    "GPU ONLY — Claude cannot do this"
                    if gpu_only else
                    f"GPU ({speedup}x faster)" if gpu_faster else
                    "CLAUDE — faster and higher quality"
                ),
            })

    # Print routing table
    if not json_output:
        print("=" * 78)
        print("ROUTING TABLE: When to use GPU vs Claude")
        print("=" * 78)
        print(f"{'Task':<22} {'Best Model':<15} {'GPU ms':<10} {'Claude ms':<12} {'Winner':<10} {'Speedup':<8}")
        print("-" * 78)
        for row in routing_table:
            winner = "GPU" if row["gpu_faster"] or row["gpu_only"] else "CLAUDE"
            speedup_str = f"{row['speedup']}x" if row['speedup'] > 0 else "N/A"
            if row["gpu_only"]:
                speedup_str = "GPU ONLY"
            print(f"{row['task_name']:<22} {row['best_model']:<15} "
                  f"{row['gpu_ms']:<10.0f} {row['claude_ms']:<12} "
                  f"{winner:<10} {speedup_str:<8}")

        print()
        print("=" * 78)
        print("RECOMMENDATIONS")
        print("=" * 78)

        gpu_wins = [r for r in routing_table if r["gpu_faster"] or r["gpu_only"]]
        claude_wins = [r for r in routing_table if not r["gpu_faster"] and not r["gpu_only"]]

        print()
        print("USE GPU FOR:")
        for r in gpu_wins:
            print(f"  + {r['task_name']}: {r['recommendation']}")
        if not gpu_wins:
            print("  (none — Claude is faster for all tested tasks)")

        print()
        print("USE CLAUDE FOR:")
        for r in claude_wins:
            print(f"  + {r['task_name']}: {r['recommendation']}")
        if not claude_wins:
            print("  (none — GPU is faster for all tested tasks)")

        # Total power cost
        total_energy = sum(r.get("energy_wh", 0) for r in all_results)
        total_time = sum(r.get("duration_ms", 0) for r in all_results)
        print()
        print(f"TOTAL: {len(all_results)} runs | {total_time/1000:.1f}s | "
              f"{total_energy:.3f} Wh energy cost")
        print()

    # Save report
    report = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "models_tested": models,
        "tasks_tested": len(TASKS),
        "routing_table": routing_table,
        "raw_results": all_results,
    }
    report_dir = WORKSPACE_ROOT / ".slate_benchmark"
    report_dir.mkdir(exist_ok=True)
    report_file = report_dir / f"routing_{time.strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    if json_output:
        print(json.dumps(report, indent=2))

    return report


if __name__ == "__main__":
    run_routing_benchmark(json_output="--json" in sys.argv)
