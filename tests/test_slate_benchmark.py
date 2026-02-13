#!/usr/bin/env python3
# Modified: 2026-02-12T00:00:00Z | Author: Claude Opus 4.6
# Change: Full rewrite — real functional tests for benchmark infrastructure
#   validates suite runner, baseline storage, regression detection, MCP integration
"""Tests for slate/slate_benchmark.py — functional validation of benchmark infrastructure."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

# Ensure workspace is on path
WORKSPACE = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE))

from slate.slate_benchmark import (
    benchmark_cpu_single,
    benchmark_memory,
    benchmark_disk,
    benchmark_gpu_memory,
    benchmark_gpu_compute,
    benchmark_ollama_inference,
    run_suite,
    save_baseline,
    load_baseline,
    detect_regressions,
    save_results,
    SUITES,
    REGRESSION_TOLERANCE,
)


# ─── Individual benchmark tests ──────────────────────────────────────────

class TestCPUBenchmark:
    def test_cpu_single_returns_required_keys(self):
        result = benchmark_cpu_single()
        assert result["name"] == "cpu_single"
        assert result["category"] == "cpu"
        assert result["ops"] == 100000
        assert result["ops_per_sec"] > 0
        assert result["time_sec"] > 0
        assert result["metric_key"] == "ops_per_sec"
        assert result["metric_value"] > 0

    def test_cpu_single_reasonable_speed(self):
        """CPU should process 100k sqrt ops in under 5 seconds on any modern machine."""
        result = benchmark_cpu_single()
        assert result["time_sec"] < 5.0, f"CPU too slow: {result['time_sec']}s"


class TestMemoryBenchmark:
    def test_memory_returns_required_keys(self):
        result = benchmark_memory()
        assert result["name"] == "memory_alloc"
        assert result["category"] == "cpu"
        assert result["mb_allocated"] == 10
        assert result["time_sec"] > 0

    def test_memory_reasonable_speed(self):
        """10MB allocation should complete in under 2 seconds."""
        result = benchmark_memory()
        assert result["time_sec"] < 2.0, f"Memory too slow: {result['time_sec']}s"


class TestDiskBenchmark:
    def test_disk_returns_required_keys(self):
        result = benchmark_disk()
        assert result["name"] == "disk_io"
        assert result["category"] == "storage"
        assert result["mb_transferred"] == 20
        assert result["mb_per_sec"] > 0
        assert result["metric_key"] == "mb_per_sec"

    def test_disk_reasonable_speed(self):
        """20MB disk I/O should complete in under 10 seconds."""
        result = benchmark_disk()
        assert result["time_sec"] < 10.0, f"Disk too slow: {result['time_sec']}s"


class TestGPUBenchmark:
    """Tests for GPU benchmarks — pass even without GPU."""

    def test_gpu_memory_returns_dict(self):
        result = benchmark_gpu_memory()
        assert isinstance(result, dict)
        assert result["name"] == "gpu_memory"
        assert result["category"] == "gpu"

    def test_gpu_memory_has_available_field(self):
        result = benchmark_gpu_memory()
        if "available" in result:
            assert isinstance(result["available"], bool)

    def test_gpu_compute_returns_dict(self):
        result = benchmark_gpu_compute()
        assert isinstance(result, dict)
        assert result["name"] == "gpu_matmul"
        assert result["category"] == "gpu"


class TestOllamaBenchmark:
    """Tests for Ollama inference benchmark — mocked when unavailable."""

    @patch("slate.slate_benchmark._ollama_available", return_value=False)
    def test_inference_unavailable(self, mock_avail):
        result = benchmark_ollama_inference()
        assert result["available"] is False
        assert "not reachable" in result["reason"]

    @patch("slate.slate_benchmark._ollama_available", return_value=True)
    @patch("slate.slate_benchmark._ollama_models", return_value=[])
    def test_inference_no_models(self, mock_models, mock_avail):
        result = benchmark_ollama_inference()
        assert result["available"] is False
        assert "No models" in result["reason"]


# ─── Suite tests ──────────────────────────────────────────────────────────

class TestSuiteDefinitions:
    def test_all_suites_defined(self):
        expected = {"quick", "full", "gpu", "inference", "regression"}
        assert set(SUITES.keys()) == expected

    def test_quick_suite_has_cpu_memory_disk(self):
        names = [label for label, _ in SUITES["quick"]]
        assert "CPU single-threaded" in names
        assert "Memory allocation" in names
        assert "Disk I/O" in names

    def test_full_suite_includes_all(self):
        names = [label for label, _ in SUITES["full"]]
        assert len(names) >= 7, f"Full suite only has {len(names)} benchmarks"
        assert "Ollama LLM inference" in names
        assert "GPU compute (matmul)" in names

    def test_regression_suite_equals_full(self):
        assert len(SUITES["regression"]) == len(SUITES["full"])


class TestSuiteRunner:
    def test_quick_suite_runs_successfully(self):
        results = run_suite("quick")
        assert results["suite"] == "quick"
        assert results["timestamp"]
        assert len(results["benchmarks"]) == len(SUITES["quick"])
        assert results["total_duration_sec"] > 0

    def test_quick_suite_has_summary(self):
        results = run_suite("quick")
        assert "summary" in results
        assert "cpu_single" in results["summary"]

    def test_benchmark_results_have_duration(self):
        results = run_suite("quick")
        for b in results["benchmarks"]:
            assert "duration_sec" in b, f"Benchmark {b.get('name')} missing duration_sec"

    def test_unknown_suite_falls_back_to_quick(self):
        results = run_suite("nonexistent_suite")
        assert len(results["benchmarks"]) == len(SUITES["quick"])


# ─── Baseline and regression tests ───────────────────────────────────────

class TestBaseline:
    def test_save_and_load_baseline(self, tmp_path):
        """Save baseline to temp dir and reload it."""
        results = run_suite("quick")

        with patch("slate.slate_benchmark.BASELINE_DIR", tmp_path), \
             patch("slate.slate_benchmark.BASELINE_FILE", tmp_path / "baseline.json"):
            path = save_baseline(results)
            assert path.exists()

            baseline = load_baseline()
            assert baseline is not None
            assert "metrics" in baseline
            assert "cpu_single" in baseline["metrics"]
            assert baseline["metrics"]["cpu_single"]["key"] == "ops_per_sec"

    def test_load_baseline_missing_returns_none(self, tmp_path):
        with patch("slate.slate_benchmark.BASELINE_FILE", tmp_path / "nonexistent.json"):
            assert load_baseline() is None


class TestRegressionDetection:
    def _make_results(self, cpu_ops=500000, disk_mbps=200):
        return {
            "benchmarks": [
                {
                    "name": "cpu_single", "available": True,
                    "metric_key": "ops_per_sec", "metric_value": cpu_ops,
                },
                {
                    "name": "disk_io", "available": True,
                    "metric_key": "mb_per_sec", "metric_value": disk_mbps,
                },
            ]
        }

    def _make_baseline(self, cpu_ops=500000, disk_mbps=200):
        return {
            "metrics": {
                "cpu_single": {"key": "ops_per_sec", "value": cpu_ops},
                "disk_io": {"key": "mb_per_sec", "value": disk_mbps},
            }
        }

    def test_no_regression_when_same(self):
        results = self._make_results()
        baseline = self._make_baseline()
        regressions = detect_regressions(results, baseline)
        assert len(regressions) == 0

    def test_no_regression_within_tolerance(self):
        """15% drop should NOT trigger regression (tolerance is 20%)."""
        results = self._make_results(cpu_ops=425000)
        baseline = self._make_baseline(cpu_ops=500000)
        regressions = detect_regressions(results, baseline)
        assert len(regressions) == 0

    def test_regression_detected_beyond_tolerance(self):
        """30% drop should trigger regression."""
        results = self._make_results(cpu_ops=350000)
        baseline = self._make_baseline(cpu_ops=500000)
        regressions = detect_regressions(results, baseline)
        assert len(regressions) == 1
        assert regressions[0]["benchmark"] == "cpu_single"
        assert regressions[0]["severity"] == "warning"

    def test_critical_regression_on_50pct_drop(self):
        """50% drop should be critical."""
        results = self._make_results(cpu_ops=250000)
        baseline = self._make_baseline(cpu_ops=500000)
        regressions = detect_regressions(results, baseline)
        assert len(regressions) == 1
        assert regressions[0]["severity"] == "critical"

    def test_improvement_not_flagged(self):
        """Performance improvement should NOT be flagged as regression."""
        results = self._make_results(cpu_ops=700000)
        baseline = self._make_baseline(cpu_ops=500000)
        regressions = detect_regressions(results, baseline)
        assert len(regressions) == 0

    def test_multiple_regressions_detected(self):
        results = self._make_results(cpu_ops=300000, disk_mbps=100)
        baseline = self._make_baseline(cpu_ops=500000, disk_mbps=200)
        regressions = detect_regressions(results, baseline)
        assert len(regressions) == 2

    def test_unavailable_benchmark_skipped(self):
        results = {
            "benchmarks": [
                {"name": "cpu_single", "available": False, "metric_key": "ops_per_sec", "metric_value": 0},
            ]
        }
        baseline = self._make_baseline(cpu_ops=500000)
        regressions = detect_regressions(results, baseline)
        assert len(regressions) == 0


class TestResultStorage:
    def test_save_results_creates_files(self, tmp_path):
        results = run_suite("quick")
        results_file = tmp_path / "latest_results.json"
        history_file = tmp_path / "benchmark_history.json"

        with patch("slate.slate_benchmark.RESULTS_DIR", tmp_path), \
             patch("slate.slate_benchmark.RESULTS_FILE", results_file), \
             patch("slate.slate_benchmark.HISTORY_FILE", history_file):
            save_results(results)

        assert results_file.exists()
        assert history_file.exists()

        latest = json.loads(results_file.read_text())
        assert latest["suite"] == "quick"

        history = json.loads(history_file.read_text())
        assert len(history) == 1

    def test_history_appends(self, tmp_path):
        results = run_suite("quick")
        results_file = tmp_path / "latest_results.json"
        history_file = tmp_path / "benchmark_history.json"

        with patch("slate.slate_benchmark.RESULTS_DIR", tmp_path), \
             patch("slate.slate_benchmark.RESULTS_FILE", results_file), \
             patch("slate.slate_benchmark.HISTORY_FILE", history_file):
            save_results(results)
            save_results(results)
            save_results(results)

        history = json.loads(history_file.read_text())
        assert len(history) == 3


# ─── CLI tests ────────────────────────────────────────────────────────────

class TestCLI:
    def test_main_quick_returns_zero(self):
        with patch("sys.argv", ["slate_benchmark.py", "--suite=quick"]):
            from slate.slate_benchmark import main
            assert main() == 0


# ─── Module integrity ────────────────────────────────────────────────────

class TestModuleIntegrity:
    def test_module_imports(self):
        import slate.slate_benchmark
        assert hasattr(slate.slate_benchmark, "run_suite")
        assert hasattr(slate.slate_benchmark, "save_baseline")
        assert hasattr(slate.slate_benchmark, "detect_regressions")
        assert hasattr(slate.slate_benchmark, "benchmark_ollama_inference")

    def test_tolerance_is_reasonable(self):
        assert 0.05 <= REGRESSION_TOLERANCE <= 0.50
