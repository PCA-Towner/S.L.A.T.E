#!/usr/bin/env python3
"""SLATE HumanEval+ Evaluator — Lightweight local evaluation without torch dependency.
# Modified: 2026-02-11T13:00:00Z | Author: Claude Opus 4.6 | Change: Custom evaluator bypassing evalplus memory issues

Runs all 164 HumanEval solutions against both base and plus test suites.
No multiprocessing pool, no torch import — just sequential exec with timeouts.
"""

import json
import os
import sys
import time
import signal
import traceback
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout

WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_problems(mini: bool = False):
    """Load HumanEval+ problems from cached JSONL."""
    cache_dir = os.path.join(os.environ.get("LOCALAPPDATA", ""), "evalplus", "evalplus", "Cache")
    suffix = "-Mini" if mini else ""
    path = os.path.join(cache_dir, f"HumanEvalPlus{suffix}-v0.1.10.jsonl")
    if not os.path.exists(path):
        # Download via evalplus
        os.environ['OPENBLAS_NUM_THREADS'] = '1'
        if mini:
            from evalplus.data import get_human_eval_plus
            get_human_eval_plus(mini=True)
        else:
            from evalplus.data import get_human_eval_plus
            get_human_eval_plus()

    problems = {}
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                p = json.loads(line)
                problems[p['task_id']] = p
    return problems


def load_solutions(jsonl_path: str) -> dict:
    """Load solutions from JSONL."""
    solutions = {}
    with open(jsonl_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                entry = json.loads(line)
                solutions[entry['task_id']] = entry.get('completion', entry.get('solution', ''))
    return solutions


def run_solution_with_tests(prompt: str, completion: str, test_code: str, entry_point: str,
                            timeout_sec: float = 10.0) -> dict:
    """Execute a solution against test cases in a controlled environment.

    Returns dict with 'passed', 'error', 'runtime_s'.
    """
    # Build the full code: prompt + completion + test
    full_code = prompt + completion + "\n" + test_code + f"\ncheck({entry_point})\n"

    start = time.perf_counter()
    result = {"passed": False, "error": None, "runtime_s": 0.0}

    def execute():
        exec_globals = {}
        exec(full_code, exec_globals)
        return True

    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(execute)
            try:
                future.result(timeout=timeout_sec)
                result["passed"] = True
            except FuturesTimeout:
                result["error"] = "TIMEOUT"
            except Exception as e:
                result["error"] = str(e)
    except Exception as e:
        result["error"] = f"EXEC_ERROR: {str(e)}"

    result["runtime_s"] = round(time.perf_counter() - start, 4)
    return result


def run_base_tests(prompt: str, completion: str, test_code: str, entry_point: str,
                   timeout_sec: float = 10.0) -> dict:
    """Run only the base HumanEval tests (not plus)."""
    return run_solution_with_tests(prompt, completion, test_code, entry_point, timeout_sec)


def run_plus_tests(prompt: str, completion: str, base_input: list, plus_input: list,
                   entry_point: str, contract: str, atol: float,
                   canonical_solution: str, timeout_sec: float = 10.0) -> dict:
    """Run the enhanced plus test cases by comparing against canonical solution."""
    # Build function from prompt + completion
    solution_code = prompt + completion
    canonical_code = prompt + canonical_solution

    start = time.perf_counter()
    result = {"passed": False, "error": None, "runtime_s": 0.0, "failed_inputs": []}

    try:
        # Get canonical results
        canonical_globals = {}
        exec(canonical_code, canonical_globals)
        canonical_fn = canonical_globals[entry_point]

        # Get solution function
        solution_globals = {}
        exec(solution_code, solution_globals)
        solution_fn = solution_globals[entry_point]

        all_inputs = (base_input or []) + (plus_input or [])

        for inp in all_inputs:
            try:
                expected = canonical_fn(*inp)
                actual = solution_fn(*inp)

                if atol > 0:
                    # Float comparison
                    if isinstance(expected, float) and isinstance(actual, float):
                        if abs(expected - actual) > atol:
                            result["failed_inputs"].append(str(inp)[:100])
                            continue
                    elif expected != actual:
                        result["failed_inputs"].append(str(inp)[:100])
                        continue
                elif expected != actual:
                    result["failed_inputs"].append(str(inp)[:100])
                    continue
            except Exception as e:
                result["failed_inputs"].append(f"{str(inp)[:80]} -> {str(e)[:50]}")
                continue

        if not result["failed_inputs"]:
            result["passed"] = True
        else:
            result["error"] = f"{len(result['failed_inputs'])} inputs failed"

    except Exception as e:
        result["error"] = f"SETUP_ERROR: {str(e)}"

    result["runtime_s"] = round(time.perf_counter() - start, 4)
    return result


def evaluate(solutions_path: str, base_only: bool = False, verbose: bool = False):
    """Run full evaluation."""
    print("=== SLATE HumanEval+ Evaluator ===\n")

    # Load problems
    print("Loading HumanEval+ problems...")
    problems = load_problems(mini=False)
    print(f"  {len(problems)} problems loaded")

    # Load solutions
    print(f"Loading solutions from {solutions_path}...")
    solutions = load_solutions(solutions_path)
    print(f"  {len(solutions)} solutions loaded")

    # Run evaluation
    base_pass = 0
    plus_pass = 0
    base_fail = []
    plus_fail = []
    errors = []
    total = 0

    start_time = time.time()

    for task_id, problem in sorted(problems.items()):
        if task_id not in solutions:
            errors.append((task_id, "NO_SOLUTION"))
            continue

        total += 1
        completion = solutions[task_id]
        prompt = problem['prompt']
        entry_point = problem['entry_point']
        test_code = problem['test']

        # Base test
        base_result = run_solution_with_tests(prompt, completion, test_code, entry_point)

        if base_result["passed"]:
            base_pass += 1

            # Plus test (only if base passed)
            if not base_only:
                plus_result = run_plus_tests(
                    prompt, completion,
                    problem.get('base_input', []),
                    problem.get('plus_input', []),
                    entry_point,
                    problem.get('contract', ''),
                    problem.get('atol', 0),
                    problem.get('canonical_solution', ''),
                )
                if plus_result["passed"]:
                    plus_pass += 1
                else:
                    plus_fail.append((task_id, plus_result["error"]))
                    if verbose:
                        print(f"  PLUS_FAIL {task_id}: {plus_result['error']}")
            else:
                plus_pass += 1  # Count as plus pass if base_only
        else:
            base_fail.append((task_id, base_result["error"]))
            if verbose:
                print(f"  BASE_FAIL {task_id}: {base_result['error']}")

    elapsed = time.time() - start_time

    # Results
    base_pct = round(base_pass / total * 100, 1) if total > 0 else 0
    plus_pct = round(plus_pass / total * 100, 1) if total > 0 else 0

    print(f"\n{'='*60}")
    print(f"  RESULTS ({elapsed:.1f}s)")
    print(f"{'='*60}")
    print(f"  Total problems:    {total}")
    print(f"  Base pass:         {base_pass}/{total} ({base_pct}%)")
    if not base_only:
        print(f"  Plus pass:         {plus_pass}/{total} ({plus_pct}%)")
    print(f"  Base failures:     {len(base_fail)}")
    if not base_only:
        print(f"  Plus failures:     {len(plus_fail)}")
    print(f"{'='*60}")

    if base_fail:
        print(f"\nBase failures:")
        for tid, err in sorted(base_fail):
            print(f"  {tid}: {err[:120]}")

    if plus_fail and not base_only:
        print(f"\nPlus failures (passed base, failed plus):")
        for tid, err in sorted(plus_fail):
            print(f"  {tid}: {err[:120]}")

    # Save results
    results = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "total": total,
        "base_pass": base_pass,
        "base_pct": base_pct,
        "plus_pass": plus_pass,
        "plus_pct": plus_pct,
        "base_failures": [{"task_id": t, "error": e} for t, e in base_fail],
        "plus_failures": [{"task_id": t, "error": e} for t, e in plus_fail],
        "elapsed_s": round(elapsed, 1),
    }

    results_path = os.path.join(WORKSPACE, ".slate_benchmark", "humaneval_results.json")
    with open(results_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to {results_path}")

    return results


if __name__ == "__main__":
    solutions = os.path.join(WORKSPACE, ".slate_benchmark", "humaneval_solutions.jsonl")
    base_only = "--base-only" in sys.argv
    verbose = "--verbose" in sys.argv or "-v" in sys.argv

    if "--help" in sys.argv:
        print("Usage: humaneval_evaluator.py [--base-only] [--verbose]")
        print("  --base-only  Only run base HumanEval tests (not plus)")
        print("  --verbose    Show each failure as it happens")
        sys.exit(0)

    evaluate(solutions, base_only=base_only, verbose=verbose)
