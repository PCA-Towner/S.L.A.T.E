# Modified: 2026-02-12T00:00:00Z | Author: Claude Opus 4.6
# Change: Tests for slate/continuous_benchmark.py — scorecard, probes, regression detection, daemon
"""Tests for the SLATE Continuous Benchmark Daemon."""

import json
import os
import tempfile
import time
from pathlib import Path
from unittest.mock import patch, MagicMock


# Patch ANALYTICS_DIR before import to use temp directory
_temp_dir = tempfile.mkdtemp(prefix="slate_bench_test_")

with patch.dict(os.environ, {}):
    import slate.continuous_benchmark as cb

# Override analytics paths for testing
cb.ANALYTICS_DIR = Path(_temp_dir)
cb.SCORECARD_FILE = cb.ANALYTICS_DIR / "benchmark_scorecard.json"
cb.SCORECARD_HISTORY = cb.ANALYTICS_DIR / "scorecard_history.jsonl"
cb.ROUTING_SCORES_FILE = cb.ANALYTICS_DIR / "routing_scores.json"
cb.REGRESSION_LOG = cb.ANALYTICS_DIR / "benchmark_regressions.jsonl"


# ═══════════════════════════════════════════════════════════════════════════════
# BenchmarkScorecard
# ═══════════════════════════════════════════════════════════════════════════════

class TestBenchmarkScorecard:
    def test_default_values(self):
        sc = cb.BenchmarkScorecard()
        assert sc.cpu_score == 0.0
        assert sc.gpu_score == 0.0
        assert sc.npu_score == 0.0
        assert sc.overall == 0.0
        assert sc.timestamp  # Should have a default timestamp

    def test_to_dict(self):
        sc = cb.BenchmarkScorecard(cpu_score=75.0, gpu_score=80.0)
        d = sc.to_dict()
        assert isinstance(d, dict)
        assert d["cpu_score"] == 75.0
        assert d["gpu_score"] == 80.0
        assert "timestamp" in d

    def test_round_trip_json(self):
        sc = cb.BenchmarkScorecard(cpu_score=42.5, overall=67.3)
        d = sc.to_dict()
        json_str = json.dumps(d)
        restored = json.loads(json_str)
        assert restored["cpu_score"] == 42.5
        assert restored["overall"] == 67.3


# ═══════════════════════════════════════════════════════════════════════════════
# RegressionAlert
# ═══════════════════════════════════════════════════════════════════════════════

class TestRegressionAlert:
    def test_to_dict(self):
        alert = cb.RegressionAlert(
            timestamp="2026-01-01T00:00:00Z",
            metric="cpu_score",
            current_value=50.0,
            baseline_value=80.0,
            drop_pct=37.5,
            severity="critical",
            message="cpu_score dropped 37.5%",
        )
        d = alert.to_dict()
        assert d["severity"] == "critical"
        assert d["drop_pct"] == 37.5


# ═══════════════════════════════════════════════════════════════════════════════
# LightweightProbe
# ═══════════════════════════════════════════════════════════════════════════════

class TestLightweightProbe:
    def setup_method(self):
        self.probe = cb.LightweightProbe()

    def test_probe_cpu_returns_score(self):
        result = self.probe.probe_cpu()
        assert "cpu_score" in result
        assert 0 <= result["cpu_score"] <= 100
        assert "single_ops_per_sec" in result
        assert result["single_ops_per_sec"] > 0

    @patch("subprocess.run")
    def test_probe_gpu_with_nvidia_smi(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="55, 30, 10000, 16384\n58, 25, 9500, 16384\n",
        )
        result = self.probe.probe_gpu()
        assert result["gpu_score"] > 0
        assert result["gpu_temp_c"] > 0
        assert result["gpu_vram_free_mb"] > 0
        # Thermal headroom should be high at 55-58°C
        assert result["thermal_headroom"] > 50

    @patch("subprocess.run")
    def test_probe_gpu_nvidia_smi_fails(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stdout="")
        result = self.probe.probe_gpu()
        assert result["gpu_score"] == 0.0

    def test_probe_memory_returns_score(self):
        result = self.probe.probe_memory()
        assert "memory_score" in result
        assert "memory_free_gb" in result

    def test_probe_disk_returns_score(self):
        result = self.probe.probe_disk()
        assert "disk_score" in result
        assert 0 <= result["disk_score"] <= 100

    @patch("subprocess.run")
    def test_run_full_probe(self, mock_run):
        # Mock nvidia-smi for GPU probe
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="50, 20, 12000, 16384\n",
        )
        scorecard = self.probe.run_full_probe()
        assert isinstance(scorecard, cb.BenchmarkScorecard)
        assert scorecard.cpu_score > 0
        assert scorecard.probe_duration_ms > 0
        assert scorecard.timestamp

    @patch("subprocess.run")
    def test_overall_is_weighted_average(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stdout="")
        scorecard = self.probe.run_full_probe()
        # Overall should be a weighted sum of components
        expected = (
            scorecard.cpu_score * 0.15
            + scorecard.gpu_score * 0.35
            + scorecard.npu_score * 0.10
            + scorecard.memory_score * 0.15
            + scorecard.disk_score * 0.10
            + scorecard.thermal_headroom * 0.15
        )
        assert abs(scorecard.overall - round(expected, 1)) < 0.2


# ═══════════════════════════════════════════════════════════════════════════════
# RegressionDetector
# ═══════════════════════════════════════════════════════════════════════════════

class TestRegressionDetector:
    def test_no_regression_when_scores_match_baseline(self):
        baseline = {"cpu_score": 75.0, "gpu_score": 80.0, "overall": 78.0}
        detector = cb.RegressionDetector(baseline=baseline)
        scorecard = cb.BenchmarkScorecard(cpu_score=75.0, gpu_score=80.0, overall=78.0)
        alerts = detector.check(scorecard)
        assert len(alerts) == 0

    def test_regression_detected_on_large_drop(self):
        baseline = {"cpu_score": 100.0, "gpu_score": 100.0, "overall": 100.0}
        detector = cb.RegressionDetector(baseline=baseline)
        scorecard = cb.BenchmarkScorecard(cpu_score=50.0, gpu_score=100.0, overall=75.0)
        alerts = detector.check(scorecard)
        # cpu_score dropped 50% — should be critical
        cpu_alerts = [a for a in alerts if a.metric == "cpu_score"]
        assert len(cpu_alerts) == 1
        assert cpu_alerts[0].severity == "critical"
        assert cpu_alerts[0].drop_pct == 50.0

    def test_warning_severity_for_moderate_drop(self):
        baseline = {"cpu_score": 100.0}
        detector = cb.RegressionDetector(baseline=baseline)
        scorecard = cb.BenchmarkScorecard(cpu_score=80.0)
        alerts = detector.check(scorecard)
        cpu_alerts = [a for a in alerts if a.metric == "cpu_score"]
        assert len(cpu_alerts) == 1
        assert cpu_alerts[0].severity == "warning"  # 20% drop

    def test_no_regression_below_threshold(self):
        baseline = {"cpu_score": 100.0}
        detector = cb.RegressionDetector(baseline=baseline)
        scorecard = cb.BenchmarkScorecard(cpu_score=90.0)
        alerts = detector.check(scorecard)
        cpu_alerts = [a for a in alerts if a.metric == "cpu_score"]
        assert len(cpu_alerts) == 0  # 10% drop < 15% threshold

    def test_update_baseline_uses_ema(self):
        baseline = {"cpu_score": 100.0}
        detector = cb.RegressionDetector(baseline=baseline)
        scorecard = cb.BenchmarkScorecard(cpu_score=50.0)
        detector.update_baseline(scorecard)
        # EMA with alpha=0.1: new = 100 * 0.9 + 50 * 0.1 = 95.0
        assert detector._baseline["cpu_score"] == 95.0

    def test_zero_baseline_skips_metric(self):
        baseline = {"cpu_score": 0.0}
        detector = cb.RegressionDetector(baseline=baseline)
        scorecard = cb.BenchmarkScorecard(cpu_score=50.0)
        alerts = detector.check(scorecard)
        cpu_alerts = [a for a in alerts if a.metric == "cpu_score"]
        assert len(cpu_alerts) == 0  # Baseline is 0 — skip


# ═══════════════════════════════════════════════════════════════════════════════
# ContinuousBenchmarkDaemon
# ═══════════════════════════════════════════════════════════════════════════════

class TestContinuousBenchmarkDaemon:
    def setup_method(self):
        # Reset analytics dir for each test
        cb.ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)

    @patch("subprocess.run")
    def test_run_probe_returns_scorecard(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stdout="")
        daemon = cb.ContinuousBenchmarkDaemon(interval_seconds=999)
        scorecard = daemon.run_probe()
        assert isinstance(scorecard, cb.BenchmarkScorecard)
        assert daemon._probe_count == 1

    @patch("subprocess.run")
    def test_run_probe_saves_scorecard_to_disk(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stdout="")
        daemon = cb.ContinuousBenchmarkDaemon()
        daemon.run_probe()
        assert cb.SCORECARD_FILE.exists()
        data = json.loads(cb.SCORECARD_FILE.read_text(encoding="utf-8"))
        assert "cpu_score" in data

    @patch("subprocess.run")
    def test_run_probe_appends_history(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stdout="")
        daemon = cb.ContinuousBenchmarkDaemon()
        daemon.run_probe()
        daemon.run_probe()
        assert cb.SCORECARD_HISTORY.exists()
        lines = cb.SCORECARD_HISTORY.read_text(encoding="utf-8").strip().splitlines()
        assert len(lines) >= 2

    @patch("subprocess.run")
    def test_run_probe_updates_routing_scores(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stdout="")
        daemon = cb.ContinuousBenchmarkDaemon()
        daemon.run_probe()
        assert cb.ROUTING_SCORES_FILE.exists()
        data = json.loads(cb.ROUTING_SCORES_FILE.read_text(encoding="utf-8"))
        assert "npu_score" in data
        assert "gpu_score" in data
        assert "last_updated" in data

    def test_get_status(self):
        daemon = cb.ContinuousBenchmarkDaemon()
        status = daemon.get_status()
        assert "running" in status
        assert "probe_count" in status
        assert status["running"] is False

    @patch("subprocess.run")
    def test_get_history_empty(self, mock_run):
        daemon = cb.ContinuousBenchmarkDaemon()
        history = daemon.get_history()
        assert isinstance(history, list)

    @patch("subprocess.run")
    def test_regression_alert_logged_on_probe(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stdout="")
        # Set high baseline so any probe triggers regression
        daemon = cb.ContinuousBenchmarkDaemon()
        daemon._detector = cb.RegressionDetector(baseline={
            "cpu_score": 999.0,
            "gpu_score": 999.0,
            "memory_score": 999.0,
            "disk_score": 999.0,
            "thermal_headroom": 999.0,
            "npu_score": 999.0,
            "overall": 999.0,
        })
        daemon.run_probe()
        # Should have regression alerts
        assert len(daemon._alerts) > 0

    @patch("subprocess.run")
    def test_daemon_start_stop(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stdout="")
        daemon = cb.ContinuousBenchmarkDaemon(interval_seconds=999)
        daemon.start()
        assert daemon._running is True
        time.sleep(1.5)  # Let first probe run
        daemon._running = False  # Signal stop without blocking join
        time.sleep(0.2)
        assert daemon._probe_count >= 1


# ═══════════════════════════════════════════════════════════════════════════════
# Module-level
# ═══════════════════════════════════════════════════════════════════════════════

def test_module_imports():
    """Verify module imports cleanly."""
    import importlib
    mod = importlib.import_module("slate.continuous_benchmark")
    assert hasattr(mod, "ContinuousBenchmarkDaemon")
    assert hasattr(mod, "LightweightProbe")
    assert hasattr(mod, "RegressionDetector")
    assert hasattr(mod, "BenchmarkScorecard")


def test_reference_baselines_are_positive():
    for key, val in cb.REFERENCE_BASELINES.items():
        assert val > 0, f"Baseline {key} must be positive, got {val}"
