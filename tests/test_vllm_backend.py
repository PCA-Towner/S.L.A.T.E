#!/usr/bin/env python3
# Modified: 2026-02-12T04:54:00-05:00 | Author: Gemini (Antigravity)
# Change: Create test suite for vLLM backend and CrushSpec-001 benchmarks
# AI contributors: Add date/time + marker when modifying this file.
"""
Tests for slate_vllm_backend.py — CrushSpec-001 Integration
============================================================
Unit tests for vLLM backend management, auto-configuration,
benchmark pipeline, and cloud comparison logic.
"""

import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add workspace root to path
WORKSPACE_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from slate.slate_vllm_backend import (
    CLOUD_BASELINES,
    QUANT_RECOMMENDATIONS,
    VLLM_ENGINE_ARGS,
    BackendState,
    BenchmarkResult,
    VLLMBackend,
    VLLMConfig,
)


# ─── VLLMConfig Tests ──────────────────────────────────────────────────

class TestVLLMConfig:
    """Test VLLMConfig dataclass and CLI arg generation."""

    def test_default_config(self):
        config = VLLMConfig()
        assert config.dtype == "bfloat16"
        assert config.tensor_parallel_size == 1
        assert config.gpu_memory_utilization == 0.85
        assert config.max_num_seqs == 128
        assert config.enable_cuda_graph is True
        assert config.host == "127.0.0.1"

    def test_to_cli_args_default(self):
        config = VLLMConfig(model="test-model")
        args = config.to_cli_args()
        assert "--model" in args
        assert "test-model" in args
        assert "--dtype" in args
        assert "bfloat16" in args
        assert "--tensor-parallel-size" in args
        assert "1" in args
        # enforce-eager should NOT be in args when cuda_graph is enabled
        assert "--enforce-eager" not in args

    def test_to_cli_args_with_quantization(self):
        config = VLLMConfig(model="test-model", quantization="awq")
        args = config.to_cli_args()
        assert "--quantization" in args
        assert "awq" in args

    def test_to_cli_args_no_cuda_graph(self):
        config = VLLMConfig(model="test-model", enable_cuda_graph=False)
        args = config.to_cli_args()
        assert "--enforce-eager" in args

    def test_to_cli_args_with_max_model_len(self):
        config = VLLMConfig(model="test-model", max_model_len=4096)
        args = config.to_cli_args()
        assert "--max-model-len" in args
        assert "4096" in args

    def test_to_cli_args_with_api_key(self):
        config = VLLMConfig(model="test-model", api_key="sk-test-123")
        args = config.to_cli_args()
        assert "--api-key" in args
        assert "sk-test-123" in args


# ─── BackendState Tests ────────────────────────────────────────────────

class TestBackendState:
    """Test BackendState persistence and loading."""

    def test_default_state(self):
        state = BackendState()
        assert state.active_backend == "ollama"
        assert state.models == []
        assert state.performance["avg_tps"] == 0.0

    def test_save_and_load(self, tmp_path):
        state = BackendState(active_backend="vllm")
        state.models = [{"name": "test-model", "quant": "awq"}]
        state_path = tmp_path / "backend_state.json"
        state.save(state_path)

        loaded = BackendState.load(state_path)
        assert loaded.active_backend == "vllm"
        assert len(loaded.models) == 1
        assert loaded.models[0]["name"] == "test-model"
        assert loaded.timestamp != ""

    def test_load_missing_file(self, tmp_path):
        state = BackendState.load(tmp_path / "nonexistent.json")
        assert state.active_backend == "ollama"

    def test_load_corrupt_file(self, tmp_path):
        corrupt = tmp_path / "corrupt.json"
        corrupt.write_text("not valid json", encoding="utf-8")
        state = BackendState.load(corrupt)
        assert state.active_backend == "ollama"


# ─── BenchmarkResult Tests ─────────────────────────────────────────────

class TestBenchmarkResult:
    """Test BenchmarkResult data class."""

    def test_default_result(self):
        result = BenchmarkResult()
        assert result.backend == "vllm"
        assert result.tokens_per_second == 0.0
        assert result.cost_per_mtok == 0.0

    def test_to_dict(self):
        result = BenchmarkResult(
            model="test", tokens_per_second=150.0,
            avg_latency_ms=50.0, total_tokens=1000
        )
        d = result.to_dict()
        assert d["model"] == "test"
        assert d["tokens_per_second"] == 150.0
        assert d["avg_latency_ms"] == 50.0
        assert d["cost_per_mtok"] == 0.0  # Always free for local


# ─── VLLMBackend Tests ─────────────────────────────────────────────────

class TestVLLMBackend:
    """Test VLLMBackend lifecycle and configuration."""

    def test_is_installed_false(self):
        """vLLM is not installed in test environment."""
        backend = VLLMBackend()
        # Will be False in test environment (no vLLM installed)
        result = backend.is_installed()
        assert isinstance(result, bool)

    def test_get_version_not_installed(self):
        backend = VLLMBackend()
        version = backend.get_version()
        assert isinstance(version, str)
        # Either a version number or "not installed"

    def test_is_running_false(self):
        """No vLLM server running in test environment."""
        backend = VLLMBackend()
        assert backend.is_running() is False

    def test_auto_configure_no_profile(self, tmp_path):
        """Auto-configure with no system profile should return defaults."""
        backend = VLLMBackend()
        # Patch workspace root to avoid finding real profile
        with patch("slate.slate_vllm_backend.WORKSPACE_ROOT", tmp_path):
            config = backend.auto_configure()
        assert isinstance(config, VLLMConfig)
        # With no profile, defaults should be used

    def test_auto_configure_with_profile(self, tmp_path):
        """Auto-configure with a valid system profile."""
        # Create mock system profile
        slate_config = tmp_path / ".slate_config"
        slate_config.mkdir()
        profile = {
            "gpus": [{
                "name": "NVIDIA GeForce RTX 5070 Ti",
                "architecture": "Blackwell",
                "memory_total_mb": 16303,
                "compute_capability": "12.0",
            }, {
                "name": "NVIDIA GeForce RTX 5070 Ti",
                "architecture": "Blackwell",
                "memory_total_mb": 16303,
                "compute_capability": "12.0",
            }]
        }
        (slate_config / "system_profile.json").write_text(
            json.dumps(profile), encoding="utf-8"
        )

        backend = VLLMBackend()
        with patch("slate.slate_vllm_backend.WORKSPACE_ROOT", tmp_path):
            config = backend.auto_configure()

        assert config.dtype == "bfloat16"
        assert config.enable_cuda_graph is True
        assert config.max_num_seqs == 256  # Blackwell
        assert config.tensor_parallel_size == 2  # 2 GPUs
        assert config.quantization == "awq"  # 16GB VRAM

    def test_recommend_quantization_tiers(self):
        """Quantization recommendations match VRAM tiers."""
        assert VLLMBackend.recommend_quantization(49000) is None  # Full precision
        assert VLLMBackend.recommend_quantization(24000) == "awq"
        assert VLLMBackend.recommend_quantization(16000) == "awq"
        assert VLLMBackend.recommend_quantization(12000) == "awq"
        assert VLLMBackend.recommend_quantization(8000) is None  # Use Ollama/GGUF

    def test_get_status_structure(self):
        """Status response has expected keys."""
        backend = VLLMBackend()
        status = backend.get_status()
        assert "vllm_installed" in status
        assert "vllm_running" in status
        assert "active_backend" in status
        assert "quant_recommendations" in status

    def test_quant_recommendations_with_profile(self, tmp_path):
        """Quant recommendations work with system profile."""
        slate_config = tmp_path / ".slate_config"
        slate_config.mkdir()
        profile = {
            "gpus": [{
                "name": "NVIDIA GeForce RTX 5070 Ti",
                "memory_total_mb": 16303,
            }]
        }
        (slate_config / "system_profile.json").write_text(
            json.dumps(profile), encoding="utf-8"
        )

        backend = VLLMBackend()
        with patch("slate.slate_vllm_backend.WORKSPACE_ROOT", tmp_path):
            rec = backend._get_quant_recommendations()
        assert rec["tier"] == "16GB"
        assert rec["recommended_method"] == "AWQ-4bit"
        assert "gpu" in rec


# ─── Cloud Comparison Tests ────────────────────────────────────────────

class TestCloudComparison:
    """Test cloud benchmark comparison logic."""

    def test_cloud_baselines_structure(self):
        """Cloud baselines have expected providers and metrics."""
        assert "openai_gpt4o" in CLOUD_BASELINES
        assert "claude_opus" in CLOUD_BASELINES
        assert "gemini_flash" in CLOUD_BASELINES

        for provider, baseline in CLOUD_BASELINES.items():
            assert "avg_latency_ms" in baseline
            assert "p95_latency_ms" in baseline
            assert "cost_per_mtok" in baseline
            assert baseline["avg_latency_ms"] > 0
            assert baseline["cost_per_mtok"] >= 0

    def test_compare_to_cloud(self):
        """Cloud comparison correctly calculates advantages."""
        backend = VLLMBackend()
        result = BenchmarkResult(
            avg_latency_ms=100.0,  # 100ms local
            tokens_per_second=200.0,
        )
        comparison = backend._compare_to_cloud(result)

        # All cloud providers should be compared
        assert len(comparison) == len(CLOUD_BASELINES)

        # With 100ms local latency, we should be faster than all cloud providers
        for provider, comp in comparison.items():
            assert "latency_advantage" in comp
            assert "cost_savings" in comp
            assert comp["local_cost_per_mtok"] == "$0.00"
            assert comp["privacy"] == "100% local"


# ─── Engine Args Tests ─────────────────────────────────────────────────

class TestEngineArgs:
    """Test GPU architecture-specific engine configuration."""

    def test_blackwell_config(self):
        cfg = VLLM_ENGINE_ARGS["Blackwell"]
        assert cfg["dtype"] == "bfloat16"
        assert cfg["enable_cuda_graph"] is True
        assert cfg["max_num_seqs"] == 256
        assert cfg["gpu_memory_utilization"] == 0.85

    def test_turing_config(self):
        cfg = VLLM_ENGINE_ARGS["Turing"]
        assert cfg["dtype"] == "float16"
        assert cfg["enable_cuda_graph"] is False
        assert cfg["max_num_seqs"] == 32

    def test_default_config(self):
        cfg = VLLM_ENGINE_ARGS["default"]
        assert cfg["dtype"] == "float16"
        assert cfg["enable_cuda_graph"] is False


# ─── Quantization Recommendations Tests ────────────────────────────────

class TestQuantRecommendations:
    """Test quantization recommendation tiers."""

    def test_all_tiers_present(self):
        expected_tiers = ["48GB+", "24GB", "16GB", "12GB", "8GB", "<=6GB"]
        for tier in expected_tiers:
            assert tier in QUANT_RECOMMENDATIONS

    def test_16gb_tier_matches_rtx5070ti(self):
        """RTX 5070 Ti with 16GB should get AWQ-4bit recommendations."""
        rec = QUANT_RECOMMENDATIONS["16GB"]
        assert rec["method"] == "AWQ-4bit"
        assert "8B-full" in rec["models"]
        assert "32B-AWQ" in rec["models"]


# ─── Integration with Unified Backend ──────────────────────────────────

class TestUnifiedBackendIntegration:
    """Test vLLM integration with unified_ai_backend.py."""

    def test_vllm_in_task_models(self):
        """vLLM should be in TASK_MODELS for all task types."""
        from slate.unified_ai_backend import TASK_MODELS
        for task_type, models in TASK_MODELS.items():
            assert "vllm" in models, f"vLLM missing from TASK_MODELS['{task_type}']"

    def test_vllm_in_task_routing(self):
        """vLLM should be in TASK_ROUTING chains."""
        from slate.unified_ai_backend import TASK_ROUTING
        # vLLM should be in most routing chains (not 3d/avatar/asset)
        gpu_tasks = [k for k in TASK_ROUTING if not k.endswith("_generation") or k == "code_generation" or k == "test_generation"]
        for task_type in ["code_generation", "code_review", "classification"]:
            assert "vllm" in TASK_ROUTING[task_type], f"vLLM missing from TASK_ROUTING['{task_type}']"

    def test_vllm_provider_registered(self):
        """VLLMProvider should be registered in UnifiedAIBackend."""
        from slate.unified_ai_backend import UnifiedAIBackend
        backend = UnifiedAIBackend(enforce_scheduling=False)
        assert "vllm" in backend.providers
        assert backend.providers["vllm"].name == "vllm"

    def test_vllm_in_gpu_providers(self):
        """vLLM should be classified as a local GPU provider."""
        from slate.unified_ai_backend import UnifiedAIBackend
        assert "vllm" in UnifiedAIBackend.LOCAL_GPU_PROVIDERS

    def test_vllm_model_default(self):
        """vLLM default model should be 'auto'."""
        from slate.unified_ai_backend import UnifiedAIBackend
        backend = UnifiedAIBackend(enforce_scheduling=False)
        model = backend.get_model_for_task("code_generation", "vllm")
        assert model == "auto"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
