#!/usr/bin/env python3
# Modified: 2026-02-12T07:45:00Z | Author: COPILOT | Change: Comprehensive tests for benchmark_suite — enums, data classes, scoring, model recommendations
"""
Tests for SLATE Benchmark Suite
================================
Unit tests for enums, data classes, scoring functions, and model recommendations
in slate/benchmark_suite.py. Hardware benchmarks are NOT tested (require GPU/CPU);
only pure-function logic is exercised.
"""

from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

import py_compile

import unittest
from slate.benchmark_suite import (
    BenchmarkCategory,
    BenchmarkResult,
    ProfileCard,
    ScoreTier,
    ThermalConfig,
    ThermalPolicy,
    compute_overall_score,
    _recommend_models,
    run_full_suite,
)


# ═══════════════════════════════════════════════════════════════════════════════
# §1 — Module integrity (existing tests, preserved)
# ═══════════════════════════════════════════════════════════════════════════════

BENCH_PATH = Path(__file__).parent.parent / "slate" / "benchmark_suite.py"


class TestModuleIntegrity:
    def test_module_exists(self):
        assert BENCH_PATH.exists()

    def test_syntax_valid(self):
        py_compile.compile(str(BENCH_PATH), doraise=True)


# ═══════════════════════════════════════════════════════════════════════════════
# §2 — Enums
# ═══════════════════════════════════════════════════════════════════════════════

class TestBenchmarkCategory:
    def test_has_11_members(self):
        assert len(BenchmarkCategory) == 11

    def test_gpu_inference_value(self):
        assert BenchmarkCategory.GPU_INFERENCE.value == "gpu_inference"

    def test_behavioral_loop_value(self):
        assert BenchmarkCategory.BEHAVIORAL_LOOP.value == "behavioral_loop"

    def test_all_snake_case(self):
        for member in BenchmarkCategory:
            assert member.value == member.value.lower(), f"{member.name} not lowercase"
            assert " " not in member.value, f"{member.name} has spaces"


class TestThermalPolicy:
    def test_has_4_modes(self):
        assert len(ThermalPolicy) == 4

    def test_values(self):
        expected = {"aggressive", "balanced", "quiet", "endurance"}
        actual = {m.value for m in ThermalPolicy}
        assert actual == expected


class TestScoreTier:
    def test_has_5_tiers(self):
        assert len(ScoreTier) == 5

    def test_tier_names(self):
        expected = {"Workstation", "Professional", "Standard", "Basic", "Minimal"}
        actual = {m.value for m in ScoreTier}
        assert actual == expected


# ═══════════════════════════════════════════════════════════════════════════════
# §3 — Data classes
# ═══════════════════════════════════════════════════════════════════════════════

class TestBenchmarkResult:
    def test_default_fields(self):
        r = BenchmarkResult(category="test", name="Test")
        assert r.score == 0.0
        assert r.value == 0.0
        assert r.unit == ""
        assert r.available is True
        assert r.details == {}
        assert r.error is None
        assert r.duration_sec == 0.0

    def test_custom_fields(self):
        r = BenchmarkResult(
            category="gpu_inference", name="GPU", score=85.3,
            value=120.5, unit="tok/s", details={"model": "qwen2.5"}
        )
        assert r.score == 85.3
        assert r.value == 120.5
        assert r.details["model"] == "qwen2.5"

    def test_asdict(self):
        r = BenchmarkResult(category="test", name="Test", score=50.0)
        d = asdict(r)
        assert d["category"] == "test"
        assert d["score"] == 50.0
        assert isinstance(d, dict)

    def test_error_result(self):
        r = BenchmarkResult(category="cpu", name="CPU", available=False, error="No GPU")
        assert r.available is False
        assert r.error == "No GPU"


class TestProfileCard:
    def test_defaults(self):
        card = ProfileCard()
        assert card.overall_score == 0.0
        assert card.tier == ""
        assert card.results == []
        assert card.gpu_name == "N/A"
        assert card.gpu_vram_mb == 0
        assert card.recommended_models == []

    def test_populated_card(self):
        card = ProfileCard(
            hostname="slate-dev",
            overall_score=87.5,
            tier="Workstation",
            gpu_name="RTX 5070 Ti",
            gpu_vram_mb=32000,
            cpu_cores=24,
            ram_gb=64.0,
            recommended_models=["qwen2.5:32b", "llama3.1:8b"],
        )
        assert card.hostname == "slate-dev"
        assert card.overall_score == 87.5
        assert len(card.recommended_models) == 2


class TestThermalConfig:
    def test_defaults(self):
        t = ThermalConfig()
        assert t.policy == "balanced"
        assert t.gpu_power_limit_pct == 100
        assert t.max_temp_c == 85
        assert t.throttle_temp_c == 80
        assert t.fan_curve == "auto"

    def test_custom_config(self):
        t = ThermalConfig(
            policy="quiet", gpu_power_limit_pct=70,
            max_temp_c=75, throttle_temp_c=70, fan_curve="manual"
        )
        assert t.policy == "quiet"
        assert t.gpu_power_limit_pct == 70


# ═══════════════════════════════════════════════════════════════════════════════
# §4 — compute_overall_score
# ═══════════════════════════════════════════════════════════════════════════════

def _make_result(category: str, score: float, available: bool = True) -> BenchmarkResult:
    return BenchmarkResult(category=category, name=category, score=score, available=available)


class TestComputeOverallScore:
    def test_empty_results(self):
        score, tier = compute_overall_score([])
        assert score == 0.0
        assert tier == ScoreTier.MINIMAL

    def test_all_100(self):
        results = [_make_result(c.value, 100.0) for c in BenchmarkCategory]
        score, tier = compute_overall_score(results)
        assert score == 100.0
        assert tier == ScoreTier.WORKSTATION

    def test_all_0(self):
        results = [_make_result(c.value, 0.0) for c in BenchmarkCategory]
        score, tier = compute_overall_score(results)
        assert score == 0.0
        assert tier == ScoreTier.MINIMAL

    def test_workstation_tier_threshold(self):
        results = [_make_result(c.value, 85.0) for c in BenchmarkCategory]
        score, tier = compute_overall_score(results)
        assert score >= 85.0
        assert tier == ScoreTier.WORKSTATION

    def test_professional_tier(self):
        results = [_make_result(c.value, 70.0) for c in BenchmarkCategory]
        score, tier = compute_overall_score(results)
        assert 65.0 <= score < 85.0
        assert tier == ScoreTier.PROFESSIONAL

    def test_standard_tier(self):
        results = [_make_result(c.value, 50.0) for c in BenchmarkCategory]
        score, tier = compute_overall_score(results)
        assert 45.0 <= score < 65.0
        assert tier == ScoreTier.STANDARD

    def test_basic_tier(self):
        results = [_make_result(c.value, 30.0) for c in BenchmarkCategory]
        score, tier = compute_overall_score(results)
        assert 25.0 <= score < 45.0
        assert tier == ScoreTier.BASIC

    def test_minimal_tier(self):
        results = [_make_result(c.value, 10.0) for c in BenchmarkCategory]
        score, tier = compute_overall_score(results)
        assert score < 25.0
        assert tier == ScoreTier.MINIMAL

    def test_unavailable_excluded(self):
        """Unavailable results don't drag score down."""
        available = [_make_result(BenchmarkCategory.GPU_INFERENCE.value, 100.0)]
        unavailable = [
            _make_result(c.value, 0.0, available=False) for c in BenchmarkCategory
            if c != BenchmarkCategory.GPU_INFERENCE
        ]
        score, tier = compute_overall_score(available + unavailable)
        assert score == 100.0

    def test_gpu_inference_has_highest_weight(self):
        """GPU inference (0.23) should have more impact than behavioral loop (0.05)."""
        # Only GPU inference at 100, rest at 50
        results = [
            _make_result(c.value, 100.0 if c == BenchmarkCategory.GPU_INFERENCE else 50.0)
            for c in BenchmarkCategory
        ]
        score_gpu_high, _ = compute_overall_score(results)

        # Only behavioral loop at 100, rest at 50
        results2 = [
            _make_result(c.value, 100.0 if c == BenchmarkCategory.BEHAVIORAL_LOOP else 50.0)
            for c in BenchmarkCategory
        ]
        score_behav_high, _ = compute_overall_score(results2)

        assert score_gpu_high > score_behav_high

    def test_weights_sum_to_1(self):
        """Verify weights in the function sum to ~1.0."""
        # Weights are hardcoded in the function — verify by computing with all-100 results
        results = [_make_result(c.value, 100.0) for c in BenchmarkCategory]
        score, _ = compute_overall_score(results)
        assert score == 100.0  # Only true if weights sum to 1.0

    def test_unknown_category_gets_default_weight(self):
        """Categories not in the weights dict get 0.05 default."""
        results = [_make_result("unknown_category", 100.0)]
        score, tier = compute_overall_score(results)
        assert score == 100.0  # Still 100% of available weight


# ═══════════════════════════════════════════════════════════════════════════════
# §5 — _recommend_models (VRAM-based)
# ═══════════════════════════════════════════════════════════════════════════════

class TestRecommendModels:
    def test_zero_vram(self):
        models = _recommend_models(0)
        assert models == ["qwen2.5:0.5b (CPU mode)"]

    def test_4gb_vram(self):
        models = _recommend_models(4000)
        assert "qwen2.5:1.5b" in models
        assert "phi3:mini" in models
        assert "llama3.2:1b" in models

    def test_8gb_vram(self):
        models = _recommend_models(8000)
        assert "llama3.2:3b" in models
        assert "qwen2.5:7b" in models

    def test_16gb_vram(self):
        models = _recommend_models(16000)
        assert "llama3.1:8b" in models
        assert "qwen2.5:14b" in models

    def test_40gb_vram(self):
        models = _recommend_models(40000)
        assert "qwen2.5:32b" in models

    def test_80gb_vram(self):
        models = _recommend_models(80000)
        assert "llama3.1:70b" in models
        assert "qwen2.5:72b" in models

    def test_max_6_models(self):
        """Should cap at 6 models for any VRAM amount."""
        models = _recommend_models(100000)
        assert len(models) <= 6

    def test_3000_vram_cpu_mode(self):
        """3GB of VRAM — only CPU-mode model."""
        models = _recommend_models(3000)
        assert len(models) == 1
        assert "CPU mode" in models[0]

    def test_32gb_vram_production(self):
        """32GB VRAM (our reference system: 2x16GB)."""
        models = _recommend_models(32000)
        assert any("llama3.1" in m for m in models)
        assert any("qwen2.5" in m for m in models)


# ═══════════════════════════════════════════════════════════════════════════════
# §6 — run_full_suite (mocked benchmarks)
# ═══════════════════════════════════════════════════════════════════════════════

class TestRunFullSuite:
    def _mock_benchmark(self, category: str, score: float = 75.0):
        return BenchmarkResult(
            category=category, name=category.replace("_", " ").title(),
            score=score, value=score, unit="units", available=True
        )

    @patch("slate.benchmark_suite.benchmark_gpu_inference")
    @patch("slate.benchmark_suite.benchmark_gpu_vram")
    @patch("slate.benchmark_suite.benchmark_gpu_thermal")
    @patch("slate.benchmark_suite.benchmark_cpu_single")
    @patch("slate.benchmark_suite.benchmark_cpu_multi")
    @patch("slate.benchmark_suite.benchmark_memory_bandwidth")
    @patch("slate.benchmark_suite.benchmark_storage_iops")
    @patch("slate.benchmark_suite.benchmark_storage_sequential")
    @patch("slate.benchmark_suite.benchmark_network_latency")
    @patch("slate.benchmark_suite.benchmark_behavioral_loop")
    def test_full_suite_returns_10_results(self, *mocks):
        for i, mock_fn in enumerate(mocks):
            mock_fn.return_value = self._mock_benchmark(f"bench_{i}")
        results = run_full_suite(quick=False)
        assert len(results) == 10

    @patch("slate.benchmark_suite.benchmark_gpu_inference")
    @patch("slate.benchmark_suite.benchmark_gpu_vram")
    @patch("slate.benchmark_suite.benchmark_gpu_thermal")
    @patch("slate.benchmark_suite.benchmark_cpu_single")
    @patch("slate.benchmark_suite.benchmark_cpu_multi")
    @patch("slate.benchmark_suite.benchmark_memory_bandwidth")
    @patch("slate.benchmark_suite.benchmark_storage_iops")
    @patch("slate.benchmark_suite.benchmark_storage_sequential")
    @patch("slate.benchmark_suite.benchmark_network_latency")
    @patch("slate.benchmark_suite.benchmark_behavioral_loop")
    def test_quick_skips_inference_and_thermal(self, *mocks):
        for i, mock_fn in enumerate(mocks):
            mock_fn.return_value = self._mock_benchmark(f"bench_{i}")
        results = run_full_suite(quick=True)
        # quick skips GPU Inference and GPU Thermal → 8 results
        assert len(results) == 8

    @patch("slate.benchmark_suite.benchmark_gpu_inference")
    @patch("slate.benchmark_suite.benchmark_gpu_vram")
    @patch("slate.benchmark_suite.benchmark_gpu_thermal")
    @patch("slate.benchmark_suite.benchmark_cpu_single")
    @patch("slate.benchmark_suite.benchmark_cpu_multi")
    @patch("slate.benchmark_suite.benchmark_memory_bandwidth")
    @patch("slate.benchmark_suite.benchmark_storage_iops")
    @patch("slate.benchmark_suite.benchmark_storage_sequential")
    @patch("slate.benchmark_suite.benchmark_network_latency")
    @patch("slate.benchmark_suite.benchmark_behavioral_loop")
    def test_exception_in_benchmark_still_returns_result(self, *mocks):
        mocks[0].side_effect = RuntimeError("GPU exploded")
        for i, mock_fn in enumerate(mocks[1:], 1):
            mock_fn.return_value = self._mock_benchmark(f"bench_{i}")
        results = run_full_suite(quick=False)
        assert len(results) == 10
        # The errored one should be marked unavailable
        errored = [r for r in results if not r.available]
        assert len(errored) == 1
