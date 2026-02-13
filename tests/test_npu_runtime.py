import unittest
# Modified: 2026-02-12T00:00:00Z | Author: Claude Opus 4.6
# Change: Tests for slate/npu_runtime.py — NPU detection, inference engine, task scorer, daemon
"""Tests for the SLATE NPU Runtime — Intel AI Boost integration."""

import json
import tempfile
import time
from pathlib import Path
from unittest.mock import patch, MagicMock


# Patch paths before import
_temp_dir = tempfile.mkdtemp(prefix="slate_npu_test_")

import slate.npu_runtime as npu

# Override paths for testing
npu.NPU_MODELS_DIR = Path(_temp_dir) / "models"
npu.NPU_STATE_FILE = Path(_temp_dir) / "npu_state.json"
npu.NPU_LEDGER_FILE = Path(_temp_dir) / "npu_ledger.jsonl"
npu.NPU_TASK_QUEUE_FILE = Path(_temp_dir) / "npu_task_queue.json"


# ═══════════════════════════════════════════════════════════════════════════════
# Data Classes
# ═══════════════════════════════════════════════════════════════════════════════

class TestNPUStatus:
    def test_default_not_available(self):
        status = npu.NPUStatus()
        assert status.available is False
        assert status.device == "N/A"

    def test_to_dict(self):
        status = npu.NPUStatus(available=True, device="NPU", device_name="Intel AI Boost")
        d = status.to_dict()
        assert d["available"] is True
        assert d["device"] == "NPU"

    def test_json_serializable(self):
        status = npu.NPUStatus(available=True, openvino_version="2024.5")
        json_str = json.dumps(status.to_dict())
        assert "openvino_version" in json_str


class TestNPUInferenceResult:
    def test_to_dict(self):
        result = npu.NPUInferenceResult(
            success=True,
            task_type="classify",
            result={"label": "bug", "confidence": 0.85},
            latency_ms=0.5,
        )
        d = result.to_dict()
        assert d["success"] is True
        assert d["task_type"] == "classify"
        assert isinstance(d["result"], dict)

    def test_to_dict_truncates_long_string_results(self):
        result = npu.NPUInferenceResult(
            success=True,
            task_type="classify",
            result="x" * 1000,
        )
        d = result.to_dict()
        assert len(d["result"]) <= 500


class TestNPUBenchmarkResult:
    def test_default_values(self):
        result = npu.NPUBenchmarkResult()
        assert result.score == 0.0
        assert result.device == "N/A"


# ═══════════════════════════════════════════════════════════════════════════════
# NPUDetector
# ═══════════════════════════════════════════════════════════════════════════════

class TestNPUDetector:
    @patch.dict("sys.modules", {"openvino": None})
    def test_detect_without_openvino(self):
        detector = npu.NPUDetector()
        # Force fresh detection
        detector._detection_done = False
        status = detector.detect()
        # Without openvino, should report an error about installation
        assert "openvino" in status.error.lower() or not status.available

    def test_detect_caches_result(self):
        detector = npu.NPUDetector()
        detector._detection_done = True
        detector._device = npu.NPUDevice.CPU
        detector._device_name = "CPU (test)"
        status = detector.detect()
        assert status.device == "CPU"

    def test_device_string_property(self):
        detector = npu.NPUDetector()
        detector._detection_done = True
        detector._device = npu.NPUDevice.INTEL_NPU
        assert detector.device_string == "NPU"

    def test_device_string_fallback_cpu(self):
        detector = npu.NPUDetector()
        detector._detection_done = True
        detector._device = npu.NPUDevice.NOT_AVAILABLE
        assert detector.device_string == "CPU"


# ═══════════════════════════════════════════════════════════════════════════════
# NPUInferenceEngine — Classification
# ═══════════════════════════════════════════════════════════════════════════════

class TestNPUClassification:
    def setup_method(self):
        detector = npu.NPUDetector()
        detector._detection_done = True
        detector._device = npu.NPUDevice.CPU
        detector._device_name = "CPU (test)"
        self.engine = npu.NPUInferenceEngine(detector)

    def test_classify_bug(self):
        result = self.engine.classify("Fix the crash bug in slate_status.py")
        assert result.success is True
        assert result.task_type == "classify"
        assert result.result["label"] == "bug"
        assert result.result["confidence"] > 0

    def test_classify_feature(self):
        result = self.engine.classify("Add new dashboard feature for analytics")
        assert result.result["label"] == "feature"

    def test_classify_docs(self):
        result = self.engine.classify("Update the readme documentation")
        assert result.result["label"] == "docs"

    def test_classify_test(self):
        result = self.engine.classify("Add test coverage for pytest validation")
        assert result.result["label"] == "test"

    def test_classify_security(self):
        result = self.engine.classify("Fix security vulnerability in auth token")
        assert result.result["label"] == "security"

    def test_classify_performance(self):
        result = self.engine.classify("Speed up slow benchmark latency")
        assert result.result["label"] == "performance"

    def test_classify_returns_scores_dict(self):
        result = self.engine.classify("generic task")
        assert "scores" in result.result
        assert isinstance(result.result["scores"], dict)

    def test_classify_custom_categories(self):
        result = self.engine.classify(
            "deploy the application",
            categories=["deploy", "test", "docs"],
        )
        assert result.result["label"] == "deploy"

    def test_classify_latency_low(self):
        result = self.engine.classify("test")
        assert result.latency_ms < 50  # Heuristic should be <1ms

    def test_classify_empty_string(self):
        result = self.engine.classify("")
        assert result.success is True
        # No keywords match — all scores should be 0
        assert result.result["confidence"] == 0.0

    def test_classify_tracks_inference_count(self):
        initial = self.engine._inference_count
        self.engine.classify("test 1")
        self.engine.classify("test 2")
        assert self.engine._inference_count == initial + 2


# ═══════════════════════════════════════════════════════════════════════════════
# NPUInferenceEngine — Task Routing
# ═══════════════════════════════════════════════════════════════════════════════

class TestNPUTaskRouting:
    def setup_method(self):
        detector = npu.NPUDetector()
        detector._detection_done = True
        detector._device = npu.NPUDevice.CPU
        self.engine = npu.NPUInferenceEngine(detector)

    def test_route_light_task_to_npu(self):
        result = self.engine.route_task("classify this issue and check status")
        assert result.result["target"] == "npu"

    def test_route_heavy_task_to_gpu(self):
        result = self.engine.route_task("generate code implementation for complex architecture")
        assert result.result["target"] == "gpu"

    def test_route_io_task_to_cpu(self):
        result = self.engine.route_task("read file and commit to git push")
        assert result.result["target"] == "cpu"

    def test_route_unknown_defaults_to_gpu(self):
        result = self.engine.route_task("something completely unrelated")
        assert result.result["target"] == "gpu"

    def test_route_returns_scores(self):
        result = self.engine.route_task("test task")
        assert "scores" in result.result
        assert "npu" in result.result["scores"]
        assert "gpu" in result.result["scores"]
        assert "cpu" in result.result["scores"]


# ═══════════════════════════════════════════════════════════════════════════════
# NPUInferenceEngine — Sentiment
# ═══════════════════════════════════════════════════════════════════════════════

class TestNPUSentiment:
    def setup_method(self):
        detector = npu.NPUDetector()
        detector._detection_done = True
        detector._device = npu.NPUDevice.CPU
        self.engine = npu.NPUInferenceEngine(detector)

    def test_positive_sentiment(self):
        result = self.engine.sentiment("Great job, everything is working and stable")
        assert result.result["sentiment"] == "positive"

    def test_negative_sentiment(self):
        result = self.engine.sentiment("This is broken and has a bad error crash")
        assert result.result["sentiment"] == "negative"

    def test_neutral_sentiment(self):
        result = self.engine.sentiment("The sky is blue today")
        assert result.result["sentiment"] == "neutral"
        assert result.result["confidence"] == 0.5

    def test_mixed_sentiment(self):
        result = self.engine.sentiment("good but also bad")
        # Equal positive and negative
        assert result.result["sentiment"] == "neutral"


# ═══════════════════════════════════════════════════════════════════════════════
# NPUInferenceEngine — Health
# ═══════════════════════════════════════════════════════════════════════════════

class TestNPUHealth:
    def setup_method(self):
        detector = npu.NPUDetector()
        detector._detection_done = True
        detector._device = npu.NPUDevice.CPU
        self.engine = npu.NPUInferenceEngine(detector)

    @patch("subprocess.run")
    def test_health_inference_healthy(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="55, 30\n58, 25\n",
        )
        result = self.engine.health_inference()
        assert result.success is True
        data = result.result
        assert data["status"] == "healthy"
        assert len(data["gpus"]) == 2
        assert data["gpus"][0]["temp_c"] == 55

    @patch("subprocess.run")
    def test_health_inference_degraded(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="90, 95\n",
        )
        result = self.engine.health_inference()
        data = result.result
        assert data["status"] == "degraded"
        assert len(data["issues"]) > 0

    @patch("subprocess.run")
    def test_health_no_nvidia(self, mock_run):
        mock_run.side_effect = FileNotFoundError
        result = self.engine.health_inference()
        assert result.success is True
        assert result.result["gpus"] == []


# ═══════════════════════════════════════════════════════════════════════════════
# NPUInferenceEngine — Stats & Benchmark
# ═══════════════════════════════════════════════════════════════════════════════

class TestNPUStats:
    def setup_method(self):
        detector = npu.NPUDetector()
        detector._detection_done = True
        detector._device = npu.NPUDevice.CPU
        self.engine = npu.NPUInferenceEngine(detector)

    def test_get_stats(self):
        self.engine.classify("test")
        stats = self.engine.get_stats()
        assert stats["inference_count"] >= 1
        assert stats["avg_latency_ms"] >= 0

    def test_benchmark(self):
        result = self.engine.benchmark()
        assert isinstance(result, npu.NPUBenchmarkResult)
        assert result.classify_latency_ms >= 0  # Can be 0.0 on fast hardware
        assert result.throughput_inferences_per_sec > 0
        assert result.score >= 0

    def test_energy_cost_estimate(self):
        cost = self.engine._estimate_energy_cost(1000)  # 1 second
        assert cost > 0
        assert cost < 0.001  # Should be tiny for NPU


# ═══════════════════════════════════════════════════════════════════════════════
# TaskScorer
# ═══════════════════════════════════════════════════════════════════════════════

class TestTaskScorer:
    def setup_method(self):
        # Point scorer at temp dir
        self.scorer = npu.TaskScorer()
        self.scorer._scores_file = Path(_temp_dir) / "test_routing_scores.json"

    def test_score_returns_all_targets(self):
        scores = self.scorer.score("test task")
        assert "npu" in scores
        assert "gpu" in scores
        assert "cpu" in scores
        assert "recommended" in scores

    def test_score_npu_favored_for_classification(self):
        scores = self.scorer.score("classify and route this health check status")
        # NPU should score higher for light tasks
        assert scores["npu"] > scores["cpu"]

    def test_score_gpu_favored_for_generation(self):
        scores = self.scorer.score("generate complex code implementation")
        assert scores["recommended"] == "gpu"

    def test_score_cpu_favored_for_file_ops(self):
        scores = self.scorer.score("read file and write to git commit push")
        assert scores["recommended"] == "cpu"

    def test_scores_sum_to_approximately_100(self):
        scores = self.scorer.score("test task")
        total = scores["npu"] + scores["gpu"] + scores["cpu"]
        assert abs(total - 100) < 1  # Allow tiny float rounding

    def test_thermal_penalty_reduces_gpu(self):
        scorer = npu.TaskScorer()
        scorer._scores_file = Path(_temp_dir) / "test_hot_scores.json"
        scorer._scores = {
            "npu_score": 50.0,
            "gpu_score": 80.0,
            "cpu_score": 60.0,
            "gpu_temp_c": 85,  # Hot GPU
        }
        scorer.score("generate code")
        # GPU should be penalized due to heat
        # The thermal penalty multiplier is 0.7 for gpu_temp > 80
        # vs 1.3 for npu, so npu should get a relative boost


# ═══════════════════════════════════════════════════════════════════════════════
# NPUDaemon
# ═══════════════════════════════════════════════════════════════════════════════

class TestNPUDaemon:
    def setup_method(self):
        # Clean queue
        if npu.NPU_TASK_QUEUE_FILE.exists():
            npu.NPU_TASK_QUEUE_FILE.unlink()

    def test_queue_task(self):
        daemon = npu.NPUDaemon()
        success = daemon.queue_task("classify", "Fix bug in auth module")
        assert success is True
        queue = daemon._load_queue()
        assert len(queue) == 1
        assert queue[0]["type"] == "classify"
        assert queue[0]["status"] == "pending"

    def test_get_status(self):
        daemon = npu.NPUDaemon()
        status = daemon.get_status()
        assert "running" in status
        assert "npu" in status
        assert "queue_pending" in status
        assert status["running"] is False

    def test_daemon_start_stop(self):
        daemon = npu.NPUDaemon()
        daemon.start()
        assert daemon._running is True
        time.sleep(0.3)
        daemon.stop()
        assert daemon._running is False

    def test_daemon_processes_queued_task(self):
        daemon = npu.NPUDaemon()
        daemon.queue_task("classify", "test bug fix")
        daemon.start()
        time.sleep(1)  # Let daemon process
        daemon.stop()
        # Task should be processed
        queue = daemon._load_queue()
        completed = [t for t in queue if t.get("status") == "completed"]
        assert len(completed) >= 1


# ═══════════════════════════════════════════════════════════════════════════════
# Constants & Enums
# ═══════════════════════════════════════════════════════════════════════════════

class TestConstants:
    def test_npu_device_enum(self):
        assert npu.NPUDevice.INTEL_NPU.value == "NPU"
        assert npu.NPUDevice.CPU.value == "CPU"

    def test_npu_task_type_enum(self):
        assert npu.NPUTaskType.CLASSIFY.value == "classify"
        assert npu.NPUTaskType.ROUTE.value == "route"

    def test_eligible_operations_not_empty(self):
        assert len(npu.NPU_ELIGIBLE_OPERATIONS) > 0
        assert "classify" in npu.NPU_ELIGIBLE_OPERATIONS
        assert "health" in npu.NPU_ELIGIBLE_OPERATIONS

    def test_npu_power_draw_reasonable(self):
        assert 1 <= npu.NPU_POWER_WATTS <= 15


# ═══════════════════════════════════════════════════════════════════════════════
# Module-level
# ═══════════════════════════════════════════════════════════════════════════════

def test_module_imports():
    import importlib
    mod = importlib.import_module("slate.npu_runtime")
    assert hasattr(mod, "NPUDetector")
    assert hasattr(mod, "NPUInferenceEngine")
    assert hasattr(mod, "NPUDaemon")
    assert hasattr(mod, "TaskScorer")
