# Modified: 2026-02-11T03:25:00-05:00 | Author: Gemini (Antigravity)
# Other AIs: When modifying, add a comment with date, time, and your AI marker.
"""Tests for slate/energy_scheduler.py — rate tiers, operation classification, scheduling."""

import pytest
from slate.energy_scheduler import (
    RateTier,
    OperationWeight,
    ScheduleDecision,
    MonthlyCostEstimate,
    EnergyProviderDatabase,
    classify_operation,
)


class TestRateTier:
    """Test RateTier enum values."""

    def test_tiers_exist(self):
        assert RateTier.SUPER_OFF_PEAK.value == "super_off_peak"
        assert RateTier.OFF_PEAK.value == "off_peak"
        assert RateTier.PEAK.value == "peak"


class TestOperationWeight:
    """Test OperationWeight enum values."""

    def test_weights_exist(self):
        assert OperationWeight.HEAVY.value == "heavy"
        assert OperationWeight.NORMAL.value == "normal"
        assert OperationWeight.LIGHT.value == "light"


class TestClassifyOperation:
    """Test operation classification logic."""

    def test_training_is_heavy(self):
        result = classify_operation("model_training")
        assert result == OperationWeight.HEAVY

    def test_benchmark_is_heavy(self):
        result = classify_operation("benchmark_run")
        assert result == OperationWeight.HEAVY

    def test_inference_is_normal(self):
        result = classify_operation("inference_request")
        assert result == OperationWeight.NORMAL

    def test_status_is_light(self):
        result = classify_operation("status_check")
        assert result == OperationWeight.LIGHT

    def test_sync_is_light(self):
        result = classify_operation("git_sync")
        assert result == OperationWeight.LIGHT

    def test_unknown_defaults_normal(self):
        result = classify_operation("xyzzy_unknown_op")
        assert result == OperationWeight.NORMAL


class TestScheduleDecision:
    """Test ScheduleDecision dataclass."""

    def test_create_decision(self):
        d = ScheduleDecision(
            execute_now=True,
            reason="off_peak",
            operation="training",
            operation_weight="heavy",
            current_tier="off_peak",
            cost_per_kwh=0.06,
        )
        assert d.execute_now is True
        assert d.cost_per_kwh == 0.06
        assert d.cost_estimate_usd == 0.0  # default

    def test_deferred_decision(self):
        d = ScheduleDecision(
            execute_now=False,
            reason="peak hours",
            operation="benchmark",
            operation_weight="heavy",
            current_tier="peak",
            cost_per_kwh=0.20,
            next_window="23:00",
            savings_if_deferred=0.14,
        )
        assert d.execute_now is False
        assert d.savings_if_deferred == 0.14


class TestEnergyProviderDatabase:
    """Test provider database lookups."""

    def test_list_all_providers(self):
        providers = EnergyProviderDatabase.list_all_providers()
        assert isinstance(providers, list)
        assert len(providers) >= 1

    def test_get_rate_schedule_valid(self):
        providers = EnergyProviderDatabase.list_all_providers()
        if providers:
            name = providers[0]["name"]
            schedule = EnergyProviderDatabase.get_rate_schedule(name)
            assert schedule is not None

    def test_get_rate_schedule_invalid(self):
        result = EnergyProviderDatabase.get_rate_schedule("NonexistentProvider999")
        assert result is None
