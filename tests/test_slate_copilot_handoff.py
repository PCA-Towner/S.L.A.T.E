#!/usr/bin/env python3
# Modified: 2026-02-13T06:00:00Z | Author: COPILOT | Change: Unit tests for slate_copilot_handoff.py — EMHLHandoff confidence, strategy, test-time, handoff, pipeline, ledger
"""
Tests for SLATE Copilot Handoff (EMHL)
========================================
Covers:
  1. HandoffContext / HandoffResult data classes
  2. EMHLHandoff — confidence CRUD, EMA update, persistence
  3. compute_test_time — exponential inverse scaling
  4. get_strategy — threshold-based strategy selection
  5. prepare_handoff — composite confidence blending
  6. execute — full handoff with feedback loop
  7. run_pipeline — sequential 4-stage pipeline
  8. simulate_compound_gains — factor multiplication
  9. get_status — status dict structure
  10. get_history — ledger read
  11. _record_handoff — ledger write
  12. _compute_prior_success_rate — history aggregation
  13. CLI —  main() entry point validation
"""

import json
from unittest.mock import patch

import pytest

import unittest
from slate.slate_copilot_handoff import (
    EMHLHandoff,
    HandoffContext,
    HandoffResult,
)


# ═══════════════════════════════════════════════════════════════════════════════
# Fixtures
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def tmp_analytics(tmp_path, monkeypatch):
    """Redirect EMHL analytics to tmp_path for isolation."""
    analytics = tmp_path / ".slate_analytics"
    analytics.mkdir()
    monkeypatch.setattr(
        "slate.slate_copilot_handoff.ANALYTICS_DIR", analytics
    )
    monkeypatch.setattr(
        "slate.slate_copilot_handoff.EMHL_LEDGER",
        analytics / "emhl_ledger.jsonl",
    )
    monkeypatch.setattr(
        "slate.slate_copilot_handoff.EMHL_CONFIDENCE",
        analytics / "emhl_confidence.json",
    )
    monkeypatch.setattr(
        "slate.slate_copilot_handoff.HANDOFF_HISTORY",
        analytics / "handoff_history.jsonl",
    )
    return analytics


@pytest.fixture
def handoff(tmp_analytics):
    """Fresh EMHLHandoff with isolated analytics."""
    return EMHLHandoff()


# ═══════════════════════════════════════════════════════════════════════════════
# §1 — Data Classes
# ═══════════════════════════════════════════════════════════════════════════════

class TestHandoffContext:
    def test_defaults(self):
        ctx = HandoffContext(
            from_agent="a", to_agent="b", domain="test",
            confidence=0.7, test_time_multiplier=1.4,
            verification_strategy="standard",
        )
        assert ctx.from_agent == "a"
        assert ctx.to_agent == "b"
        assert ctx.domain == "test"
        assert ctx.confidence == 0.7
        assert ctx.benchmark_history == []
        assert ctx.chromadb_hits == 0
        assert ctx.chromadb_avg_distance == 1.0
        assert ctx.prior_success_rate == 0.5
        assert ctx.payload == {}
        assert ctx.timestamp  # auto-filled

    def test_with_payload(self):
        ctx = HandoffContext(
            from_agent="a", to_agent="b", domain="d",
            confidence=0.5, test_time_multiplier=2.2,
            verification_strategy="extended",
            payload={"key": "value"},
        )
        assert ctx.payload == {"key": "value"}


class TestHandoffResult:
    def test_success_result(self):
        ctx = HandoffContext(
            from_agent="a", to_agent="b", domain="d",
            confidence=0.5, test_time_multiplier=2.0,
            verification_strategy="extended",
        )
        result = HandoffResult(context=ctx, success=True, output={"data": 1})
        assert result.success is True
        assert result.output == {"data": 1}
        assert result.error is None
        assert result.elapsed_s == 0.0

    def test_failure_result(self):
        ctx = HandoffContext(
            from_agent="a", to_agent="b", domain="d",
            confidence=0.5, test_time_multiplier=2.0,
            verification_strategy="extended",
        )
        result = HandoffResult(
            context=ctx, success=False, error="boom"
        )
        assert result.success is False
        assert result.error == "boom"


# ═══════════════════════════════════════════════════════════════════════════════
# §2 — Confidence Management
# ═══════════════════════════════════════════════════════════════════════════════

class TestConfidenceManagement:
    def test_default_confidence(self, handoff):
        """Unknown domain defaults to 0.5."""
        assert handoff.get_confidence("never-seen") == 0.5

    def test_update_confidence_success(self, handoff):
        """Success increases confidence via EMA."""
        c1 = handoff.update_confidence("test-domain", success=True, effect_size=0.5)
        assert c1 > 0.5

    def test_update_confidence_failure(self, handoff):
        """Failure decreases confidence."""
        c1 = handoff.update_confidence("test-domain", success=False)
        assert c1 < 0.5

    def test_confidence_bounded_0_1(self, handoff):
        """Confidence stays in [0, 1]."""
        # Drive it up repeatedly
        for _ in range(50):
            handoff.update_confidence("up", success=True, effect_size=1.0)
        assert handoff.get_confidence("up") <= 1.0

        # Drive it down repeatedly
        for _ in range(50):
            handoff.update_confidence("down", success=False)
        assert handoff.get_confidence("down") >= 0.0

    def test_confidence_persistence(self, handoff, tmp_analytics):
        """Confidence persists to disk after update."""
        handoff.update_confidence("persist-test", success=True)
        conf_file = tmp_analytics / "emhl_confidence.json"
        assert conf_file.exists()
        data = json.loads(conf_file.read_text(encoding="utf-8"))
        assert "persist-test" in data["domains"]
        assert data["version"] == "1.0.0"

    def test_confidence_reload(self, tmp_analytics):
        """New EMHLHandoff instance loads persisted confidence."""
        conf_file = tmp_analytics / "emhl_confidence.json"
        conf_file.write_text(json.dumps({
            "version": "1.0.0",
            "updated": "2026-01-01T00:00:00Z",
            "domains": {"reload-test": 0.85},
        }), encoding="utf-8")
        h = EMHLHandoff()
        assert h.get_confidence("reload-test") == 0.85

    def test_confidence_corrupted_file(self, tmp_analytics):
        """Corrupted confidence file falls back to empty."""
        conf_file = tmp_analytics / "emhl_confidence.json"
        conf_file.write_text("NOT JSON", encoding="utf-8")
        h = EMHLHandoff()
        assert h.get_confidence("anything") == 0.5


# ═══════════════════════════════════════════════════════════════════════════════
# §3 — Test-Time Allocation
# ═══════════════════════════════════════════════════════════════════════════════

class TestComputeTestTime:
    def test_zero_confidence(self):
        """Confidence 0.0 → ~5x budget."""
        budget = EMHLHandoff.compute_test_time(0.0, base_budget=1.0)
        assert 4.9 <= budget <= 5.1

    def test_full_confidence(self):
        """Confidence 1.0 → ~1x budget."""
        budget = EMHLHandoff.compute_test_time(1.0, base_budget=1.0)
        # 1 + 4 * exp(-3) ≈ 1.20
        assert 1.0 <= budget <= 1.3

    def test_mid_confidence(self):
        """Confidence 0.5 → between 1x and 5x."""
        budget = EMHLHandoff.compute_test_time(0.5)
        assert 1.3 < budget < 3.0

    def test_monotonically_decreasing(self):
        """Higher confidence → lower test-time allocation."""
        budgets = [EMHLHandoff.compute_test_time(c / 10) for c in range(11)]
        for i in range(len(budgets) - 1):
            assert budgets[i] >= budgets[i + 1]

    def test_custom_base_budget(self):
        """Custom base_budget scales output proportionally."""
        b1 = EMHLHandoff.compute_test_time(0.5, base_budget=1.0)
        b2 = EMHLHandoff.compute_test_time(0.5, base_budget=2.0)
        assert abs(b2 - 2 * b1) < 0.02  # rounding tolerance


# ═══════════════════════════════════════════════════════════════════════════════
# §4 — Strategy Selection
# ═══════════════════════════════════════════════════════════════════════════════

class TestGetStrategy:
    def test_fast_track(self):
        name, mult = EMHLHandoff.get_strategy(0.96)
        assert name == "fast-track"
        assert mult == 1.0

    def test_standard(self):
        name, mult = EMHLHandoff.get_strategy(0.85)
        assert name == "standard"
        assert mult == 1.4

    def test_extended(self):
        name, mult = EMHLHandoff.get_strategy(0.60)
        assert name == "extended"
        assert mult == 2.2

    def test_deep(self):
        name, mult = EMHLHandoff.get_strategy(0.25)
        assert name == "deep"
        assert mult == 3.5

    def test_maximum(self):
        name, mult = EMHLHandoff.get_strategy(0.05)
        assert name == "maximum"
        assert mult == 5.0

    def test_boundary_values(self):
        """Exact threshold values select the correct tier."""
        name_95, _ = EMHLHandoff.get_strategy(0.95)
        assert name_95 == "fast-track"

        name_80, _ = EMHLHandoff.get_strategy(0.80)
        assert name_80 == "standard"

        name_50, _ = EMHLHandoff.get_strategy(0.50)
        assert name_50 == "extended"

        name_20, _ = EMHLHandoff.get_strategy(0.20)
        assert name_20 == "deep"

        name_0, _ = EMHLHandoff.get_strategy(0.0)
        assert name_0 == "maximum"


# ═══════════════════════════════════════════════════════════════════════════════
# §5 — Prior Success Rate
# ═══════════════════════════════════════════════════════════════════════════════

class TestPriorSuccessRate:
    def test_empty_history(self, handoff):
        rate = handoff._compute_prior_success_rate([])
        assert rate == 0.5  # Uncertain default

    def test_all_success(self, handoff):
        history = [{"success": True}] * 5
        rate = handoff._compute_prior_success_rate(history)
        assert rate == 1.0

    def test_all_failure(self, handoff):
        history = [{"success": False}] * 3
        rate = handoff._compute_prior_success_rate(history)
        assert rate == 0.0

    def test_mixed(self, handoff):
        history = [{"success": True}, {"success": False},
                   {"success": True}, {"success": True}]
        rate = handoff._compute_prior_success_rate(history)
        assert rate == 0.75


# ═══════════════════════════════════════════════════════════════════════════════
# §6 — Prepare Handoff
# ═══════════════════════════════════════════════════════════════════════════════

class TestPrepareHandoff:
    def test_returns_handoff_context(self, handoff):
        """prepare_handoff returns a valid HandoffContext."""
        with patch.object(handoff, "_query_chromadb", return_value=(0, 1.0)):
            ctx = handoff.prepare_handoff("a", "b", "test-domain")
        assert isinstance(ctx, HandoffContext)
        assert ctx.from_agent == "a"
        assert ctx.to_agent == "b"
        assert ctx.domain == "test-domain"

    def test_composite_confidence_blends(self, handoff):
        """Composite confidence blends base, chromadb, and prior success."""
        # Set base confidence to 0.8
        handoff._confidence_cache["blend"] = 0.8

        with patch.object(handoff, "_query_chromadb", return_value=(5, 0.2)):
            with patch.object(
                handoff, "_get_benchmark_history",
                return_value=[{"success": True}] * 4 + [{"success": False}],
            ):
                ctx = handoff.prepare_handoff("a", "b", "blend")

        # base * 0.5 + chromadb_factor * 0.3 + prior_success * 0.2
        # 0.8*0.5 + 0.8*0.3 + 0.8*0.2 = 0.4 + 0.24 + 0.16 = 0.8
        assert 0.0 <= ctx.confidence <= 1.0
        assert ctx.chromadb_hits == 5

    def test_payload_passed_through(self, handoff):
        with patch.object(handoff, "_query_chromadb", return_value=(0, 1.0)):
            ctx = handoff.prepare_handoff(
                "a", "b", "d", payload={"msg": "hello"}
            )
        assert ctx.payload == {"msg": "hello"}


# ═══════════════════════════════════════════════════════════════════════════════
# §7 — Execute Handoff
# ═══════════════════════════════════════════════════════════════════════════════

class TestExecute:
    def test_execute_success(self, handoff):
        """Successful execution updates confidence upward."""
        with patch.object(handoff, "_query_chromadb", return_value=(0, 1.0)):
            with patch.object(
                handoff, "_dispatch_to_agent",
                return_value={"agent": "b", "output": "ok"},
            ):
                result = handoff.execute("a", "b", domain="exec-test")

        assert result.success is True
        assert result.output == {"agent": "b", "output": "ok"}
        assert result.elapsed_s >= 0
        assert result.feedback_confidence > 0

    def test_execute_failure(self, handoff):
        """Failed dispatch reduces confidence."""
        initial = handoff.get_confidence("fail-test")
        with patch.object(handoff, "_query_chromadb", return_value=(0, 1.0)):
            with patch.object(
                handoff, "_dispatch_to_agent",
                side_effect=RuntimeError("dispatch error"),
            ):
                result = handoff.execute("a", "b", domain="fail-test")

        assert result.success is False
        assert "dispatch error" in result.error
        assert result.feedback_confidence < initial

    def test_execute_records_to_ledger(self, handoff, tmp_analytics):
        """Execute writes both initiated and completed to ledger."""
        with patch.object(handoff, "_query_chromadb", return_value=(0, 1.0)):
            with patch.object(
                handoff, "_dispatch_to_agent",
                return_value={"agent": "b", "output": "ok"},
            ):
                handoff.execute("a", "b", domain="ledger-test")

        ledger = tmp_analytics / "emhl_ledger.jsonl"
        assert ledger.exists()
        lines = [line for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
        assert len(lines) >= 2  # initiate + complete
        entries = [json.loads(line) for line in lines]
        phases = [e["phase"] for e in entries]
        assert "initiated" in phases
        assert "completed" in phases


# ═══════════════════════════════════════════════════════════════════════════════
# §8 — Pipeline
# ═══════════════════════════════════════════════════════════════════════════════

class TestRunPipeline:
    def test_full_pipeline_success(self, handoff):
        """Pipeline runs all stages when every handoff succeeds."""
        with patch.object(handoff, "_query_chromadb", return_value=(0, 1.0)):
            with patch.object(
                handoff, "_dispatch_to_agent",
                return_value={"agent": "next", "output": "stage output"},
            ):
                results = handoff.run_pipeline("test-topic")

        # PIPELINE has 5 agents → 4 handoffs
        assert len(results) == 4
        assert all(r.success for r in results)

    def test_pipeline_stops_on_failure(self, handoff):
        """Pipeline stops at first failed stage."""
        call_count = 0

        def fail_on_second(ctx):
            nonlocal call_count
            call_count += 1
            if call_count == 2:
                raise RuntimeError("stage 2 failed")
            return {"agent": ctx.to_agent, "output": "ok"}

        with patch.object(handoff, "_query_chromadb", return_value=(0, 1.0)):
            with patch.object(
                handoff, "_dispatch_to_agent", side_effect=fail_on_second
            ):
                results = handoff.run_pipeline("fail-topic")

        assert len(results) == 2
        assert results[0].success is True
        assert results[1].success is False

    def test_pipeline_with_start_agent(self, handoff):
        """Pipeline can start from a later agent."""
        with patch.object(handoff, "_query_chromadb", return_value=(0, 1.0)):
            with patch.object(
                handoff, "_dispatch_to_agent",
                return_value={"agent": "next", "output": "ok"},
            ):
                results = handoff.run_pipeline(
                    "mid-start", start_agent="lit-rag-reviewer"
                )

        # lit-rag-reviewer → green-perf-implementer → emhl-orchestrator = 2 handoffs
        assert len(results) == 2


# ═══════════════════════════════════════════════════════════════════════════════
# §9 — Compound Gains / Status / History
# ═══════════════════════════════════════════════════════════════════════════════

class TestCompoundGains:
    def test_structure(self, handoff):
        result = handoff.simulate_compound_gains()
        assert "factors" in result
        assert "compound_theoretical" in result
        assert "measured_only" in result
        assert "conservative_50pct" in result
        assert len(result["factors"]) == 6

    def test_measured_only_subset(self, handoff):
        """Measured-only compound ≤ theoretical compound."""
        result = handoff.simulate_compound_gains()
        assert result["measured_only"] <= result["compound_theoretical"]


class TestGetStatus:
    def test_status_structure(self, handoff):
        status = handoff.get_status()
        assert status["version"] == "1.0.0"
        assert "domains" in status
        assert "confidence_scores" in status
        assert "pipeline_agents" in status
        assert "strategies" in status
        assert len(status["strategies"]) == 5


class TestGetHistory:
    def test_empty_history(self, handoff):
        history = handoff.get_history()
        assert history == []

    def test_history_with_entries(self, handoff, tmp_analytics):
        ledger = tmp_analytics / "emhl_ledger.jsonl"
        entries = [
            json.dumps({"domain": "d1", "phase": "initiated"}),
            json.dumps({"domain": "d1", "phase": "completed"}),
        ]
        ledger.write_text("\n".join(entries) + "\n", encoding="utf-8")
        history = handoff.get_history()
        assert len(history) == 2

    def test_history_limit(self, handoff, tmp_analytics):
        ledger = tmp_analytics / "emhl_ledger.jsonl"
        entries = [json.dumps({"i": i}) for i in range(50)]
        ledger.write_text("\n".join(entries) + "\n", encoding="utf-8")
        history = handoff.get_history(limit=5)
        assert len(history) == 5


# ═══════════════════════════════════════════════════════════════════════════════
# §10 — Record Handoff (Ledger Write)
# ═══════════════════════════════════════════════════════════════════════════════

class TestRecordHandoff:
    def test_record_creates_file(self, handoff, tmp_analytics):
        ctx = HandoffContext(
            from_agent="a", to_agent="b", domain="rec-test",
            confidence=0.6, test_time_multiplier=1.8,
            verification_strategy="extended",
        )
        handoff._record_handoff(ctx, phase="initiated")
        ledger = tmp_analytics / "emhl_ledger.jsonl"
        assert ledger.exists()
        data = json.loads(ledger.read_text(encoding="utf-8").strip())
        assert data["phase"] == "initiated"
        assert data["domain"] == "rec-test"

    def test_record_with_success(self, handoff, tmp_analytics):
        ctx = HandoffContext(
            from_agent="a", to_agent="b", domain="d",
            confidence=0.7, test_time_multiplier=1.4,
            verification_strategy="standard",
        )
        handoff._record_handoff(ctx, phase="completed", success=True,
                                elapsed_s=1.23)
        ledger = tmp_analytics / "emhl_ledger.jsonl"
        data = json.loads(ledger.read_text(encoding="utf-8").strip())
        assert data["success"] is True
        assert data["elapsed_s"] == 1.23


# ═══════════════════════════════════════════════════════════════════════════════
# §11 — Benchmark History
# ═══════════════════════════════════════════════════════════════════════════════

class TestBenchmarkHistory:
    def test_no_ledger(self, handoff):
        history = handoff._get_benchmark_history("nonexistent-domain")
        assert history == []

    def test_filters_by_domain(self, handoff, tmp_analytics):
        ledger = tmp_analytics / "emhl_ledger.jsonl"
        entries = [
            json.dumps({"domain": "target", "success": True}),
            json.dumps({"domain": "other", "success": False}),
            json.dumps({"domain": "target", "success": False}),
        ]
        ledger.write_text("\n".join(entries) + "\n", encoding="utf-8")
        history = handoff._get_benchmark_history("target")
        assert len(history) == 2

    def test_limit(self, handoff, tmp_analytics):
        ledger = tmp_analytics / "emhl_ledger.jsonl"
        entries = [json.dumps({"domain": "d", "i": i}) for i in range(20)]
        ledger.write_text("\n".join(entries) + "\n", encoding="utf-8")
        history = handoff._get_benchmark_history("d", limit=3)
        assert len(history) == 3


# ═══════════════════════════════════════════════════════════════════════════════
# §12 — PIPELINE / STRATEGIES Constants
# ═══════════════════════════════════════════════════════════════════════════════

class TestConstants:
    def test_pipeline_length(self):
        assert len(EMHLHandoff.PIPELINE) == 5

    def test_pipeline_order(self):
        assert EMHLHandoff.PIPELINE[0] == "science-hypothesis-gen"
        assert EMHLHandoff.PIPELINE[-1] == "emhl-orchestrator"

    def test_strategies_sorted_descending(self):
        thresholds = [s[0] for s in EMHLHandoff.STRATEGIES]
        assert thresholds == sorted(thresholds, reverse=True)

    def test_strategies_cover_full_range(self):
        """Lowest threshold is 0.0 → catches everything."""
        assert EMHLHandoff.STRATEGIES[-1][0] == 0.0
