#!/usr/bin/env python3
# Modified: 2026-02-12T07:30:00Z | Author: COPILOT | Change: Unit tests for benchmark_optimizations.py — auto-warm, alias classify, cache dedup, adaptive reduce
"""
Tests for Empirical Magic Optimization Benchmark
==================================================
Validates the 4 benchmark scenarios in benchmark_optimizations.py
without requiring Ollama — all Ollama calls are mocked.
"""

from unittest.mock import patch, MagicMock


from slate.subagent_router import SubagentRouter
import unittest


# ═══════════════════════════════════════════════════════════════════════════════
# §1 — Auto-warm benchmark (Test 1 from benchmark_optimizations)
# ═══════════════════════════════════════════════════════════════════════════════

class TestAutoWarmBenchmark:
    def test_warm_returns_timing_dict(self):
        """warm_models() returns model→timing dict."""
        router = SubagentRouter(caller="bench", auto_warm=False)
        mock_resp = MagicMock()
        mock_resp.read.return_value = b'{"response": ""}'
        with patch("urllib.request.urlopen", return_value=mock_resp):
            times = router.warm_models()
            assert isinstance(times, dict)
            for model in {"slate-fast", "slate-coder", "slate-planner"}:
                assert model in times
                assert times[model] >= 0

    def test_classify_after_warm_is_fast(self):
        """Classify on pre-warmed router uses alias match — 0 dispatches."""
        router = SubagentRouter(caller="bench", auto_warm=True)
        router._warm_models_set = {"slate-fast", "slate-coder", "slate-planner"}
        results = [router.classify(f"implement task {i}") for i in range(5)]
        assert all(r == "code" for r in results)
        assert router._session_stats["dispatches"] == 0


# ═══════════════════════════════════════════════════════════════════════════════
# §2 — Alias-first classify (Test 2 from benchmark_optimizations)
# ═══════════════════════════════════════════════════════════════════════════════

class TestAliasFirstBenchmark:
    ALIASES = [
        ("implement dark mode", "code"),
        ("validate the output", "test"),
        ("analyze performance", "plan"),
        ("document the API", "docs"),
        ("fix the login bug", "fix"),
        ("deploy to production", "deploy"),
        ("write unit tests", "code"),  # "write" → code
        ("create a dashboard", "code"),  # "create" → code
        ("verify the results", "test"),  # "verify" → test
        ("debug the crash", "fix"),  # "debug" → fix
        ("research best practices", "plan"),  # "research" → plan
        ("build the pipeline", "code"),  # "build" → code
    ]

    def test_all_aliases_match(self):
        router = SubagentRouter(caller="bench", auto_warm=False)
        for prompt, expected in self.ALIASES:
            result = router.classify(prompt)
            assert result == expected, f"'{prompt}' → '{result}' (expected '{expected}')"

    def test_zero_dispatches(self):
        router = SubagentRouter(caller="bench", auto_warm=False)
        for prompt, _ in self.ALIASES:
            router.classify(prompt)
        assert router._session_stats["dispatches"] == 0


# ═══════════════════════════════════════════════════════════════════════════════
# §3 — Cache dedup (Test 3 from benchmark_optimizations)
# ═══════════════════════════════════════════════════════════════════════════════

class TestCacheDedup:
    def test_repeated_classify_zero_dispatches(self):
        """10x same classify → 0 dispatches (alias match on first word)."""
        router = SubagentRouter(caller="bench", auto_warm=False)
        results = [router.classify("fix the broken GPU endpoint") for _ in range(10)]
        assert all(r == "fix" for r in results)
        assert router._session_stats["dispatches"] == 0

    def test_cache_consistent_results(self):
        """Repeated calls return same result."""
        router = SubagentRouter(caller="bench", auto_warm=False)
        first = router.classify("implement a new caching layer")
        for _ in range(9):
            assert router.classify("implement a new caching layer") == first


# ═══════════════════════════════════════════════════════════════════════════════
# §4 — Adaptive reduce threshold (Test 4 from benchmark_optimizations)
# ═══════════════════════════════════════════════════════════════════════════════

class TestAdaptiveReduceThreshold:
    def test_75_tokens_skipped(self):
        """75-token input → skipped=True (under 100 threshold)."""
        router = SubagentRouter(caller="bench", auto_warm=False)
        text = " ".join(["word"] * 75)
        result = router.reduce(text, task_type="code")
        assert result.skipped is True
        assert result.overhead_ms == 0.0

    def test_50_tokens_skipped(self):
        """50-token input → skipped (was 50 threshold before, now 100)."""
        router = SubagentRouter(caller="bench", auto_warm=False)
        text = " ".join(["word"] * 50)
        result = router.reduce(text, task_type="code")
        assert result.skipped is True

    def test_stats_reflect_skips(self):
        router = SubagentRouter(caller="bench", auto_warm=False)
        for _ in range(5):
            router.reduce(" ".join(["word"] * 75))
        stats = router.session_stats()
        assert stats["reduce_skipped_net_loss"] == 5


# ═══════════════════════════════════════════════════════════════════════════════
# §5 — End-to-end integration (mocked Ollama)
# ═══════════════════════════════════════════════════════════════════════════════

class TestBenchmarkEndToEnd:
    def test_full_benchmark_assertions(self):
        """Replicate the assertions from benchmark_optimizations.py main()."""
        # Test 2 assertions: alias-first dispatches == 0
        router = SubagentRouter(caller="bench", auto_warm=False)
        aliases = [
            "implement dark mode", "validate the output", "analyze performance",
            "document the API", "fix the login bug", "deploy to production",
            "write unit tests", "create a dashboard", "verify the results",
            "debug the crash", "research best practices", "build the pipeline",
        ]
        for t in aliases:
            router.classify(t)
        assert router._session_stats["dispatches"] == 0

        # Test 3 assertions: cache dispatches == 0
        router2 = SubagentRouter(caller="bench", auto_warm=False)
        for _ in range(10):
            router2.classify("fix the broken GPU endpoint")
        assert router2._session_stats["dispatches"] == 0

        # Test 4 assertions: short output skipped
        router3 = SubagentRouter(caller="bench", auto_warm=False)
        result = router3.reduce(" ".join(["word"] * 75), task_type="code")
        assert result.skipped is True
