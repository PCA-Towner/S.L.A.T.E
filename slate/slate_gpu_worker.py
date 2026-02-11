#!/usr/bin/env python3
# Modified: 2026-02-11T00:00:00Z | Author: Claude Opus 4.6
# Change: GPU worker — offloads batch test generation to local models
"""
SLATE GPU Worker — Batch Test Generator
=========================================
Uses routing benchmark data: test gen is 9.7x faster on GPU.
Generates test skeletons for modules with no test coverage.

Usage:
    python slate/slate_gpu_worker.py --generate-tests
    python slate/slate_gpu_worker.py --generate-tests --max 5
"""

import json
import sys
import time
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from slate_core.ollama_client import OllamaClient


def get_untested_modules() -> list[dict]:
    """Find slate modules with no test file."""
    slate_dir = WORKSPACE_ROOT / "slate"
    tests_dir = WORKSPACE_ROOT / "tests"

    untested = []
    for py_file in sorted(slate_dir.glob("*.py")):
        if py_file.name.startswith("__"):
            continue

        # Check for corresponding test file
        test_name = f"test_{py_file.name}"
        test_path = tests_dir / test_name

        if not test_path.exists():
            # Read first 60 lines to get class/function signatures
            try:
                lines = py_file.read_text(encoding="utf-8").split("\n")[:60]
                header = "\n".join(lines)
            except Exception:
                header = ""

            untested.append({
                "module": py_file.name,
                "module_path": str(py_file),
                "test_path": str(test_path),
                "header": header,
            })

    return untested


def generate_test_for_module(client: OllamaClient, module: dict) -> dict:
    """Use GPU to generate test skeleton for one module."""
    t0 = time.perf_counter()

    result = client.generate(
        prompt=f"""Write pytest tests for this Python module. Focus on:
1. Class instantiation (if classes exist)
2. Method return types
3. Error handling paths
4. Edge cases

Module: {module['module']}

```python
{module['header']}
```

Write ONLY pytest test code. Use unittest.mock for external deps.
Start with imports. No explanations.""",
        model="slate-fast",  # Routing benchmark says: fastest for test gen
        max_tokens=512,
        temperature=0.3,
        system="You are a pytest test writer. Output only valid Python test code. No markdown fences.",
        timeout=90,
    )

    duration_ms = (time.perf_counter() - t0) * 1000
    response = result.get("response", "")
    eval_count = result.get("eval_count", 0)
    total_ns = result.get("total_duration", 0)
    tok_s = (eval_count / (total_ns / 1e9)) if total_ns > 0 else 0

    # Clean output
    clean = response.strip()
    if "```python" in clean:
        clean = clean.split("```python", 1)[1]
    if "```" in clean:
        clean = clean.rsplit("```", 1)[0]
    clean = clean.strip()

    # Validate it looks like test code
    has_tests = "def test_" in clean

    return {
        "module": module["module"],
        "test_path": module["test_path"],
        "generated": clean,
        "has_tests": has_tests,
        "tokens": eval_count,
        "tok_s": round(tok_s, 1),
        "duration_ms": round(duration_ms, 1),
    }


def batch_generate_tests(max_modules: int = 10) -> dict:
    """Generate tests for multiple untested modules."""
    client = OllamaClient()

    if not client.is_running():
        return {"error": "Ollama offline"}

    untested = get_untested_modules()
    to_process = untested[:max_modules]

    print(f"\nSLATE GPU WORKER — Test Generation")
    print(f"=" * 60)
    print(f"Untested modules: {len(untested)}")
    print(f"Processing: {len(to_process)}")
    print(f"Model: slate-fast (3B) — 9.7x faster than Claude for this task")
    print(f"=" * 60)
    print()

    results = []
    saved = 0
    total_tokens = 0
    t_total = time.perf_counter()

    for mod in to_process:
        print(f"  Generating: test_{mod['module']}...", end=" ", flush=True)
        result = generate_test_for_module(client, mod)
        results.append(result)
        total_tokens += result.get("tokens", 0)

        if result["has_tests"]:
            # Save the generated test
            test_path = Path(result["test_path"])
            # Add standard header
            content = (
                f"# Modified: 2026-02-11T00:00:00Z | Author: GPU (slate-fast) + Claude Opus 4.6\n"
                f"# Change: Auto-generated test skeleton for {mod['module']}\n"
                f'"""Tests for slate/{mod["module"]} — GPU-generated skeleton."""\n\n'
                f"{result['generated']}\n"
            )
            test_path.write_text(content, encoding="utf-8")
            saved += 1
            print(f"SAVED ({result['tok_s']} tok/s, {result['duration_ms']:.0f}ms)")
        else:
            print(f"SKIP (no test functions generated)")

    total_time = time.perf_counter() - t_total

    print()
    print(f"=" * 60)
    print(f"Generated: {saved}/{len(to_process)} test files")
    print(f"Tokens: {total_tokens} | Time: {total_time:.1f}s")
    print(f"Avg: {total_tokens/len(to_process):.0f} tokens/module, "
          f"{total_time/len(to_process):.1f}s/module")
    print(f"=" * 60)

    return {
        "untested_total": len(untested),
        "processed": len(to_process),
        "saved": saved,
        "total_tokens": total_tokens,
        "total_time_s": round(total_time, 1),
        "results": results,
    }


if __name__ == "__main__":
    max_n = 10
    for i, arg in enumerate(sys.argv):
        if arg == "--max" and i + 1 < len(sys.argv):
            try:
                max_n = int(sys.argv[i + 1])
            except ValueError:
                pass

    if "--generate-tests" in sys.argv:
        batch_generate_tests(max_modules=max_n)
    else:
        print("Usage: python slate/slate_gpu_worker.py --generate-tests [--max N]")
