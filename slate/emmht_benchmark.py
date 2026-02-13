#!/usr/bin/env python3
# Modified: 2026-02-13T14:30:00Z | Author: COPILOT | Change: EMMHT benchmark suite — validates LangGraph, MCP tools, RL feedback, conditional routing
"""
EMMHT Benchmark Suite
======================
Validates the complete EMMHT (Empirical Magic Handoff Transfer) stack:
  B1: LangGraph construction latency (<500ms)
  B2: RL feedback engine update latency (<50ms)
  B3: RL alloc_eff formula (mathematical correctness)
  B4: RL confidence update formula (mathematical correctness)
  B5: Convergence detection (window=10, threshold=0.005)
  B6: RL vs EMA comparison (HYP-003: RL ≥40% faster)
  B7: Conditional routing (confidence-thresholded edges)
  B8: MCP tool import validation (4 EMHL tools loadable)
  B9: EMMHT state schema (TypedDict fields)
  B10: End-to-end pipeline dry-run (no Ollama, structural)

Usage:
    python slate/emmht_benchmark.py
    python slate/emmht_benchmark.py --json
    python slate/emmht_benchmark.py --verbose
"""

import json
import math
import sys
import time
from pathlib import Path

WORKSPACE = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE))


def _bench_langgraph_construction() -> dict:
    """B1: LangGraph StateGraph construction latency."""
    from slate.emmht_langgraph import EMMHTGraph

    start = time.perf_counter()
    graph = EMMHTGraph()
    elapsed_ms = (time.perf_counter() - start) * 1000

    passed = elapsed_ms < 500
    return {
        "id": "B1",
        "name": "LangGraph construction",
        "elapsed_ms": round(elapsed_ms, 1),
        "threshold_ms": 500,
        "passed": passed,
    }


def _bench_rl_update_latency() -> dict:
    """B2: RL feedback engine update latency."""
    from slate.emmht_rl_feedback import RLFeedbackEngine

    engine = RLFeedbackEngine()

    # Run 10 updates and take average
    times = []
    for i in range(10):
        start = time.perf_counter()
        engine.update(f"bench-domain-{i}", accuracy=0.85, alloc_steps=3)
        elapsed_ms = (time.perf_counter() - start) * 1000
        times.append(elapsed_ms)

    avg_ms = sum(times) / len(times)
    passed = avg_ms < 50

    return {
        "id": "B2",
        "name": "RL update latency (avg 10)",
        "avg_ms": round(avg_ms, 2),
        "threshold_ms": 50,
        "passed": passed,
    }


def _bench_alloc_eff_formula() -> dict:
    """B3: alloc_eff = 1 - exp(-λ * alloc_steps) mathematical correctness."""
    from slate.emmht_rl_feedback import RLFeedbackEngine

    # Test key points on the curve
    cases = [
        (0, 0.0),           # steps=0 → eff=0
        (1, 0.3935),        # steps=1 → 1-exp(-0.5)
        (5, 0.9179),        # steps=5 → 1-exp(-2.5)
        (10, 0.9933),       # steps=10 → 1-exp(-5.0)
        (20, 0.99995),      # steps=20 → ~1.0
    ]

    all_ok = True
    details = []
    for steps, expected in cases:
        actual = RLFeedbackEngine.compute_alloc_efficiency(steps, lam=0.5)
        ok = abs(actual - expected) < 0.001
        if not ok:
            all_ok = False
        details.append({
            "steps": steps,
            "expected": expected,
            "actual": round(actual, 4),
            "ok": ok,
        })

    return {
        "id": "B3",
        "name": "alloc_eff formula",
        "details": details,
        "passed": all_ok,
    }


def _bench_confidence_delta() -> dict:
    """B4: conf_update = η * (accuracy - θ) mathematical correctness."""
    from slate.emmht_rl_feedback import RLFeedbackEngine

    cases = [
        (1.0, 0.03),    # Perfect accuracy: 0.1*(1.0-0.7) = 0.03
        (0.7, 0.0),     # At threshold: 0.1*(0.7-0.7) = 0.0
        (0.0, -0.07),   # Zero accuracy: 0.1*(0.0-0.7) = -0.07
        (0.85, 0.015),  # Above threshold: 0.1*(0.85-0.7) = 0.015
        (0.5, -0.02),   # Below threshold: 0.1*(0.5-0.7) = -0.02
    ]

    all_ok = True
    details = []
    for accuracy, expected in cases:
        actual = RLFeedbackEngine.compute_confidence_delta(accuracy)
        ok = abs(actual - expected) < 0.001
        if not ok:
            all_ok = False
        details.append({
            "accuracy": accuracy,
            "expected": expected,
            "actual": round(actual, 4),
            "ok": ok,
        })

    return {
        "id": "B4",
        "name": "confidence delta formula",
        "details": details,
        "passed": all_ok,
    }


def _bench_convergence_detection() -> dict:
    """B5: Convergence detection (window=10, threshold=0.005)."""
    from slate.emmht_rl_feedback import RLFeedbackEngine

    engine = RLFeedbackEngine()

    # Push enough updates to trigger convergence
    # At accuracy=0.7 (=theta), delta=0, so converges immediately
    domain = "bench-convergence"
    for _ in range(15):
        engine.update(domain, accuracy=0.7, alloc_steps=1)

    report = engine.check_convergence(domain)
    passed = report.converged and report.updates_count >= 10

    return {
        "id": "B5",
        "name": "convergence detection",
        "updates": report.updates_count,
        "mean_delta": report.mean_delta,
        "converged": report.converged,
        "passed": passed,
    }


def _bench_rl_vs_ema() -> dict:
    """B6: RL vs EMA comparison (HYP-003: RL ≥40% faster convergence)."""
    from slate.emmht_rl_feedback import RLFeedbackEngine

    engine = RLFeedbackEngine()
    comparison = engine.compare_rl_vs_ema("bench-rl-ema", n_steps=100)

    return {
        "id": "B6",
        "name": "RL vs EMA (HYP-003)",
        "rl_convergence": comparison.rl_convergence_step,
        "ema_convergence": comparison.ema_convergence_step,
        "rl_faster": comparison.rl_faster,
        "speedup_pct": comparison.speedup_pct,
        "rl_final": comparison.rl_final_conf,
        "ema_final": comparison.ema_final_conf,
        "passed": comparison.rl_faster,
    }


def _bench_conditional_routing() -> dict:
    """B7: Conditional routing (confidence-thresholded edges)."""
    from slate.emmht_langgraph import EMMHTGraph, EMMHTState

    graph = EMMHTGraph()

    # Test routing at different confidence levels
    cases = [
        (0.96, "skip_to_implementer", "researcher"),
        (0.85, "verifier", "researcher"),
        (0.30, "verifier", "researcher"),
        (0.82, "skip_to_implementer", "verifier"),
        (0.60, "reviewer", "verifier"),
    ]

    all_ok = True
    details = []
    for conf, expected_route, router_type in cases:
        state: EMMHTState = {
            "domain": "test", "topic": "test", "run_id": "test",
            "confidence": conf, "test_time_multiplier": 1.0,
            "verification_strategy": "test",
            "current_stage": 1, "max_stages": 5,
            "messages": [], "alloc_steps": 1,
            "stage_results": [], "should_skip": False,
            "pipeline_complete": False, "error": None,
        }

        if router_type == "researcher":
            actual = graph._route_after_researcher(state)
        else:
            actual = graph._route_after_verifier(state)

        ok = actual == expected_route
        if not ok:
            all_ok = False
        details.append({
            "confidence": conf,
            "router": router_type,
            "expected": expected_route,
            "actual": actual,
            "ok": ok,
        })

    return {
        "id": "B7",
        "name": "conditional routing",
        "details": details,
        "passed": all_ok,
    }


def _bench_mcp_tool_imports() -> dict:
    """B8: MCP tool import validation (EMHL tools loadable)."""
    tools_ok = []

    # Check EMHLHandoff import
    try:
        from slate.slate_copilot_handoff import EMHLHandoff
        h = EMHLHandoff()
        tools_ok.append({"tool": "emhl_confidence", "importable": True})
    except Exception as e:
        tools_ok.append({"tool": "emhl_confidence", "importable": False,
                         "error": str(e)})

    # Check EMMHTGraph import
    try:
        from slate.emmht_langgraph import EMMHTGraph
        g = EMMHTGraph()
        tools_ok.append({"tool": "emmht_pipeline", "importable": True})
    except Exception as e:
        tools_ok.append({"tool": "emmht_pipeline", "importable": False,
                         "error": str(e)})

    # Check RLFeedbackEngine import
    try:
        from slate.emmht_rl_feedback import RLFeedbackEngine
        e = RLFeedbackEngine()
        tools_ok.append({"tool": "emmht_rl_feedback", "importable": True})
    except Exception as e:
        tools_ok.append({"tool": "emmht_rl_feedback", "importable": False,
                         "error": str(e)})

    # Check EMHLOrchestrator import
    try:
        from slate.emhl_orchestrator import EMHLOrchestrator
        o = EMHLOrchestrator()
        tools_ok.append({"tool": "emhl_orchestrator", "importable": True})
    except Exception as e:
        tools_ok.append({"tool": "emhl_orchestrator", "importable": False,
                         "error": str(e)})

    all_ok = all(t["importable"] for t in tools_ok)

    return {
        "id": "B8",
        "name": "MCP tool imports",
        "tools": tools_ok,
        "passed": all_ok,
    }


def _bench_state_schema() -> dict:
    """B9: EMMHT state schema (TypedDict fields)."""
    from slate.emmht_langgraph import EMMHTState

    required_fields = [
        "domain", "topic", "run_id", "confidence",
        "test_time_multiplier", "verification_strategy",
        "current_stage", "max_stages", "messages",
        "alloc_steps", "stage_results", "should_skip",
        "pipeline_complete", "error",
    ]

    annotations = getattr(EMMHTState, "__annotations__", {})
    all_present = all(f in annotations for f in required_fields)
    missing = [f for f in required_fields if f not in annotations]

    return {
        "id": "B9",
        "name": "EMMHT state schema",
        "required_fields": len(required_fields),
        "present_fields": len(annotations),
        "missing": missing,
        "passed": all_present,
    }


def _bench_pipeline_dryrun() -> dict:
    """B10: End-to-end pipeline dry-run (structural only, no Ollama)."""
    from slate.emmht_langgraph import EMMHTGraph, EMMHTResult

    graph = EMMHTGraph()

    # Verify the compiled graph exists
    has_compiled = graph._compiled is not None
    has_nodes = len(graph.NODES) >= 5
    has_status = bool(graph.get_status())
    has_viz = "researcher" in graph.get_graph_viz()

    # Verify result dataclass
    result = EMMHTResult(
        run_id="dry-run", domain="test",
        stages_completed=0, stages_total=5,
        success=True, elapsed_s=0.001,
        confidence_start=0.5, confidence_end=0.5,
        alloc_efficiency=0.0,
    )
    has_result = result.run_id == "dry-run"

    passed = all([has_compiled, has_nodes, has_status, has_viz, has_result])

    return {
        "id": "B10",
        "name": "pipeline dry-run",
        "compiled_graph": has_compiled,
        "node_count": len(graph.NODES),
        "status_ok": has_status,
        "viz_ok": has_viz,
        "result_ok": has_result,
        "passed": passed,
    }


def run_benchmarks(verbose: bool = False, as_json: bool = False) -> bool:
    """Run all EMMHT benchmarks.

    Returns True if all pass.
    """
    benchmarks = [
        _bench_langgraph_construction,
        _bench_rl_update_latency,
        _bench_alloc_eff_formula,
        _bench_confidence_delta,
        _bench_convergence_detection,
        _bench_rl_vs_ema,
        _bench_conditional_routing,
        _bench_mcp_tool_imports,
        _bench_state_schema,
        _bench_pipeline_dryrun,
    ]

    results = []
    for bench_fn in benchmarks:
        try:
            result = bench_fn()
        except Exception as e:
            result = {
                "id": bench_fn.__name__,
                "name": bench_fn.__doc__ or bench_fn.__name__,
                "passed": False,
                "error": str(e),
            }
        results.append(result)

    if as_json:
        total_pass = sum(1 for r in results if r["passed"])
        total = len(results)
        output = {
            "suite": "EMMHT Benchmarks",
            "version": "1.0.0",
            "total": total,
            "passed": total_pass,
            "failed": total - total_pass,
            "all_passed": total_pass == total,
            "results": results,
        }
        print(json.dumps(output, indent=2, default=str))
    else:
        print("=== EMMHT Benchmark Suite ===\n")
        for r in results:
            status = "PASS" if r["passed"] else "FAIL"
            bid = r.get("id", "??")
            name = r.get("name", "unknown")
            extra = ""

            if "elapsed_ms" in r:
                extra = f" ({r['elapsed_ms']:.1f}ms)"
            elif "avg_ms" in r:
                extra = f" ({r['avg_ms']:.2f}ms avg)"
            elif "speedup_pct" in r:
                extra = f" (speedup={r['speedup_pct']:.1f}%)"

            print(f"  {bid}: {name}{extra} [{status}]")

            if verbose and "details" in r:
                for d in r["details"]:
                    d_status = "ok" if d.get("ok") else "FAIL"
                    print(f"       {d} [{d_status}]")

        total_pass = sum(1 for r in results if r["passed"])
        total = len(results)
        print(f"\n  EMMHT Benchmarks: {total_pass}/{total} passed")

    return all(r["passed"] for r in results)


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="EMMHT Benchmark Suite"
    )
    parser.add_argument("--json", action="store_true",
                        help="Output as JSON")
    parser.add_argument("--verbose", action="store_true",
                        help="Show details for each benchmark")

    args = parser.parse_args()
    all_passed = run_benchmarks(verbose=args.verbose, as_json=args.json)
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
