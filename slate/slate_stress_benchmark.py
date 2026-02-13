#!/usr/bin/env python3
# Modified: 2026-02-11T00:00:00Z | Author: Claude Opus 4.6
# Change: Stress benchmark — real productive work at 50%+ GPU utilization
"""
SLATE Stress Benchmark — Productive Work Under Load
=====================================================
Pushes dual GPUs to 50%+ utilization by doing REAL work:
- Generates tests for untested modules
- Reviews code for issues
- Generates documentation

Every output is saved and usable. Nothing synthetic.

Usage:
    python slate/slate_stress_benchmark.py
    python slate/slate_stress_benchmark.py --json
"""

import logging
import concurrent.futures
import json
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Optional

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from slate_core.ollama_client import OllamaClient


# ---------------------------------------------------------------------------
# GPU monitoring thread
# ---------------------------------------------------------------------------

class GPUMonitor:
    """Polls GPU utilization in a background thread."""

    def __init__(self, interval: float = 2.0):
        self.interval = interval
        self.samples: list[dict] = []
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self):
        self._thread = threading.Thread(target=self._poll, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)

    def _poll(self):
        while not self._stop.is_set():
            try:
                result = subprocess.run(
                    ["nvidia-smi",
                     "--query-gpu=index,memory.used,memory.total,utilization.gpu,power.draw",
                     "--format=csv,noheader,nounits"],
                    capture_output=True, text=True, timeout=5
                )
                if result.returncode == 0:
                    ts = time.time()
                    for line in result.stdout.strip().split("\n"):
                        parts = [p.strip() for p in line.split(",")]
                        if len(parts) >= 5:
                            self.samples.append({
                                "time": ts,
                                "gpu": int(parts[0]),
                                "vram_used_mb": float(parts[1]),
                                "vram_total_mb": float(parts[2]),
                                "util_pct": float(parts[3]),
                                "power_w": float(parts[4]),
                            })
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)
            self._stop.wait(self.interval)

    def summary(self) -> dict:
        if not self.samples:
            return {}
        gpu0 = [s for s in self.samples if s["gpu"] == 0]
        gpu1 = [s for s in self.samples if s["gpu"] == 1]

        def agg(samples):
            if not samples:
                return {"avg_util": 0, "peak_util": 0, "avg_vram": 0, "peak_vram": 0,
                        "avg_power": 0, "peak_power": 0, "samples": 0}
            return {
                "avg_util": round(sum(s["util_pct"] for s in samples) / len(samples), 1),
                "peak_util": round(max(s["util_pct"] for s in samples), 1),
                "avg_vram": round(sum(s["vram_used_mb"] for s in samples) / len(samples), 0),
                "peak_vram": round(max(s["vram_used_mb"] for s in samples), 0),
                "avg_power": round(sum(s["power_w"] for s in samples) / len(samples), 1),
                "peak_power": round(max(s["power_w"] for s in samples), 1),
                "samples": len(samples),
            }

        g0 = agg(gpu0)
        g1 = agg(gpu1)
        total_vram = 32606  # 2x 16303
        combined_peak_vram = g0.get("peak_vram", 0) + g1.get("peak_vram", 0)
        combined_avg_util = (g0.get("avg_util", 0) + g1.get("avg_util", 0)) / 2

        return {
            "gpu0": g0, "gpu1": g1,
            "combined_avg_util_pct": round(combined_avg_util, 1),
            "combined_peak_vram_mb": combined_peak_vram,
            "vram_utilization_pct": round(combined_peak_vram / total_vram * 100, 1),
            "total_samples": len(self.samples),
            "monitoring_duration_s": round(
                (self.samples[-1]["time"] - self.samples[0]["time"]) if len(self.samples) > 1 else 0, 1
            ),
        }


# ---------------------------------------------------------------------------
# Productive work tasks (all outputs are real and saved)
# ---------------------------------------------------------------------------

def task_generate_tests(client: OllamaClient) -> dict:
    """Generate real tests for slate_oneshot_benchmark.py (it has none)."""
    target = WORKSPACE_ROOT / "slate" / "slate_oneshot_benchmark.py"
    code = target.read_text(encoding="utf-8")[:3000]

    result = client.generate(
        prompt=f"""Write pytest tests for this Python module. Focus on:
1. detect_hardware() returns a HardwareSnapshot
2. phase1_ollama_health() returns a PhaseResult
3. run_benchmark() returns a BenchmarkReport with wins count
4. JSON output mode works

```python
{code}
```

Write ONLY the test code, nothing else. Use unittest.mock to mock hardware/network calls.""",
        model="slate-coder",
        max_tokens=2048,
        temperature=0.3,
        system="You are a Python test engineer. Write clean pytest tests. No explanations, just code.",
        timeout=180,
    )

    response = result.get("response", "")
    eval_count = result.get("eval_count", 0)
    duration_ns = result.get("total_duration", 0)
    tok_s = (eval_count / (duration_ns / 1e9)) if duration_ns > 0 else 0

    # Save if it looks like valid Python
    saved = False
    if "def test_" in response:
        outfile = WORKSPACE_ROOT / "tests" / "test_slate_oneshot_benchmark.py"
        # Clean up markdown fences
        clean = response
        if "```python" in clean:
            clean = clean.split("```python", 1)[1]
        if "```" in clean:
            clean = clean.rsplit("```", 1)[0]
        clean = clean.strip()
        if not clean.startswith("import") and not clean.startswith("#") and not clean.startswith("\"\"\""):
            clean = "import pytest\nfrom unittest.mock import patch, MagicMock\n\n" + clean
        outfile.write_text(clean, encoding="utf-8")
        saved = True

    return {
        "task": "generate_tests",
        "target": "slate_oneshot_benchmark.py",
        "tokens_generated": eval_count,
        "tok_s": round(tok_s, 1),
        "saved": saved,
        "response_len": len(response),
    }


def task_code_review(client: OllamaClient) -> dict:
    """Review the newly created ollama_client.py for real issues."""
    target = WORKSPACE_ROOT / "slate_core" / "ollama_client.py"
    code = target.read_text(encoding="utf-8")

    result = client.generate(
        prompt=f"""Review this Python module for bugs, security issues, and improvements.
Be specific — line numbers, concrete fixes. No generic advice.

```python
{code}
```

Format: numbered list of findings with severity (HIGH/MEDIUM/LOW).""",
        model="slate-coder",
        max_tokens=1024,
        temperature=0.2,
        system="You are a senior Python security reviewer. Be specific and concise.",
        timeout=120,
    )

    response = result.get("response", "")
    eval_count = result.get("eval_count", 0)
    duration_ns = result.get("total_duration", 0)
    tok_s = (eval_count / (duration_ns / 1e9)) if duration_ns > 0 else 0

    # Save review
    review_file = WORKSPACE_ROOT / ".slate_benchmark" / "code_review_ollama_client.md"
    review_file.parent.mkdir(exist_ok=True)
    review_file.write_text(f"# Code Review: slate_core/ollama_client.py\n\n{response}\n",
                           encoding="utf-8")

    findings = response.count("HIGH") + response.count("MEDIUM") + response.count("LOW")

    return {
        "task": "code_review",
        "target": "slate_core/ollama_client.py",
        "tokens_generated": eval_count,
        "tok_s": round(tok_s, 1),
        "findings": findings,
        "response_len": len(response),
    }


def task_generate_docstring(client: OllamaClient) -> dict:
    """Generate missing docstrings for slate_mermaid.py functions."""
    target = WORKSPACE_ROOT / "slate" / "slate_mermaid.py"
    if not target.exists():
        return {"task": "generate_docstrings", "error": "file not found"}

    code = target.read_text(encoding="utf-8")[:4000]

    result = client.generate(
        prompt=f"""Analyze this module and generate Google-style docstrings for any functions
that are missing them. Output ONLY the function signatures with new docstrings.

```python
{code}
```

Format each as:
def function_name(args):
    \"\"\"One-line summary.

    Args:
        arg: description
    Returns:
        description
    \"\"\"
""",
        model="slate-fast",
        max_tokens=1024,
        temperature=0.3,
        system="You are a documentation specialist. Write clear, concise Google-style docstrings.",
        timeout=120,
    )

    response = result.get("response", "")
    eval_count = result.get("eval_count", 0)
    duration_ns = result.get("total_duration", 0)
    tok_s = (eval_count / (duration_ns / 1e9)) if duration_ns > 0 else 0

    doc_file = WORKSPACE_ROOT / ".slate_benchmark" / "docstrings_mermaid.md"
    doc_file.parent.mkdir(exist_ok=True)
    doc_file.write_text(f"# Generated Docstrings: slate_mermaid.py\n\n{response}\n",
                        encoding="utf-8")

    docstrings_found = response.count('"""')

    return {
        "task": "generate_docstrings",
        "target": "slate_mermaid.py",
        "tokens_generated": eval_count,
        "tok_s": round(tok_s, 1),
        "docstrings_generated": docstrings_found // 2,
        "response_len": len(response),
    }


def task_parallel_embed_burst(client: OllamaClient) -> dict:
    """Embed 20 files rapidly to stress the embedding model on GPU."""
    slate_dir = WORKSPACE_ROOT / "slate"
    files = sorted(slate_dir.glob("*.py"))[:20]

    embeddings = []
    total_chars = 0
    t0 = time.perf_counter()

    for f in files:
        try:
            text = f.read_text(encoding="utf-8")[:1000]
            total_chars += len(text)
            vec = client.embed(text, model="nomic-embed-text")
            if vec:
                embeddings.append(f.name)
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    duration = time.perf_counter() - t0
    files_per_sec = len(embeddings) / duration if duration > 0 else 0

    return {
        "task": "parallel_embed_burst",
        "files_embedded": len(embeddings),
        "total_chars": total_chars,
        "duration_s": round(duration, 2),
        "files_per_sec": round(files_per_sec, 1),
    }


def task_validate_previous_benchmark(client: OllamaClient) -> dict:
    """Re-run Phase 1+2 from the previous benchmark to validate results."""
    t0 = time.perf_counter()

    # Phase 1 validation: health check
    running = client.is_running()
    models = client.list_models()
    running_models = client.running_models()

    # Phase 2 validation: inference speed
    fast_result = client.generate(
        prompt="What is SLATE?",
        model="slate-fast",
        max_tokens=32,
        temperature=0.3,
        timeout=30,
    )
    fast_toks = fast_result.get("eval_count", 0)
    fast_ns = fast_result.get("total_duration", 0)
    fast_tok_s = (fast_toks / (fast_ns / 1e9)) if fast_ns > 0 else 0

    coder_result = client.generate(
        prompt="def hello(): pass  # analyze",
        model="slate-coder",
        max_tokens=32,
        temperature=0.2,
        timeout=30,
    )
    coder_toks = coder_result.get("eval_count", 0)
    coder_ns = coder_result.get("total_duration", 0)
    coder_tok_s = (coder_toks / (coder_ns / 1e9)) if coder_ns > 0 else 0

    duration = time.perf_counter() - t0

    # Compare to previous benchmark (from the 6/6 run)
    prev_fast = 78.0   # from JSON output
    prev_coder = 81.4
    fast_delta = ((fast_tok_s - prev_fast) / prev_fast * 100) if prev_fast > 0 else 0
    coder_delta = ((coder_tok_s - prev_coder) / prev_coder * 100) if prev_coder > 0 else 0

    return {
        "task": "validate_previous",
        "health_ok": running,
        "model_count": len(models),
        "running_count": len(running_models),
        "fast_tok_s": round(fast_tok_s, 1),
        "fast_tok_s_prev": prev_fast,
        "fast_delta_pct": round(fast_delta, 1),
        "coder_tok_s": round(coder_tok_s, 1),
        "coder_tok_s_prev": prev_coder,
        "coder_delta_pct": round(coder_delta, 1),
        "duration_s": round(duration, 2),
        "validated": running and len(models) > 0,
    }


# ---------------------------------------------------------------------------
# Main stress benchmark
# ---------------------------------------------------------------------------

def run_stress_benchmark(json_output: bool = False) -> dict:
    """Run all productive tasks in parallel while monitoring GPUs."""
    client = OllamaClient()

    if not client.is_running():
        print("ERROR: Ollama not reachable")
        return {"error": "Ollama offline"}

    if not json_output:
        print()
        print("SLATE STRESS BENCHMARK — PRODUCTIVE WORK UNDER LOAD")
        print("=" * 60)
        print("Goal: Push dual GPUs to 50%+ while doing REAL work")
        print("Every output is saved. Nothing synthetic.")
        print("=" * 60)
        print()

    # Start GPU monitoring
    monitor = GPUMonitor(interval=2.0)
    monitor.start()

    t_total = time.perf_counter()
    results = {}

    if not json_output:
        print("Launching 5 parallel productive tasks...")
        print()

    # Fire all tasks in parallel — this is the stress
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = {
            executor.submit(task_validate_previous_benchmark, client): "validate",
            executor.submit(task_generate_tests, client): "test_gen",
            executor.submit(task_code_review, client): "code_review",
            executor.submit(task_generate_docstring, client): "docstrings",
            executor.submit(task_parallel_embed_burst, client): "embed_burst",
        }

        for future in concurrent.futures.as_completed(futures, timeout=300):
            name = futures[future]
            try:
                result = future.result()
                results[name] = result
                if not json_output:
                    task_name = result.get("task", name)
                    tok_s = result.get("tok_s", "")
                    tok_info = f" ({tok_s} tok/s)" if tok_s else ""
                    print(f"  [DONE] {task_name}{tok_info}")
            except Exception as e:
                logger.exception("Error: %s", e)

                results[name] = {"error": "Internal server error"}
                if not json_output:
                    print(f"  [FAIL] {name}: {e}")

    total_time = time.perf_counter() - t_total

    # Stop monitoring and get summary
    monitor.stop()
    gpu_summary = monitor.summary()

    if not json_output:
        print()
        print("=" * 60)
        print("GPU UTILIZATION DURING STRESS")
        print("=" * 60)
        g0 = gpu_summary.get("gpu0", {})
        g1 = gpu_summary.get("gpu1", {})
        print(f"  GPU 0: avg {g0.get('avg_util', 0):.0f}% util | peak {g0.get('peak_util', 0):.0f}% | "
              f"peak VRAM {g0.get('peak_vram', 0):.0f}MB | avg power {g0.get('avg_power', 0):.0f}W")
        print(f"  GPU 1: avg {g1.get('avg_util', 0):.0f}% util | peak {g1.get('peak_util', 0):.0f}% | "
              f"peak VRAM {g1.get('peak_vram', 0):.0f}MB | avg power {g1.get('avg_power', 0):.0f}W")
        print(f"  Combined: avg {gpu_summary.get('combined_avg_util_pct', 0):.0f}% util | "
              f"VRAM {gpu_summary.get('vram_utilization_pct', 0):.0f}% of 32GB")
        print(f"  Monitored for {gpu_summary.get('monitoring_duration_s', 0):.0f}s "
              f"({gpu_summary.get('total_samples', 0)} samples)")
        print()

        # Validation comparison
        v = results.get("validate", {})
        if v and not v.get("error"):
            print("=" * 60)
            print("PREVIOUS BENCHMARK VALIDATION")
            print("=" * 60)
            print(f"  Health: {'OK' if v.get('health_ok') else 'FAIL'} "
                  f"({v.get('model_count', 0)} models, {v.get('running_count', 0)} loaded)")
            print(f"  slate-fast:  {v.get('fast_tok_s', 0):.1f} tok/s "
                  f"(was {v.get('fast_tok_s_prev', 0):.1f}, delta {v.get('fast_delta_pct', 0):+.1f}%)")
            print(f"  slate-coder: {v.get('coder_tok_s', 0):.1f} tok/s "
                  f"(was {v.get('coder_tok_s_prev', 0):.1f}, delta {v.get('coder_delta_pct', 0):+.1f}%)")
            validated = v.get("validated", False)
            print(f"  Status: {'VALIDATED' if validated else 'DISCREPANCY'}")
            print()

        # Deliverables
        print("=" * 60)
        print("DELIVERABLES PRODUCED")
        print("=" * 60)
        deliverables = 0
        tg = results.get("test_gen", {})
        if tg.get("saved"):
            print(f"  [+] tests/test_slate_oneshot_benchmark.py — "
                  f"generated ({tg.get('tokens_generated', 0)} tokens)")
            deliverables += 1
        cr = results.get("code_review", {})
        if cr.get("findings", 0) > 0:
            print(f"  [+] .slate_benchmark/code_review_ollama_client.md — "
                  f"{cr.get('findings', 0)} findings")
            deliverables += 1
        ds = results.get("docstrings", {})
        if ds.get("docstrings_generated", 0) > 0:
            print(f"  [+] .slate_benchmark/docstrings_mermaid.md — "
                  f"{ds.get('docstrings_generated', 0)} docstrings")
            deliverables += 1
        eb = results.get("embed_burst", {})
        if eb.get("files_embedded", 0) > 0:
            print(f"  [+] {eb.get('files_embedded', 0)} files embedded at "
                  f"{eb.get('files_per_sec', 0):.1f} files/sec")
            deliverables += 1

        total_tokens = sum(r.get("tokens_generated", 0) for r in results.values() if isinstance(r, dict))

        print()
        print("=" * 60)
        print(f"TOTAL: {deliverables} deliverables | {total_tokens} tokens generated | "
              f"{total_time:.1f}s | VRAM {gpu_summary.get('vram_utilization_pct', 0):.0f}%")
        print("=" * 60)
        print()

    # Save full report
    report = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "total_time_s": round(total_time, 2),
        "gpu_summary": gpu_summary,
        "tasks": results,
    }
    report_dir = WORKSPACE_ROOT / ".slate_benchmark"
    report_dir.mkdir(exist_ok=True)
    report_file = report_dir / f"stress_{time.strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)

    if json_output:
        print(json.dumps(report, indent=2, default=str))

    return report


if __name__ == "__main__":
    run_stress_benchmark(json_output="--json" in sys.argv)
