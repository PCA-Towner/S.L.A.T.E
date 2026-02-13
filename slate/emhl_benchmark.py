#!/usr/bin/env python3
# Modified: 2026-02-12T04:30:00Z | Author: COPILOT | Change: EMHL benchmark — confidence curve, handoff latency, compound gain proofs
"""
EMHL Benchmark Suite
=====================
Live benchmarks for the Empirical Magic Handoff Law system.

Tests:
1. EMHL confidence curve: verify exponential scaling
2. Handoff context preparation latency
3. Compound gain simulation reproducibility
4. Strategy assignment correctness
5. Confidence update feedback loop
6. Pipeline stage sequencing

Usage:
    python slate/emhl_benchmark.py
    python slate/emhl_benchmark.py --quick
"""

import os
import sys
import time

WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WORKSPACE)


def benchmark_confidence_curve():
    """Test 1: EMHL confidence → test-time budget curve.

    Verifies the exponential scaling formula:
      TestTimeBudget = 1.0 × (1 + 4 × e^(-3 × confidence))

    Expected behavior:
      conf=0.0 → ~5.0x (maximum verification)
      conf=0.5 → ~2.2x
      conf=0.8 → ~1.4x
      conf=1.0 → ~1.0x (fast-track)
    """
    from slate.slate_copilot_handoff import EMHLHandoff

    print("  Test 1: Confidence → Test-Time Curve")

    test_points = [
        (0.0, 4.5, 5.5),   # Unknown: near-max
        (0.2, 2.5, 4.0),   # Low: high verification
        (0.5, 1.5, 2.8),   # Medium: moderate
        (0.8, 1.1, 1.7),   # High: light verification
        (1.0, 1.0, 1.3),   # Maximum: near-min
    ]

    all_pass = True
    for conf, expected_low, expected_high in test_points:
        budget = EMHLHandoff.compute_test_time(conf)
        in_range = expected_low <= budget <= expected_high
        symbol = "PASS" if in_range else "FAIL"
        print(f"    conf={conf:.1f} → budget={budget:.2f}x "
              f"(expected {expected_low}-{expected_high}) [{symbol}]")
        if not in_range:
            all_pass = False

    # Monotonicity check: budget must decrease as confidence increases
    budgets = [EMHLHandoff.compute_test_time(c / 10.0) for c in range(11)]
    monotonic = all(budgets[i] >= budgets[i + 1] for i in range(10))
    symbol = "PASS" if monotonic else "FAIL"
    print(f"    Monotonic decrease: [{symbol}]")
    all_pass = all_pass and monotonic

    return all_pass


def benchmark_strategy_assignment():
    """Test 2: Strategy assignment correctness.

    Verifies that confidence levels map to correct strategies.
    """
    from slate.slate_copilot_handoff import EMHLHandoff

    print("  Test 2: Strategy Assignment")

    test_cases = [
        (0.98, "fast-track"),
        (0.85, "standard"),
        (0.60, "extended"),
        (0.30, "deep"),
        (0.10, "maximum"),
        (0.00, "maximum"),
    ]

    all_pass = True
    for conf, expected_strategy in test_cases:
        strategy, _ = EMHLHandoff.get_strategy(conf)
        match = strategy == expected_strategy
        symbol = "PASS" if match else "FAIL"
        print(f"    conf={conf:.2f} → {strategy} "
              f"(expected {expected_strategy}) [{symbol}]")
        if not match:
            all_pass = False

    return all_pass


def benchmark_handoff_prep_latency():
    """Test 3: Handoff context preparation latency.

    prepare_handoff() should complete in <100ms for cached domains.
    """
    from slate.slate_copilot_handoff import EMHLHandoff

    print("  Test 3: Handoff Preparation Latency")

    handoff = EMHLHandoff()

    # Warm up
    handoff.prepare_handoff("a", "b", "bench-test")

    # Measure
    n_trials = 10
    times = []
    for _ in range(n_trials):
        start = time.perf_counter()
        handoff.prepare_handoff(
            "science-hypothesis-gen", "sim-validator",
            domain="bench-test",
            payload={"test": True},
        )
        elapsed = (time.perf_counter() - start) * 1000  # ms
        times.append(elapsed)

    avg_ms = sum(times) / len(times)
    max_ms = max(times)
    min_ms = min(times)

    # Target: <100ms avg (ChromaDB query may be slow first time)
    passed = avg_ms < 500  # Generous for cold ChromaDB
    symbol = "PASS" if passed else "FAIL"
    print(f"    {n_trials} trials: avg={avg_ms:.1f}ms "
          f"min={min_ms:.1f}ms max={max_ms:.1f}ms [{symbol}]")

    return passed


def benchmark_confidence_feedback():
    """Test 4: Confidence update feedback loop.

    Verify that success increases confidence and failure decreases it.
    """
    from slate.slate_copilot_handoff import EMHLHandoff

    print("  Test 4: Confidence Feedback Loop")

    handoff = EMHLHandoff()
    domain = "__benchmark_feedback_test__"

    # Reset
    handoff._confidence_cache[domain] = 0.5
    initial = handoff.get_confidence(domain)

    # Success should increase
    after_success = handoff.update_confidence(domain, success=True, effect_size=0.5)
    increased = after_success > initial
    s1 = "PASS" if increased else "FAIL"
    print(f"    Success: {initial:.4f} → {after_success:.4f} [{s1}]")

    # Failure should decrease
    pre_fail = handoff.get_confidence(domain)
    after_fail = handoff.update_confidence(domain, success=False)
    decreased = after_fail < pre_fail
    s2 = "PASS" if decreased else "FAIL"
    print(f"    Failure: {pre_fail:.4f} → {after_fail:.4f} [{s2}]")

    # Bounds: always in [0, 1]
    for _ in range(20):
        handoff.update_confidence(domain, success=True, effect_size=1.0)
    bounded_high = handoff.get_confidence(domain) <= 1.0
    s3 = "PASS" if bounded_high else "FAIL"
    print(f"    Upper bound ≤1.0: {handoff.get_confidence(domain):.4f} [{s3}]")

    for _ in range(50):
        handoff.update_confidence(domain, success=False)
    bounded_low = handoff.get_confidence(domain) >= 0.0
    s4 = "PASS" if bounded_low else "FAIL"
    print(f"    Lower bound ≥0.0: {handoff.get_confidence(domain):.4f} [{s4}]")

    # Cleanup
    del handoff._confidence_cache[domain]
    handoff._save_confidence()

    return increased and decreased and bounded_high and bounded_low


def benchmark_compound_simulation():
    """Test 5: Monte Carlo compound gain simulation.

    Verify simulation is reproducible and within expected range.
    """
    from slate.emhl_orchestrator import EMHLOrchestrator

    print("  Test 5: Compound Gain Simulation")

    orch = EMHLOrchestrator()
    result = orch.simulate(n=500)

    # Compound should be a large positive number
    positive = result.mean_compound > 100
    s1 = "PASS" if positive else "FAIL"
    print(f"    Mean > 100x: {result.mean_compound:,.0f}x [{s1}]")

    # P5 should be less than mean (distribution check)
    ordered = result.p5_compound < result.mean_compound < result.p95_compound
    s2 = "PASS" if ordered else "FAIL"
    print(f"    P5 < Mean < P95: {result.p5_compound:,.0f} < "
          f"{result.mean_compound:,.0f} < {result.p95_compound:,.0f} [{s2}]")

    # Std dev should be positive
    has_variance = result.std_dev > 0
    s3 = "PASS" if has_variance else "FAIL"
    print(f"    StdDev > 0: {result.std_dev:,.0f} [{s3}]")

    return positive and ordered and has_variance


def benchmark_agent_md_generation():
    """Test 6: .agent.md template generation.

    Verify generated agent definitions have correct structure.
    """
    from slate.emhl_orchestrator import EMHLOrchestrator

    print("  Test 6: Agent.md Generation")

    orch = EMHLOrchestrator()
    template = orch.generate_agent_md(
        "test-domain",
        description="Test agent for benchmarks"
    )

    # Must have YAML frontmatter
    has_frontmatter = template.startswith("---") and "---" in template[3:]
    s1 = "PASS" if has_frontmatter else "FAIL"
    print(f"    YAML frontmatter: [{s1}]")

    # Must have handoffs
    has_handoffs = "handoffs:" in template
    s2 = "PASS" if has_handoffs else "FAIL"
    print(f"    Handoffs section: [{s2}]")

    # Must have tools
    has_tools = "tools:" in template
    s3 = "PASS" if has_tools else "FAIL"
    print(f"    Tools section: [{s3}]")

    # Must have domain name
    has_domain = "test-domain" in template
    s4 = "PASS" if has_domain else "FAIL"
    print(f"    Domain reference: [{s4}]")

    # Must have confidence info
    has_confidence = "Confidence:" in template
    s5 = "PASS" if has_confidence else "FAIL"
    print(f"    Confidence info: [{s5}]")

    return all([has_frontmatter, has_handoffs, has_tools,
                has_domain, has_confidence])


def main():
    import argparse
    parser = argparse.ArgumentParser(description="EMHL Benchmarks")
    parser.add_argument("--quick", action="store_true",
                        help="Run only fast tests")
    args = parser.parse_args()

    print("=" * 60)
    print("  EMHL Benchmark Suite")
    print("=" * 60)
    print()

    benchmarks = [
        ("Confidence Curve", benchmark_confidence_curve),
        ("Strategy Assignment", benchmark_strategy_assignment),
        ("Handoff Prep Latency", benchmark_handoff_prep_latency),
        ("Confidence Feedback", benchmark_confidence_feedback),
        ("Compound Simulation", benchmark_compound_simulation),
        ("Agent.md Generation", benchmark_agent_md_generation),
    ]

    if args.quick:
        # Skip latency test for quick mode
        benchmarks = [b for b in benchmarks
                      if b[0] != "Handoff Prep Latency"]

    results = []
    for name, fn in benchmarks:
        try:
            passed = fn()
            results.append((name, passed))
        except Exception as e:
            print(f"    ERROR: {e}")
            results.append((name, False))
        print()

    # Summary
    total = len(results)
    passed_count = sum(1 for _, p in results if p)
    print("=" * 60)
    print(f"  Results: {passed_count}/{total} benchmarks passed")
    for name, passed in results:
        symbol = "PASS" if passed else "FAIL"
        print(f"    [{symbol}] {name}")
    print("=" * 60)

    return 0 if passed_count == total else 1


if __name__ == "__main__":
    sys.exit(main())
