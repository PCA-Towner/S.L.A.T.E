#!/usr/bin/env python3
# Modified: 2026-02-12T08:30:00Z | Author: COPILOT | Change: Complete rewrite — fix dead import, mock all HTTP calls
# NOTE: All AIs modifying this file must add a dated comment.
"""Tests for slate/benchmark_orchestration_proof.py — 5-pattern orchestration proof."""

import json
from unittest.mock import patch, MagicMock

import pytest

from slate.benchmark_orchestration_proof import call_ollama, log_step, RESULTS


# ═══════════════════════════════════════════════════════════════════════════
# §1 — call_ollama (HTTP mocked)
# ═══════════════════════════════════════════════════════════════════════════

class TestCallOllama:
    def _mock_urlopen(self, text="OK", eval_count=10, eval_duration=1_000_000_000):
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({
            "response": text,
            "eval_count": eval_count,
            "eval_duration": eval_duration,
        }).encode("utf-8")
        return mock_resp

    @patch("urllib.request.urlopen")
    def test_success(self, mock_urlopen):
        mock_urlopen.return_value = self._mock_urlopen("class LRU:\n    pass", 20, 2_000_000_000)
        result = call_ollama("Write code")
        assert result["ok"] is True
        assert result["content"] == "class LRU:\n    pass"
        assert result["tokens"] == 20
        assert result["tok_per_sec"] == 10.0

    @patch("urllib.request.urlopen")
    def test_error(self, mock_urlopen):
        mock_urlopen.side_effect = ConnectionRefusedError("refused")
        result = call_ollama("test")
        assert result["ok"] is False
        assert "refused" in result["error"]
        assert result["content"] == ""

    @patch("urllib.request.urlopen")
    def test_custom_model(self, mock_urlopen):
        mock_urlopen.return_value = self._mock_urlopen("hello")
        result = call_ollama("p", model="slate-coder:latest")
        assert result["model"] == "slate-coder:latest"

    @patch("urllib.request.urlopen")
    def test_empty_response(self, mock_urlopen):
        mock_urlopen.return_value = self._mock_urlopen("", 0, 1)
        result = call_ollama("test")
        assert result["ok"] is True
        assert result["content"] == ""
        assert result["tokens"] == 0


# ═══════════════════════════════════════════════════════════════════════════
# §2 — call_gemini (mocked via slate.slate_gemini)
# ═══════════════════════════════════════════════════════════════════════════

class TestCallGemini:
    @patch("slate.slate_gemini.get_gemini_client")
    def test_daily_limit_exhausted(self, mock_get_client):
        from slate.benchmark_orchestration_proof import call_gemini
        mock_client = MagicMock()
        mock_client.seconds_until_capacity.return_value = -1
        mock_get_client.return_value = mock_client
        result = call_gemini("plan a cache")
        assert result["ok"] is False
        assert "Daily limit exhausted" in result["error"]

    @patch("slate.slate_gemini.get_gemini_client")
    def test_success(self, mock_get_client):
        from slate.benchmark_orchestration_proof import call_gemini
        mock_resp = MagicMock()
        mock_resp.ok = True
        mock_resp.content = "1. Use dict\n2. Add capacity"
        mock_resp.usage = {"total_tokens": 30}
        mock_resp.error = None
        mock_client = MagicMock()
        mock_client.seconds_until_capacity.return_value = 0
        mock_client.chat.return_value = mock_resp
        mock_get_client.return_value = mock_client
        result = call_gemini("design a cache")
        assert result["ok"] is True
        assert "dict" in result["content"]
        assert result["tokens"] == 30
        assert result["model"] == "gemini-2.5-flash-lite"


# ═══════════════════════════════════════════════════════════════════════════
# §3 — log_step (output formatting)
# ═══════════════════════════════════════════════════════════════════════════

class TestLogStep:
    def test_log_step_ok(self, capsys):
        log_step(1, "Gemini PLANS", {"ok": True, "content": "Use a dict", "latency_ms": 42, "model": "gemini"})
        out = capsys.readouterr().out
        assert "✅" in out
        assert "Step 1" in out
        assert "Gemini PLANS" in out
        assert "42" in out

    def test_log_step_failure(self, capsys):
        log_step(2, "Ollama DRAFTS", {"ok": False, "content": "", "latency_ms": 10, "model": "ollama"})
        out = capsys.readouterr().out
        assert "❌" in out
        assert "Step 2" in out

    def test_log_step_with_detail(self, capsys):
        log_step(3, "Fix", {"ok": True, "content": "fixed", "latency_ms": 5, "model": "m"}, detail="applied patch")
        out = capsys.readouterr().out
        assert "applied patch" in out


# ═══════════════════════════════════════════════════════════════════════════
# §4 — Pattern 1 (Gemini plans → Ollama implements)
# ═══════════════════════════════════════════════════════════════════════════

class TestPattern1:
    @patch("slate.benchmark_orchestration_proof.call_ollama")
    @patch("slate.benchmark_orchestration_proof.call_gemini")
    def test_pattern_1_success(self, mock_gemini, mock_ollama):
        from slate.benchmark_orchestration_proof import pattern_1
        mock_gemini.return_value = {
            "ok": True, "content": "1. Use OrderedDict\n2. Add get/put methods",
            "latency_ms": 100, "model": "gemini-2.5-flash-lite",
        }
        mock_ollama.return_value = {
            "ok": True, "content": "class LRUCache:\n    def __init__(self):\n        pass",
            "latency_ms": 200, "model": "slate-fast:latest",
        }
        result = pattern_1()
        assert result["pattern"] == "P1"
        assert result["ok"] is True
        assert result["has_code"] is True
        assert len(result["steps"]) == 2

    @patch("slate.benchmark_orchestration_proof.call_gemini")
    def test_pattern_1_gemini_fails(self, mock_gemini):
        from slate.benchmark_orchestration_proof import pattern_1
        mock_gemini.return_value = {
            "ok": False, "content": "", "latency_ms": 0,
            "model": "gemini", "error": "rate limit",
        }
        result = pattern_1()
        assert result["ok"] is False


# ═══════════════════════════════════════════════════════════════════════════
# §5 — RESULTS list
# ═══════════════════════════════════════════════════════════════════════════

class TestResults:
    def test_results_is_list(self):
        assert isinstance(RESULTS, list)