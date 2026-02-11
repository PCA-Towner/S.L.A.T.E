#!/usr/bin/env python3
"""
Tests for SLATE Discord Agent Bridge and AI Router modules.

Tests validate agent registry, FORGE.md parsing, AI routing classification,
and model selection WITHOUT requiring a live Discord connection or Ollama.
"""
# Modified: 2026-02-10T05:30:00Z | Author: COPILOT | Change: Create test suite for discord_agents.py and discord_ai_router.py

import json
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

WORKSPACE_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from slate.discord_agents import AgentBridge, get_agent_bridge, AGENT_REGISTRY
from slate.discord_ai_router import (
    DiscordAIRouter,
    get_ai_router,
    AIResponse,
    MODEL_ROUTES,
)


# ── Agent Registry ────────────────────────────────────────────────────

class TestAgentRegistry:
    """Verify agent registry structure and data."""

    def test_registry_has_agents(self):
        assert len(AGENT_REGISTRY) >= 6

    def test_all_agents_have_required_fields(self):
        required_fields = {"role", "emoji", "patterns", "gpu", "model", "description"}
        for name, info in AGENT_REGISTRY.items():
            for field in required_fields:
                assert field in info, f"Agent {name} missing field: {field}"

    def test_alpha_is_coding(self):
        assert AGENT_REGISTRY["ALPHA"]["role"] == "Coding Agent"
        assert AGENT_REGISTRY["ALPHA"]["gpu"] is True

    def test_gamma_is_planning_no_gpu(self):
        assert AGENT_REGISTRY["GAMMA"]["role"] == "Planning Agent"
        assert AGENT_REGISTRY["GAMMA"]["gpu"] is False

    def test_antigravity_exists(self):
        assert "ANTIGRAVITY" in AGENT_REGISTRY
        assert "architect" in AGENT_REGISTRY["ANTIGRAVITY"]["patterns"]

    def test_claudecode_exists(self):
        assert "CLAUDECODE" in AGENT_REGISTRY
        assert "inference" in AGENT_REGISTRY["CLAUDECODE"]["patterns"]


# ── Agent Bridge ──────────────────────────────────────────────────────

class TestAgentBridge:
    """Test AgentBridge functionality."""

    def test_bridge_creates(self):
        bridge = AgentBridge()
        assert bridge is not None

    def test_get_agent_registry(self):
        bridge = AgentBridge()
        registry = bridge.get_agent_registry()
        assert isinstance(registry, list)
        names = [a["name"] for a in registry]
        assert "ALPHA" in names

    def test_get_agent_info_known(self):
        bridge = AgentBridge()
        info = bridge.get_agent_info("ALPHA")
        assert info is not None
        assert info["name"] == "ALPHA"
        assert info["role"] == "Coding Agent"

    def test_get_agent_info_unknown(self):
        bridge = AgentBridge()
        info = bridge.get_agent_info("NONEXISTENT")
        assert info is None

    def test_classify_task_code(self):
        bridge = AgentBridge()
        result = bridge.classify_task("implement a new feature")
        assert result["agent"] == "ALPHA"

    def test_classify_task_test(self):
        bridge = AgentBridge()
        result = bridge.classify_task("test the authentication flow")
        assert result["agent"] == "BETA"

    def test_classify_task_planning(self):
        bridge = AgentBridge()
        result = bridge.classify_task("analyze the architecture")
        assert result["agent"] == "GAMMA"

    def test_classify_task_fallback(self):
        bridge = AgentBridge()
        result = bridge.classify_task("do something random")
        # Should fall back to a reasonable default
        assert "agent" in result

    def test_get_team_status(self):
        bridge = AgentBridge()
        status = bridge.get_team_status()
        assert "total_agents" in status
        assert "active_agents" in status
        assert status["total_agents"] >= 6


# ── FORGE.md Parsing ──────────────────────────────────────────────────

class TestForgeParsing:
    """Test FORGE.md entry parsing and filtering."""

    def test_forge_entries_returns_list(self, tmp_path):
        forge_file = tmp_path / "FORGE.md"
        forge_file.write_text(
            "# FORGE\n\n"
            "### [COPILOT] 2026-02-10T05:00:00Z | TASK: Test entry\n"
            "### [ANTIGRAVITY] 2026-02-10T04:00:00Z | REFACTOR: Something\n",
            encoding="utf-8",
        )
        bridge = AgentBridge()
        with patch.object(bridge, "_forge_path", forge_file):
            entries = bridge.get_forge_entries(limit=5)
            assert isinstance(entries, list)

    def test_forge_entries_limit(self, tmp_path):
        forge_file = tmp_path / "FORGE.md"
        forge_file.write_text(
            "### [COPILOT] 2026-02-10T05:00:00Z | TASK: Copilot work\n"
            "### [ANTIGRAVITY] 2026-02-10T04:00:00Z | REFACTOR: Gemini work\n"
            "### [COPILOT] 2026-02-10T03:00:00Z | TASK: More copilot work\n",
            encoding="utf-8",
        )
        bridge = AgentBridge()
        with patch.object(bridge, "_forge_path", forge_file):
            entries = bridge.get_forge_entries(limit=2)
            assert len(entries) == 2

    def test_forge_entry_sanitization(self):
        bridge = AgentBridge()
        # Test that IPs and paths are sanitized
        entry = "Connected to 127.0.0.1:8080 at E:\\11132025\\slate\\test.py"
        result = bridge._sanitize_forge_entry(entry)
        assert "127.0.0.1" not in result
        assert "E:\\" not in result

    def test_forge_empty_file(self, tmp_path):
        forge_file = tmp_path / "FORGE.md"
        forge_file.write_text("# FORGE\n\n", encoding="utf-8")
        bridge = AgentBridge()
        with patch.object(bridge, "_forge_path", forge_file):
            entries = bridge.get_forge_entries(limit=5)
            assert entries == []

    def test_forge_file_missing(self, tmp_path):
        bridge = AgentBridge()
        with patch.object(bridge, "_forge_path", tmp_path / "nonexistent.md"):
            entries = bridge.get_forge_entries(limit=5)
            assert entries == []


# ── AI Router ─────────────────────────────────────────────────────────

class TestAIRouter:
    """Test AI routing classification and model selection."""

    def test_router_creates(self):
        router = DiscordAIRouter()
        assert router is not None

    def test_classify_code_question(self):
        # Modified: 2026-02-11T02:30:00-05:00 | Author: Gemini (Antigravity)
        # Short questions with ? now route to 'quick', need longer prompts for code route
        router = DiscordAIRouter()
        route = router.classify_question("I need to implement a Python class with inheritance and also write a decorator for caching")
        assert route == "code"

    def test_classify_planning_question(self):
        router = DiscordAIRouter()
        route = router.classify_question("Help me plan the architecture and design the deployment strategy for the microservice migration project")
        assert route == "planning"

    def test_classify_general_question(self):
        router = DiscordAIRouter()
        route = router.classify_question("Tell me about SLATE")
        assert route == "general"

    def test_classify_short_question_routes_quick(self):
        # Short questions with ? go to 'quick' (Phi-4-mini route)
        router = DiscordAIRouter()
        route = router.classify_question("How do I get started?")
        assert route == "quick"

    def test_model_routes_defined(self):
        assert "code" in MODEL_ROUTES
        assert "planning" in MODEL_ROUTES
        assert "general" in MODEL_ROUTES
        assert "support" in MODEL_ROUTES

    def test_model_route_has_model_name(self):
        for route, config in MODEL_ROUTES.items():
            assert "model" in config
            # Some routes use phi4/phi4-mini, not just slate-* models
            assert len(config["model"]) > 0

    def test_code_route_uses_slate_coder(self):
        assert MODEL_ROUTES["code"]["model"] == "slate-coder"

    def test_general_route_uses_slate_fast(self):
        assert MODEL_ROUTES["general"]["model"] == "slate-fast"

    def test_planning_route_uses_slate_planner(self):
        assert MODEL_ROUTES["planning"]["model"] == "slate-planner"


# ── AI Response ───────────────────────────────────────────────────────

class TestAIResponse:
    """Test AIResponse data class."""

    def test_successful_response(self):
        resp = AIResponse(
            text="Hello world",
            model="slate-fast",
            route="general",
            tokens_in=10,
            tokens_out=5,
            latency_ms=150.0,
            success=True,
        )
        assert resp.success
        assert resp.emoji == "⚡"
        assert resp.error is None

    def test_failed_response(self):
        resp = AIResponse(
            text="",
            model="slate-coder",
            route="code",
            tokens_in=0,
            tokens_out=0,
            latency_ms=100.0,
            success=False,
            error="Connection timeout",
        )
        assert not resp.success
        assert resp.error == "Connection timeout"

    def test_emoji_matches_route(self):
        for route, config in MODEL_ROUTES.items():
            resp = AIResponse(
                text="test", model=config["model"], route=route,
                tokens_in=1, tokens_out=1, latency_ms=1.0, success=True,
            )
            assert resp.emoji == config["emoji"]


# ── Router Stats ──────────────────────────────────────────────────────

class TestRouterStats:
    """Test AI router statistics tracking."""

    def test_initial_stats_zero(self):
        router = DiscordAIRouter()
        stats = router.get_stats()
        assert stats["total_requests"] == 0
        assert stats["successful"] == 0
        assert stats["failed"] == 0

    def test_get_model_info(self):
        router = DiscordAIRouter()
        models = router.get_model_info()
        assert len(models) == len(MODEL_ROUTES)
        for model in models:
            assert "route" in model
            assert "model" in model
            assert "emoji" in model


# ── Singleton ─────────────────────────────────────────────────────────

class TestSingletons:
    """Test singleton patterns."""

    def test_agent_bridge_singleton(self):
        # Reset singleton for test
        import slate.discord_agents as agents_mod
        agents_mod._agent_bridge = None
        b1 = get_agent_bridge()
        b2 = get_agent_bridge()
        assert b1 is b2

    def test_ai_router_singleton(self):
        import slate.discord_ai_router as router_mod
        router_mod._ai_router = None
        r1 = get_ai_router()
        r2 = get_ai_router()
        assert r1 is r2
