#!/usr/bin/env python3
# Modified: 2026-02-13T06:30:00Z | Author: COPILOT | Change: Unit tests for emmht_langgraph.py — StateGraph, routing, RL feedback, status, graph viz
"""
Tests for EMMHT LangGraph StateGraph
=======================================
Covers:
  1. EMMHTState TypedDict — schema validation
  2. EMMHTResult / NodeMetrics data classes
  3. EMMHTGraph construction — nodes, edges, checkpointer
  4. Conditional routing — _route_after_researcher, _route_after_verifier, _route_after_implementer
  5. RL feedback node — alloc_eff formula, eta-scheduling, confidence update
  6. run_pipeline — full pipeline via mocked router
  7. get_status — status dict structure
  8. get_graph_viz — ASCII visualization
  9. NODES / RL constants
  10. _reducer_append — list concatenation
"""

import json
import math
from unittest.mock import MagicMock
from dataclasses import asdict

import pytest

import unittest
from slate.emmht_langgraph import (
    EMMHTGraph,
    EMMHTResult,
    EMMHTState,
    NodeMetrics,
    _reducer_append,
)


# ═══════════════════════════════════════════════════════════════════════════════
# Fixtures
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def tmp_env(tmp_path, monkeypatch):
    """Redirect EMMHT paths to tmp for isolation."""
    analytics = tmp_path / ".slate_analytics"
    analytics.mkdir()
    monkeypatch.setattr("slate.emmht_langgraph.ANALYTICS_DIR", analytics)
    monkeypatch.setattr("slate.emmht_langgraph.EMMHT_LEDGER",
                        analytics / "emmht_ledger.jsonl")
    monkeypatch.setattr("slate.emmht_langgraph.EMMHT_STATE",
                        analytics / "emmht_state.json")
    # Redirect handoff paths too
    monkeypatch.setattr("slate.slate_copilot_handoff.ANALYTICS_DIR", analytics)
    monkeypatch.setattr("slate.slate_copilot_handoff.EMHL_LEDGER",
                        analytics / "emhl_ledger.jsonl")
    monkeypatch.setattr("slate.slate_copilot_handoff.EMHL_CONFIDENCE",
                        analytics / "emhl_confidence.json")
    monkeypatch.setattr("slate.slate_copilot_handoff.HANDOFF_HISTORY",
                        analytics / "handoff_history.jsonl")
    return analytics


@pytest.fixture
def graph(tmp_env):
    """Fresh EMMHTGraph with isolated paths."""
    return EMMHTGraph()


def _make_state(**overrides) -> EMMHTState:
    """Helper to create a valid EMMHTState dict."""
    base: EMMHTState = {
        "domain": "test",
        "topic": "test-topic",
        "run_id": "test-run-001",
        "confidence": 0.5,
        "test_time_multiplier": 2.2,
        "verification_strategy": "extended",
        "current_stage": 0,
        "max_stages": 5,
        "messages": [],
        "alloc_steps": 0,
        "stage_results": [],
        "should_skip": False,
        "pipeline_complete": False,
        "error": None,
    }
    base.update(overrides)
    return base


# ═══════════════════════════════════════════════════════════════════════════════
# §1 — Reducer
# ═══════════════════════════════════════════════════════════════════════════════

class TestReducerAppend:
    def test_appends_lists(self):
        assert _reducer_append([1, 2], [3, 4]) == [1, 2, 3, 4]

    def test_empty_left(self):
        assert _reducer_append([], [5]) == [5]

    def test_empty_right(self):
        assert _reducer_append([1], []) == [1]


# ═══════════════════════════════════════════════════════════════════════════════
# §2 — Data Classes
# ═══════════════════════════════════════════════════════════════════════════════

class TestEMMHTResult:
    def test_success_result(self):
        r = EMMHTResult(
            run_id="r1", domain="d", stages_completed=3,
            stages_total=5, success=True, elapsed_s=1.5,
            confidence_start=0.5, confidence_end=0.7,
            alloc_efficiency=0.85,
        )
        assert r.success is True
        assert r.error is None
        assert r.stage_results == []

    def test_failure_result(self):
        r = EMMHTResult(
            run_id="r2", domain="d", stages_completed=0,
            stages_total=0, success=False, elapsed_s=0.1,
            confidence_start=0.5, confidence_end=0.5,
            alloc_efficiency=0.0, error="boom",
        )
        assert r.success is False
        assert r.error == "boom"


class TestNodeMetrics:
    def test_fields(self):
        m = NodeMetrics(
            node_name="researcher", elapsed_s=0.5, tokens_used=100,
            model_used="slate-planner", confidence_at_entry=0.6,
            strategy_at_entry="extended", success=True,
            output_preview="some output",
        )
        assert m.node_name == "researcher"
        assert m.success is True
        d = asdict(m)
        assert "node_name" in d


# ═══════════════════════════════════════════════════════════════════════════════
# §3 — Graph Construction
# ═══════════════════════════════════════════════════════════════════════════════

class TestGraphConstruction:
    def test_graph_has_5_nodes(self, graph):
        assert len(graph.NODES) == 5

    def test_node_names(self, graph):
        expected = {"researcher", "verifier", "reviewer",
                    "implementer", "meta_orchestrator"}
        assert set(graph.NODES.keys()) == expected

    def test_compiled_graph_exists(self, graph):
        """Graph compiles without error."""
        assert graph._compiled is not None

    def test_checkpointer_is_memory_saver(self, graph):
        from langgraph.checkpoint.memory import MemorySaver
        assert isinstance(graph._checkpointer, MemorySaver)


# ═══════════════════════════════════════════════════════════════════════════════
# §4 — Lazy Properties
# ═══════════════════════════════════════════════════════════════════════════════

class TestLazyProperties:
    def test_handoff_lazy(self, graph):
        assert graph._handoff is None
        _ = graph.handoff
        assert graph._handoff is not None

    def test_handoff_singleton(self, graph):
        h1 = graph.handoff
        h2 = graph.handoff
        assert h1 is h2


# ═══════════════════════════════════════════════════════════════════════════════
# §5 — Conditional Routing
# ═══════════════════════════════════════════════════════════════════════════════

class TestRouteAfterResearcher:
    def test_high_confidence_skips(self, graph):
        """conf >= 0.95 → skip_to_implementer."""
        state = _make_state(confidence=0.96)
        assert graph._route_after_researcher(state) == "skip_to_implementer"

    def test_low_confidence_to_verifier(self, graph):
        """conf < 0.95 → verifier."""
        state = _make_state(confidence=0.5)
        assert graph._route_after_researcher(state) == "verifier"

    def test_error_goes_to_end(self, graph):
        state = _make_state(error="some error")
        assert graph._route_after_researcher(state) == "end"

    def test_boundary_095(self, graph):
        """Exactly 0.95 → skip_to_implementer."""
        state = _make_state(confidence=0.95)
        assert graph._route_after_researcher(state) == "skip_to_implementer"


class TestRouteAfterVerifier:
    def test_high_confidence_skips_reviewer(self, graph):
        """conf >= 0.80 → skip_to_implementer."""
        state = _make_state(confidence=0.85)
        assert graph._route_after_verifier(state) == "skip_to_implementer"

    def test_low_confidence_to_reviewer(self, graph):
        """conf < 0.80 → reviewer."""
        state = _make_state(confidence=0.5)
        assert graph._route_after_verifier(state) == "reviewer"

    def test_error_goes_to_end(self, graph):
        state = _make_state(error="err")
        assert graph._route_after_verifier(state) == "end"

    def test_boundary_080(self, graph):
        state = _make_state(confidence=0.80)
        assert graph._route_after_verifier(state) == "skip_to_implementer"


class TestRouteAfterImplementer:
    def test_success_to_meta(self, graph):
        state = _make_state()
        assert graph._route_after_implementer(state) == "meta_orchestrator"

    def test_error_to_rl_feedback(self, graph):
        state = _make_state(error="impl error")
        assert graph._route_after_implementer(state) == "rl_feedback"


# ═══════════════════════════════════════════════════════════════════════════════
# §6 — RL Feedback Computation
# ═══════════════════════════════════════════════════════════════════════════════

class TestRLFeedback:
    def test_alloc_eff_formula(self):
        """1 - exp(-λ * steps) with λ=0.5."""
        assert abs(1 - math.exp(-0.5 * 0) - 0.0) < 0.001
        assert abs(1 - math.exp(-0.5 * 5) - 0.9179) < 0.01
        assert 1 - math.exp(-0.5 * 10) > 0.99

    def test_eta_scheduling(self):
        """η_t = η₀ / (1 + t/τ) with η₀=0.1, τ=15."""
        eta_0 = EMMHTGraph.ETA
        tau = EMMHTGraph.TAU
        # Step 0
        eta_t0 = eta_0 / (1 + 0 / tau)
        assert eta_t0 == 0.1
        # Step 15
        eta_t15 = eta_0 / (1 + 15 / tau)
        assert abs(eta_t15 - 0.05) < 0.001
        # Step 45
        eta_t45 = eta_0 / (1 + 45 / tau)
        assert abs(eta_t45 - 0.025) < 0.001

    def test_rl_node_updates_confidence(self, graph, tmp_env):
        """RL feedback node updates confidence based on accuracy."""
        state = _make_state(
            confidence=0.5,
            alloc_steps=5,
            stage_results=[
                {"success": True},
                {"success": True},
                {"success": False},
            ],
        )

        # Mock chroma dependencies to avoid import issues
        mock_rl = MagicMock()
        mock_rl.update.side_effect = Exception("No chroma")
        graph._rl_chroma = mock_rl

        mock_chroma = MagicMock()
        mock_chroma.serialize_handoff_context.side_effect = Exception("No chroma")
        graph._chroma_mem = mock_chroma

        result = graph._node_rl_feedback(state)

        # Check it returns updated confidence
        assert "confidence" in result
        assert result["pipeline_complete"] is True
        assert len(result["messages"]) == 1
        assert "RL Update" in result["messages"][0]["content"]

    def test_rl_node_fallback_local(self, graph, tmp_env):
        """When Chroma RL fails, falls back to local computation."""
        mock_rl = MagicMock()
        mock_rl.update.side_effect = Exception("No chroma")
        graph._rl_chroma = mock_rl
        mock_chroma = MagicMock()
        mock_chroma.serialize_handoff_context.side_effect = Exception("No chroma")
        graph._chroma_mem = mock_chroma

        state = _make_state(
            confidence=0.5, alloc_steps=3,
            stage_results=[{"success": True}] * 3,
        )
        result = graph._node_rl_feedback(state)

        # Accuracy = 1.0 > threshold 0.7, so delta > 0
        assert result["confidence"] > 0.5

    def test_rl_writes_ledger(self, graph, tmp_env):
        """RL feedback node writes to EMMHT ledger."""
        mock_rl = MagicMock()
        mock_rl.update.side_effect = Exception("No chroma")
        graph._rl_chroma = mock_rl
        mock_chroma = MagicMock()
        mock_chroma.serialize_handoff_context.side_effect = Exception("No chroma")
        graph._chroma_mem = mock_chroma

        state = _make_state(
            confidence=0.5, alloc_steps=2,
            stage_results=[{"success": True}],
        )
        graph._node_rl_feedback(state)

        ledger = tmp_env / "emmht_ledger.jsonl"
        assert ledger.exists()
        data = json.loads(ledger.read_text(encoding="utf-8").strip())
        assert data["domain"] == "test"
        assert "alloc_eff" in data
        assert "confidence_after" in data


# ═══════════════════════════════════════════════════════════════════════════════
# §7 — Node Implementations (Mocked Router)
# ═══════════════════════════════════════════════════════════════════════════════

class TestNodeResearcher:
    def test_researcher_returns_state_update(self, graph, tmp_env):
        mock_router = MagicMock()
        mock_router.plan.return_value = "Hypothesis: X reduces latency"
        graph._router = mock_router

        mock_chroma = MagicMock()
        mock_chroma.retrieve.return_value = MagicMock(k_returned=0, documents=[], metadatas=[])
        mock_chroma.store_episode.return_value = None
        graph._chroma_mem = mock_chroma

        state = _make_state()
        result = graph._node_researcher(state)

        assert result["current_stage"] == 1
        assert result["alloc_steps"] == 1
        assert len(result["messages"]) == 1
        assert result["messages"][0]["role"] == "researcher"

    def test_researcher_error_handling(self, graph, tmp_env):
        mock_router = MagicMock()
        mock_router.plan.side_effect = RuntimeError("model down")
        graph._router = mock_router

        mock_chroma = MagicMock()
        mock_chroma.retrieve.return_value = MagicMock(k_returned=0, documents=[], metadatas=[])
        graph._chroma_mem = mock_chroma

        state = _make_state()
        result = graph._node_researcher(state)

        assert "error" in result
        assert "model down" in result["error"]


class TestNodeVerifier:
    def test_verifier_updates_confidence(self, graph, tmp_env):
        mock_router = MagicMock()
        mock_router.generate.return_value = "Validation: confirmed"
        graph._router = mock_router

        state = _make_state(
            messages=[{"role": "researcher", "content": "hypothesis"}]
        )
        result = graph._node_verifier(state)

        assert result["current_stage"] == 2
        assert "confidence" in result

    def test_verifier_failure(self, graph, tmp_env):
        mock_router = MagicMock()
        mock_router.generate.side_effect = RuntimeError("fail")
        graph._router = mock_router

        state = _make_state()
        result = graph._node_verifier(state)
        assert "error" in result


class TestNodeReviewer:
    def test_reviewer_returns_stage_3(self, graph, tmp_env):
        mock_router = MagicMock()
        mock_router.summarize.return_value = "Review: consistent with lit"
        graph._router = mock_router

        state = _make_state(
            messages=[{"role": "verifier", "content": "valid"}]
        )
        result = graph._node_reviewer(state)
        assert result["current_stage"] == 3

    def test_reviewer_failure(self, graph, tmp_env):
        mock_router = MagicMock()
        mock_router.summarize.side_effect = RuntimeError("fail")
        graph._router = mock_router

        state = _make_state()
        result = graph._node_reviewer(state)
        assert result["stage_results"][0]["success"] is False


class TestNodeImplementer:
    def test_implementer_returns_stage_4(self, graph, tmp_env):
        mock_router = MagicMock()
        mock_router.generate.return_value = "Implementation code here"
        graph._router = mock_router

        state = _make_state()
        result = graph._node_implementer(state)
        assert result["current_stage"] == 4
        assert "confidence" in result

    def test_implementer_failure(self, graph, tmp_env):
        mock_router = MagicMock()
        mock_router.generate.side_effect = RuntimeError("fail")
        graph._router = mock_router

        state = _make_state()
        result = graph._node_implementer(state)
        assert "error" in result


class TestNodeMetaOrchestrator:
    def test_meta_returns_stage_5(self, graph, tmp_env):
        mock_router = MagicMock()
        mock_router.summarize.return_value = "Pipeline summary"
        graph._router = mock_router

        state = _make_state(
            stage_results=[
                {"success": True, "elapsed_s": 0.5},
                {"success": True, "elapsed_s": 0.3},
            ]
        )
        result = graph._node_meta_orchestrator(state)
        assert result["current_stage"] == 5
        assert result["pipeline_complete"] is True


# ═══════════════════════════════════════════════════════════════════════════════
# §8 — Status & Visualization
# ═══════════════════════════════════════════════════════════════════════════════

class TestGetStatus:
    def test_status_structure(self, graph):
        status = graph.get_status()
        assert status["version"] == "1.0.0"
        assert "LangGraph" in status["graph_type"]
        assert len(status["nodes"]) == 5
        assert "rl_params" in status
        assert status["rl_params"]["lambda"] == 0.5
        assert status["rl_params"]["eta_0"] == 0.1
        assert status["rl_params"]["tau"] == 15.0
        assert status["rl_params"]["threshold"] == 0.7

    def test_status_with_ledger(self, graph, tmp_env):
        ledger = tmp_env / "emmht_ledger.jsonl"
        ledger.write_text(
            json.dumps({"entry": 1}) + "\n"
            + json.dumps({"entry": 2}) + "\n",
            encoding="utf-8",
        )
        status = graph.get_status()
        assert status["ledger_entries"] == 2


class TestGetGraphViz:
    def test_contains_all_nodes(self, graph):
        viz = graph.get_graph_viz()
        assert "researcher" in viz
        assert "verifier" in viz
        assert "reviewer" in viz
        assert "implementer" in viz
        assert "rl_feedback" in viz
        assert "END" in viz

    def test_is_string(self, graph):
        assert isinstance(graph.get_graph_viz(), str)


# ═══════════════════════════════════════════════════════════════════════════════
# §9 — Constants
# ═══════════════════════════════════════════════════════════════════════════════

class TestConstants:
    def test_lambda(self):
        assert EMMHTGraph.LAMBDA == 0.5

    def test_eta(self):
        assert EMMHTGraph.ETA == 0.1

    def test_threshold(self):
        assert EMMHTGraph.THRESHOLD == 0.7

    def test_tau(self):
        assert EMMHTGraph.TAU == 15.0

    def test_node_agent_mapping(self):
        assert EMMHTGraph.NODES["researcher"] == "science-hypothesis-gen"
        assert EMMHTGraph.NODES["verifier"] == "sim-validator"
        assert EMMHTGraph.NODES["reviewer"] == "lit-rag-reviewer"
        assert EMMHTGraph.NODES["implementer"] == "green-perf-implementer"
        assert EMMHTGraph.NODES["meta_orchestrator"] == "emhl-orchestrator"


# ═══════════════════════════════════════════════════════════════════════════════
# §10 — Pipeline (Full, Mocked)
# ═══════════════════════════════════════════════════════════════════════════════

class TestRunPipeline:
    def test_pipeline_returns_emmht_result(self, graph, tmp_env):
        """Full pipeline returns EMMHTResult when all nodes succeed."""
        mock_router = MagicMock()
        mock_router.plan.return_value = "hypothesis"
        mock_router.generate.return_value = "generated"
        mock_router.summarize.return_value = "summary"
        graph._router = mock_router

        mock_chroma = MagicMock()
        mock_chroma.retrieve.return_value = MagicMock(
            k_returned=0, documents=[], metadatas=[]
        )
        mock_chroma.store_episode.return_value = None
        mock_chroma.serialize_handoff_context.return_value = None
        graph._chroma_mem = mock_chroma

        mock_rl = MagicMock()
        mock_rl.update.side_effect = Exception("No chroma in test")
        graph._rl_chroma = mock_rl

        result = graph.run_pipeline("test-domain")
        assert isinstance(result, EMMHTResult)
        assert result.domain == "test-domain"
        assert result.run_id.startswith("emmht-")
        assert result.elapsed_s >= 0

    def test_pipeline_handles_failure(self, graph, tmp_env):
        """Pipeline returns failure result when router throws."""
        mock_router = MagicMock()
        mock_router.plan.side_effect = RuntimeError("model offline")
        graph._router = mock_router

        mock_chroma = MagicMock()
        mock_chroma.retrieve.return_value = MagicMock(
            k_returned=0, documents=[], metadatas=[]
        )
        graph._chroma_mem = mock_chroma

        mock_rl = MagicMock()
        mock_rl.update.side_effect = Exception("No chroma")
        graph._rl_chroma = mock_rl

        result = graph.run_pipeline("fail-domain")
        assert isinstance(result, EMMHTResult)
        # Pipeline still completes (error is captured in stage results,
        # but rl_feedback runs)
        assert result.elapsed_s >= 0
