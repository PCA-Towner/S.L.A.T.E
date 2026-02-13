#!/usr/bin/env python3
# Modified: 2026-02-12T08:40:00Z | Author: COPILOT | Change: Complete rewrite — mock all HTTP calls, test actual return format
# NOTE: All AIs modifying this file must add a dated comment.
"""Tests for slate/benchmark_gemini.py — Gemini vs Ollama benchmark suite."""

import json
from unittest.mock import patch, MagicMock

import pytest

from slate.benchmark_gemini import call_ollama, BENCHMARKS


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
        mock_urlopen.return_value = self._mock_urlopen("code", 15, 1_500_000_000)
        result = call_ollama("write code")
        assert result["ok"] is True
        assert result["content"] == "code"
        assert result["source"] == "ollama"
        assert result["tokens"] == 15
        assert result["tok_per_sec"] == 10.0

    @patch("urllib.request.urlopen")
    def test_connection_error(self, mock_urlopen):
        mock_urlopen.side_effect = ConnectionRefusedError("refused")
        result = call_ollama("test")
        assert result["ok"] is False
        assert "refused" in result["error"]
        assert result["content"] == ""

    @patch("urllib.request.urlopen")
    def test_custom_model(self, mock_urlopen):
        mock_urlopen.return_value = self._mock_urlopen("hi")
        result = call_ollama("hello", model="slate-coder:latest")
        assert result["model"] == "slate-coder:latest"

    @patch("urllib.request.urlopen")
    def test_timeout_error(self, mock_urlopen):
        from urllib.error import URLError
        mock_urlopen.side_effect = URLError("timed out")
        result = call_ollama("test", timeout=1)
        assert result["ok"] is False
        assert result["source"] == "ollama"


# ═══════════════════════════════════════════════════════════════════════════
# §2 — call_gemini (mocked via slate.slate_gemini)
# ═══════════════════════════════════════════════════════════════════════════

class TestCallGemini:
    @patch("slate.slate_gemini.get_gemini_client")
    def test_daily_limit_exhausted(self, mock_get_client):
        from slate.benchmark_gemini import call_gemini
        mock_client = MagicMock()
        mock_client.seconds_until_capacity.return_value = -1
        mock_get_client.return_value = mock_client
        result = call_gemini("classify this", model_name="gemini-2.5-flash-lite")
        assert result["ok"] is False
        assert "Daily limit exhausted" in result["error"]

    @patch("slate.slate_gemini.get_gemini_client")
    def test_success(self, mock_get_client):
        from slate.benchmark_gemini import call_gemini
        mock_resp = MagicMock()
        mock_resp.ok = True
        mock_resp.content = "code"
        mock_resp.model = "gemini-2.5-flash-lite"
        mock_resp.usage = {"candidates_token_count": 5}
        mock_resp.error = None
        mock_client = MagicMock()
        mock_client.seconds_until_capacity.return_value = 0
        mock_client.chat.return_value = mock_resp
        mock_get_client.return_value = mock_client
        result = call_gemini("classify this", model_name="gemini-2.5-flash-lite")
        assert result["ok"] is True
        assert result["content"] == "code"
        assert result["source"] == "gemini"
        assert result["tokens"] == 5

    @patch("slate.slate_gemini.get_gemini_client")
    def test_no_model_name(self, mock_get_client):
        """call_gemini without model_name skips rate limit check."""
        from slate.benchmark_gemini import call_gemini
        mock_resp = MagicMock()
        mock_resp.ok = True
        mock_resp.content = "9 sheep"
        mock_resp.model = "gemini-2.5-flash"
        mock_resp.usage = {"candidates_token_count": 10}
        mock_resp.error = None
        mock_client = MagicMock()
        mock_client.chat.return_value = mock_resp
        mock_get_client.return_value = mock_client
        result = call_gemini("how many sheep?")
        assert result["ok"] is True
        # seconds_until_capacity should NOT have been called
        mock_client.seconds_until_capacity.assert_not_called()


# ═══════════════════════════════════════════════════════════════════════════
# §3 — BENCHMARKS definition
# ═══════════════════════════════════════════════════════════════════════════

class TestBenchmarks:
    def test_has_4_benchmarks(self):
        assert len(BENCHMARKS) == 4

    def test_all_have_required_fields(self):
        for b in BENCHMARKS:
            assert "id" in b
            assert "name" in b
            assert "prompt" in b
            assert "expect_short" in b

    def test_benchmark_ids_unique(self):
        ids = [b["id"] for b in BENCHMARKS]
        assert len(ids) == len(set(ids))

    def test_known_ids(self):
        ids = {b["id"] for b in BENCHMARKS}
        assert ids == {"classify", "code", "reason", "summarize"}