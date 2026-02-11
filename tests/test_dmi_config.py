# Modified: 2026-02-11T03:25:00-05:00 | Author: Gemini (Antigravity)
# Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Fix isolate_black_magic → isolate_empirical to match DMIConfig dataclass
# Other AIs: When modifying, add a comment with date, time, and your AI marker.
"""Tests for slate/dmi_config.py — DMI configuration dataclass."""

import pytest
from slate.dmi_config import DMIConfig


class TestDMIConfigDefaults:
    """Test default DMI configuration values."""

    def test_feature_flags_defaults(self):
        cfg = DMIConfig()
        assert cfg.protect_deep_magic is True
        assert cfg.isolate_empirical is True
        assert cfg.guard_heavy_wizardry is True

    def test_threshold_defaults(self):
        cfg = DMIConfig()
        assert cfg.classification_confidence_threshold == 0.7
        assert cfg.risk_score_block_threshold == 75.0
        assert cfg.max_complexity_threshold == 25

    def test_mode_defaults(self):
        cfg = DMIConfig()
        assert cfg.dry_run is False
        assert cfg.enable_symbolic_verification is True
        assert cfg.enable_fuzz_testing is True
        assert cfg.human_approval_required is False

    def test_path_defaults(self):
        cfg = DMIConfig()
        assert cfg.trace_dir == ".dmi_traces"
        assert cfg.magic_inventory_file == ".dmi_magic_inventory.json"

    def test_embedding_model_default(self):
        cfg = DMIConfig()
        assert cfg.embedding_model == "all-MiniLM-L6-v2"


class TestDMIConfigKnownClassics:
    """Test known classics dictionary."""

    def test_has_empirical_magic(self):
        cfg = DMIConfig()
        assert "quake_inv_sqrt" in cfg.known_classics
        assert cfg.known_classics["quake_inv_sqrt"]["type"] == "empirical_magic"

    def test_has_deep_magic(self):
        cfg = DMIConfig()
        assert "fft_butterfly" in cfg.known_classics
        assert cfg.known_classics["fft_butterfly"]["type"] == "deep_magic"

    def test_has_heavy_wizardry(self):
        cfg = DMIConfig()
        assert "sse_avx_intrinsics" in cfg.known_classics
        assert cfg.known_classics["sse_avx_intrinsics"]["type"] == "heavy_wizardry"

    def test_all_classics_have_pattern(self):
        cfg = DMIConfig()
        for name, info in cfg.known_classics.items():
            assert "pattern" in info, f"{name} missing 'pattern'"
            assert "description" in info, f"{name} missing 'description'"
            assert "type" in info, f"{name} missing 'type'"


class TestDMIConfigToDict:
    """Test serialization."""

    def test_to_dict_returns_dict(self):
        cfg = DMIConfig()
        d = cfg.to_dict()
        assert isinstance(d, dict)

    def test_to_dict_has_required_keys(self):
        cfg = DMIConfig()
        d = cfg.to_dict()
        required = [
            "protect_deep_magic", "isolate_empirical", "guard_heavy_wizardry",
            "classification_confidence_threshold", "risk_score_block_threshold",
            "max_complexity_threshold", "dry_run", "known_classics_count",
        ]
        for key in required:
            assert key in d, f"Missing key: {key}"

    def test_to_dict_known_classics_count(self):
        cfg = DMIConfig()
        d = cfg.to_dict()
        assert d["known_classics_count"] == len(cfg.known_classics)

    def test_custom_values_roundtrip(self):
        cfg = DMIConfig(dry_run=True, max_complexity_threshold=50)
        d = cfg.to_dict()
        assert d["dry_run"] is True
        assert d["max_complexity_threshold"] == 50
