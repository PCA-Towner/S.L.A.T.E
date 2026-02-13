#!/usr/bin/env python3
# Modified: 2026-02-12T08:15:00Z | Author: COPILOT | Change: Complete rewrite — mock all HTTP calls, test actual return format
# NOTE: All AIs modifying this file must add a dated comment.
"""Tests for slate/benchmark_subagent.py — 3-pattern subagent pipeline benchmark."""

import json
from unittest.mock import patch, MagicMock

import pytest

from slate.benchmark_subagent import call_ollama, TASKS


# ═══════════════════════════════════════════════════════════════════════════
# §1 — call_ollama (HTTP mocked)
# ═══════════════════════════════════════════════════════════════════════════

class TestCallOllama:
    def _mock_urlopen(self, response_text="OK", eval_count=10, eval_duration=1_000_000_000):
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({
            "response": response_text,
            "eval_count": eval_count,
            "eval_duration": eval_duration,
        }).encode("utf-8")
        return mock_resp

    @patch("urllib.request.urlopen")
    def test_success_returns_ok(self, mock_urlopen):
        mock_urlopen.return_value = self._mock_urlopen("Hello world", 5, 500_000_000)
        result = call_ollama("test prompt")
        assert result["ok"] is True
        assert result["content"] == "Hello world"
        assert result["source"] == "ollama"
        assert result["tokens"] == 5
        assert result["tok_per_sec"] == 10.0
        assert result["char_count"] == 11

    @patch("urllib.request.urlopen")
    def test_error_returns_not_ok(self, mock_urlopen):
        mock_urlopen.side_effect = ConnectionRefusedError("refused")
        result = call_ollama("test prompt")
        assert result["ok"] is False
        assert "refused" in result["error"]
        assert result["content"] == ""
        assert result["char_count"] == 0

    @patch("urllib.request.urlopen")
    def test_custom_model(self, mock_urlopen):
        mock_urlopen.return_value = self._mock_urlopen("code")
        result = call_ollama("prompt", model="slate-coder:latest")
        assert result["model"] == "slate-coder:latest"

    @patch("urllib.request.urlopen")
    def test_none_prompt_does_not_crash(self, mock_urlopen):
        """call_ollama handles None gracefully (no TypeError)."""
        mock_urlopen.return_value = self._mock_urlopen("")
        result = call_ollama(None)
        assert isinstance(result, dict)


# ═══════════════════════════════════════════════════════════════════════════
# §2 — call_gemini (import mocked to avoid Gemini dependency)
# ═══════════════════════════════════════════════════════════════════════════

class TestCallGemini:
    @patch("slate.slate_gemini.get_gemini_client")
    def test_daily_limit_exhausted(self, mock_get_client):
        from slate.benchmark_subagent import call_gemini
        mock_client = MagicMock()
        mock_client.seconds_until_capacity.return_value = -1
        mock_get_client.return_value = mock_client
        result = call_gemini("test")
        assert result["ok"] is False
        assert "Daily limit exhausted" in result["error"]

    @patch("slate.slate_gemini.get_gemini_client")
    def test_success_returns_content(self, mock_get_client):
        from slate.benchmark_subagent import call_gemini
        mock_resp = MagicMock()
        mock_resp.ok = True
        mock_resp.content = "Generated code here"
        mock_resp.usage = {"total_tokens": 42}
        mock_resp.error = None
        mock_client = MagicMock()
        mock_client.seconds_until_capacity.return_value = 0
        mock_client.chat.return_value = mock_resp
        mock_get_client.return_value = mock_client
        result = call_gemini("write code")
        assert result["ok"] is True
        assert result["content"] == "Generated code here"
        assert result["tokens"] == 42
        assert result["source"] == "gemini"


# ═══════════════════════════════════════════════════════════════════════════
# §3 — TASKS definition
# ═══════════════════════════════════════════════════════════════════════════

class TestTaskDefinitions:
    def test_has_3_tasks(self):
        assert len(TASKS) == 3

    def test_all_tasks_have_required_fields(self):
        for task in TASKS:
            assert "id" in task
            assert "name" in task
            assert "prompt" in task
            assert "system" in task

    def test_task_ids_unique(self):
        ids = [t["id"] for t in TASKS]
        assert len(ids) == len(set(ids))


# ═══════════════════════════════════════════════════════════════════════════
# §4 — Pattern A (Ollama subagent pattern)
# ═══════════════════════════════════════════════════════════════════════════

class TestPatternA:
    @patch("slate.benchmark_subagent.call_ollama")
    def test_pattern_a_returns_structure(self, mock_ollama):
        from slate.benchmark_subagent import pattern_a
        mock_ollama.return_value = {
            "ok": True, "content": "def hello():\n    print('hi')",
            "model": "slate-fast:latest", "latency_ms": 100,
            "tokens": 20, "tok_per_sec": 200,
        }
        result = pattern_a(TASKS[0])
        assert result["pattern"] == "A"
        assert result["ok"] is True
        assert result["total_ms"] >= 0
        assert len(result["steps"]) == 2
        assert result["char_count"] > 0

    @patch("slate.benchmark_subagent.call_ollama")
    def test_pattern_a_quality_score(self, mock_ollama):
        from slate.benchmark_subagent import pattern_a
        mock_ollama.return_value = {
            "ok": True, "content": "class RateLimiter:\n    def __init__(self):\n        pass",
            "model": "slate-fast:latest", "latency_ms": 50,
            "tokens": 15, "tok_per_sec": 300,
        }
        result = pattern_a(TASKS[0])  # code_gen task
        assert result["quality_score"] > 0  # Has code keywords