#!/usr/bin/env python3
# Modified: 2026-02-13T06:15:00Z | Author: COPILOT | Change: Unit tests for emhl_orchestrator.py — simulation, compound table, domain discovery, confidence decay, agent.md generation
"""
Tests for EMHL Orchestrator
==============================
Covers:
  1. SimulationResult / PipelineStageResult data classes
  2. EMHLOrchestrator — lazy init, handoff property
  3. simulate() — Monte Carlo compound gains
  4. compound_table() — formatted output
  5. discover_domains() — dispatch log parsing
  6. apply_decay() — time-based confidence decay
  7. generate_agent_md() — .agent.md template generation
  8. save_agent_md() — file persistence
  9. get_status() — status dict structure
  10. run_full_pipeline() — delegated pipeline execution
"""

import json
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, MagicMock

import pytest

import unittest
from slate.emhl_orchestrator import (
    EMHLOrchestrator,
    SimulationResult,
    PipelineStageResult,
)


# ═══════════════════════════════════════════════════════════════════════════════
# Fixtures
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def tmp_env(tmp_path, monkeypatch):
    """Redirect all orchestrator paths to tmp_path."""
    analytics = tmp_path / ".slate_analytics"
    analytics.mkdir()
    data = tmp_path / "data"
    data.mkdir()
    agents = tmp_path / ".github" / "agents"
    agents.mkdir(parents=True)

    monkeypatch.setattr("slate.emhl_orchestrator.ANALYTICS_DIR", analytics)
    monkeypatch.setattr("slate.emhl_orchestrator.DISPATCH_LOG",
                        data / "subagent_dispatch_log.jsonl")
    monkeypatch.setattr("slate.emhl_orchestrator.AGENTS_DIR", agents)

    # Also redirect handoff paths so EMHLHandoff doesn't write to real disk
    monkeypatch.setattr("slate.slate_copilot_handoff.ANALYTICS_DIR", analytics)
    monkeypatch.setattr("slate.slate_copilot_handoff.EMHL_LEDGER",
                        analytics / "emhl_ledger.jsonl")
    monkeypatch.setattr("slate.slate_copilot_handoff.EMHL_CONFIDENCE",
                        analytics / "emhl_confidence.json")
    monkeypatch.setattr("slate.slate_copilot_handoff.HANDOFF_HISTORY",
                        analytics / "handoff_history.jsonl")

    return {
        "analytics": analytics,
        "data": data,
        "agents": agents,
        "dispatch_log": data / "subagent_dispatch_log.jsonl",
    }


@pytest.fixture
def orch(tmp_env):
    """Fresh EMHLOrchestrator with isolated paths."""
    return EMHLOrchestrator()


# ═══════════════════════════════════════════════════════════════════════════════
# §1 — Data Classes
# ═══════════════════════════════════════════════════════════════════════════════

class TestSimulationResult:
    def test_fields(self):
        sr = SimulationResult(
            n_trials=100, mean_compound=1000.0, median_compound=950.0,
            p5_compound=500.0, p95_compound=2000.0, std_dev=300.0,
            factors={"a": {"mean": 2.0, "std": 0.5}},
            note="test",
        )
        assert sr.n_trials == 100
        assert sr.mean_compound == 1000.0
        assert sr.note == "test"


class TestPipelineStageResult:
    def test_fields(self):
        psr = PipelineStageResult(
            stage=1, from_agent="a", to_agent="b",
            success=True, confidence=0.7, strategy="standard",
            elapsed_s=1.2,
        )
        assert psr.stage == 1
        assert psr.success is True
        assert psr.error is None


# ═══════════════════════════════════════════════════════════════════════════════
# §2 — Lazy Init
# ═══════════════════════════════════════════════════════════════════════════════

class TestLazyInit:
    def test_handoff_lazy(self, orch):
        """_handoff starts as None, lazy-initialized on access."""
        assert orch._handoff is None
        _ = orch.handoff  # triggers lazy init
        assert orch._handoff is not None

    def test_handoff_singleton(self, orch):
        """Repeated access returns same instance."""
        h1 = orch.handoff
        h2 = orch.handoff
        assert h1 is h2


# ═══════════════════════════════════════════════════════════════════════════════
# §3 — Monte Carlo Simulation
# ═══════════════════════════════════════════════════════════════════════════════

class TestSimulate:
    def test_returns_simulation_result(self, orch):
        result = orch.simulate(n=100)
        assert isinstance(result, SimulationResult)
        assert result.n_trials == 100

    def test_percentiles_ordered(self, orch):
        result = orch.simulate(n=1000)
        assert result.p5_compound <= result.median_compound
        assert result.median_compound <= result.p95_compound

    def test_mean_positive(self, orch):
        result = orch.simulate(n=500)
        assert result.mean_compound > 0

    def test_std_dev_positive(self, orch):
        result = orch.simulate(n=500)
        assert result.std_dev > 0

    def test_factors_in_result(self, orch):
        result = orch.simulate(n=10)
        assert len(result.factors) == len(EMHLOrchestrator.FACTORS)
        for name in EMHLOrchestrator.FACTORS:
            assert name in result.factors

    def test_deterministic_seed(self, orch):
        """With same seed, results should be reproducible."""
        import random
        random.seed(42)
        r1 = orch.simulate(n=100)
        random.seed(42)
        r2 = orch.simulate(n=100)
        assert r1.mean_compound == r2.mean_compound


# ═══════════════════════════════════════════════════════════════════════════════
# §4 — Compound Table
# ═══════════════════════════════════════════════════════════════════════════════

class TestCompoundTable:
    def test_returns_string(self, orch):
        table = orch.compound_table()
        assert isinstance(table, str)

    def test_contains_all_factors(self, orch):
        table = orch.compound_table()
        for name in EMHLOrchestrator.FACTORS:
            assert name in table

    def test_contains_borders(self, orch):
        table = orch.compound_table()
        assert "╔" in table
        assert "╚" in table


# ═══════════════════════════════════════════════════════════════════════════════
# §5 — Domain Discovery
# ═══════════════════════════════════════════════════════════════════════════════

class TestDiscoverDomains:
    def test_empty_log(self, orch):
        """No dispatch log → empty domains."""
        domains = orch.discover_domains()
        assert domains == []

    def test_parses_dispatch_log(self, orch, tmp_env):
        log = tmp_env["dispatch_log"]
        entries = [
            json.dumps({"task_type": "code_gen", "model": "slate-coder",
                        "elapsed_s": 1.5}),
            json.dumps({"task_type": "code_gen", "model": "slate-coder",
                        "elapsed_s": 2.0}),
            json.dumps({"task_type": "classify", "model": "slate-fast",
                        "elapsed_s": 0.3}),
        ]
        log.write_text("\n".join(entries) + "\n", encoding="utf-8")
        domains = orch.discover_domains()
        assert len(domains) == 2

        # Sorted by count descending
        assert domains[0]["domain"] == "code_gen"
        assert domains[0]["count"] == 2
        assert abs(domains[0]["avg_elapsed"] - 1.75) < 0.01

        assert domains[1]["domain"] == "classify"
        assert domains[1]["count"] == 1

    def test_skips_malformed_lines(self, orch, tmp_env):
        log = tmp_env["dispatch_log"]
        log.write_text(
            "NOT JSON\n"
            + json.dumps({"task_type": "ok", "model": "m", "elapsed_s": 0.1})
            + "\n",
            encoding="utf-8",
        )
        domains = orch.discover_domains()
        assert len(domains) == 1


# ═══════════════════════════════════════════════════════════════════════════════
# §6 — Confidence Decay
# ═══════════════════════════════════════════════════════════════════════════════

class TestApplyDecay:
    def test_no_stale_domains(self, orch, tmp_env):
        """No ledger entries → no decay."""
        decayed = orch.apply_decay(days=30)
        assert decayed == []

    def test_decays_stale_domain(self, orch, tmp_env):
        """Domains not accessed for >days lose confidence."""
        # Set initial confidence
        orch.handoff._confidence_cache["stale-domain"] = 0.8
        orch.handoff._save_confidence()

        # Write a ledger entry 60 days ago
        old_ts = (datetime.now(timezone.utc) - timedelta(days=60)).isoformat()
        ledger = tmp_env["analytics"] / "emhl_ledger.jsonl"
        entry = json.dumps({"domain": "stale-domain", "timestamp": old_ts})
        ledger.write_text(entry + "\n", encoding="utf-8")

        decayed = orch.apply_decay(days=30, rate=0.01)
        assert len(decayed) == 1
        assert decayed[0]["domain"] == "stale-domain"
        assert decayed[0]["new"] < decayed[0]["old"]

    def test_recent_domain_not_decayed(self, orch, tmp_env):
        """Recently accessed domains keep their confidence."""
        orch.handoff._confidence_cache["fresh-domain"] = 0.9
        orch.handoff._save_confidence()

        recent_ts = (datetime.now(timezone.utc) - timedelta(days=5)).isoformat()
        ledger = tmp_env["analytics"] / "emhl_ledger.jsonl"
        entry = json.dumps({"domain": "fresh-domain", "timestamp": recent_ts})
        ledger.write_text(entry + "\n", encoding="utf-8")

        decayed = orch.apply_decay(days=30)
        assert len(decayed) == 0

    def test_decay_floor(self, orch, tmp_env):
        """Confidence doesn't go below 0.1."""
        orch.handoff._confidence_cache["floor-test"] = 0.15
        orch.handoff._save_confidence()

        old_ts = (datetime.now(timezone.utc) - timedelta(days=365)).isoformat()
        ledger = tmp_env["analytics"] / "emhl_ledger.jsonl"
        entry = json.dumps({"domain": "floor-test", "timestamp": old_ts})
        ledger.write_text(entry + "\n", encoding="utf-8")

        decayed = orch.apply_decay(days=30, rate=0.01)
        if decayed:
            assert decayed[0]["new"] >= 0.1


# ═══════════════════════════════════════════════════════════════════════════════
# §7 — .agent.md Generator
# ═══════════════════════════════════════════════════════════════════════════════

class TestGenerateAgentMd:
    def test_returns_markdown(self, orch):
        md = orch.generate_agent_md("cold-start")
        assert "cold-start" in md
        assert "---" in md  # YAML frontmatter
        assert "name:" in md
        assert "description:" in md

    def test_contains_emhl_context(self, orch):
        md = orch.generate_agent_md("gpu-opt", "GPU optimizer agent")
        assert "Confidence:" in md
        assert "Strategy:" in md
        assert "GPU optimizer agent" in md

    def test_sanitizes_name(self, orch):
        md = orch.generate_agent_md("some_cool domain")
        assert "name: some-cool-domain" in md


class TestSaveAgentMd:
    def test_saves_file(self, orch, tmp_env):
        path = orch.save_agent_md("save-test", "Test agent")
        assert path.exists()
        content = path.read_text(encoding="utf-8")
        assert "save-test" in content

    def test_file_location(self, orch, tmp_env):
        path = orch.save_agent_md("location-test")
        assert path.parent == tmp_env["agents"]
        assert path.name == "location-test.agent.md"


# ═══════════════════════════════════════════════════════════════════════════════
# §8 — FACTORS Constant
# ═══════════════════════════════════════════════════════════════════════════════

class TestFactors:
    def test_has_6_factors(self):
        assert len(EMHLOrchestrator.FACTORS) == 6

    def test_each_factor_has_required_keys(self):
        for name, info in EMHLOrchestrator.FACTORS.items():
            assert "mean" in info, f"{name} missing mean"
            assert "std" in info, f"{name} missing std"
            assert "source" in info, f"{name} missing source"
            assert "measured" in info, f"{name} missing measured"
            assert "benchmark" in info, f"{name} missing benchmark"

    def test_green_cot_is_reduction(self):
        """Green CoT factor is < 1.0 (reduction, not gain)."""
        assert EMHLOrchestrator.FACTORS["green_cot_energy"]["mean"] < 1.0


# ═══════════════════════════════════════════════════════════════════════════════
# §9 — Get Status
# ═══════════════════════════════════════════════════════════════════════════════

class TestGetStatus:
    def test_status_structure(self, orch):
        status = orch.get_status()
        assert "orchestrator" in status
        assert "handoff_status" in status
        assert "discovered_domains" in status
        assert "agent_md_dir" in status
        assert "existing_agents" in status

    def test_status_lists_agents(self, orch, tmp_env):
        """Status includes existing .agent.md files."""
        (tmp_env["agents"] / "test-agent.agent.md").write_text(
            "test", encoding="utf-8"
        )
        status = orch.get_status()
        assert "test-agent.agent.md" in status["existing_agents"]


# ═══════════════════════════════════════════════════════════════════════════════
# §10 — Pipeline Execution (Mocked)
# ═══════════════════════════════════════════════════════════════════════════════

class TestRunFullPipeline:
    def test_pipeline_returns_results(self, orch):
        """run_full_pipeline delegates to handoff.execute per stage."""
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.output = {"data": "ok"}
        mock_result.error = None
        mock_result.elapsed_s = 0.1
        mock_result.context = MagicMock()
        mock_result.context.confidence = 0.6
        mock_result.context.verification_strategy = "extended"

        with patch.object(orch.handoff, "execute", return_value=mock_result):
            results = orch.run_full_pipeline("test-pipeline")

        # 5 pipeline agents → 4 stages
        assert len(results) == 4
        assert all(r.success for r in results)

    def test_pipeline_stops_on_failure(self, orch):
        """Pipeline halts when a stage fails."""
        call_count = 0

        def mock_execute(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            result = MagicMock()
            result.success = call_count != 2
            result.output = {"data": "ok"} if result.success else None
            result.error = "fail" if not result.success else None
            result.elapsed_s = 0.1
            result.context = MagicMock()
            result.context.confidence = 0.5
            result.context.verification_strategy = "extended"
            return result

        with patch.object(orch.handoff, "execute", side_effect=mock_execute):
            results = orch.run_full_pipeline("fail-pipeline")

        assert len(results) == 2
        assert results[0].success is True
        assert results[1].success is False
