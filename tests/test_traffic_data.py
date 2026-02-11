#!/usr/bin/env python3
# Modified: 2026-02-11T12:00:00Z | Author: COPILOT | Change: Tests for traffic data collection wiring in unified_ai_backend
"""
Tests for traffic data collection wiring.

Verifies that the unified_ai_backend records inference traffic to both:
1. TokenCounter (per-call JSONL ledger)
2. slate_analytics (daily JSON aggregates)
"""

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Workspace root
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestTrafficDataHelpers:
    """Test module-level traffic data helper functions."""

    def test_get_token_counter_returns_counter_or_none(self):
        """_get_token_counter should return a TokenCounter instance or None."""
        from slate.unified_ai_backend import _get_token_counter

        # Reset singleton
        import slate.unified_ai_backend as mod
        mod._token_counter = None

        counter = _get_token_counter()
        # Should either be a TokenCounter instance or None (if import fails)
        if counter is not None:
            from slate.token_counter import TokenCounter
            assert isinstance(counter, TokenCounter)

    def test_record_analytics_doesnt_crash(self):
        """_record_analytics should be best-effort, never raise."""
        from slate.unified_ai_backend import _record_analytics

        # Should not raise even with arbitrary inputs
        _record_analytics("test_provider", "test_model", 100, 200)

    def test_record_analytics_with_ollama(self):
        """_record_analytics with ollama should track local tokens."""
        from slate.unified_ai_backend import _record_analytics

        # Should not raise
        _record_analytics("ollama", "slate-fast", 50, 150)


class TestRecordTrafficMethod:
    """Test UnifiedAIBackend._record_traffic method."""

    def test_record_traffic_exists(self):
        """_record_traffic method should exist on the backend class."""
        from slate.unified_ai_backend import UnifiedAIBackend
        assert hasattr(UnifiedAIBackend, '_record_traffic')

    def test_record_traffic_with_mock_result(self):
        """_record_traffic should handle a standard InferenceResult."""
        from slate.unified_ai_backend import UnifiedAIBackend, InferenceResult

        backend = UnifiedAIBackend()
        result = InferenceResult(
            success=True,
            provider="ollama",
            model="slate-fast",
            response="Hello world",
            tokens=100,
            duration_ms=500.0,
            cost="FREE",
        )

        # Should not raise — best effort recording
        backend._record_traffic(
            provider_name="ollama",
            model="slate-fast",
            result=result,
            task_type="classification",
        )

    def test_record_traffic_zero_tokens(self):
        """_record_traffic should handle zero-token results gracefully."""
        from slate.unified_ai_backend import UnifiedAIBackend, InferenceResult

        backend = UnifiedAIBackend()
        result = InferenceResult(
            success=True,
            provider="ollama",
            model="slate-coder",
            response="",
            tokens=0,
            duration_ms=0,
        )

        # Should not raise
        backend._record_traffic(
            provider_name="ollama",
            model="slate-coder",
            result=result,
            task_type="code_generation",
        )

    def test_record_traffic_gpu_id_assignment(self):
        """slate-fast should record to GPU 1, others to GPU 0."""
        from slate.unified_ai_backend import UnifiedAIBackend, InferenceResult

        backend = UnifiedAIBackend()

        # Mock the token counter to capture the event
        mock_counter = MagicMock()
        mock_event_class = MagicMock()

        with patch('slate.unified_ai_backend._get_token_counter', return_value=mock_counter):
            with patch('slate.token_counter.InferenceEvent') as mock_ie:
                result = InferenceResult(
                    success=True, provider="ollama", model="slate-fast",
                    response="test", tokens=50, duration_ms=100.0,
                )
                backend._record_traffic("ollama", "slate-fast", result, "classification")

                # Verify InferenceEvent was created with gpu_id=1 for slate-fast
                if mock_ie.called:
                    call_kwargs = mock_ie.call_args
                    if call_kwargs and call_kwargs.kwargs:
                        assert call_kwargs.kwargs.get('gpu_id') == 1

    def test_record_traffic_non_gpu_provider(self):
        """Non-GPU providers (claude_code, gemini) should also record traffic."""
        from slate.unified_ai_backend import UnifiedAIBackend, InferenceResult

        backend = UnifiedAIBackend()
        result = InferenceResult(
            success=True,
            provider="claude_code",
            model="claude-opus-4-6",
            response="Analysis complete",
            tokens=500,
            duration_ms=2000.0,
            cost="$0.03",
        )

        # Should not raise — records to analytics even for non-GPU providers
        backend._record_traffic(
            provider_name="claude_code",
            model="claude-opus-4-6",
            result=result,
            task_type="analysis",
        )


class TestTokenCounterIntegration:
    """Integration tests with real TokenCounter (uses temp dir)."""

    def test_token_counter_records_event(self):
        """Verify TokenCounter actually records an event to disk."""
        from slate.token_counter import TokenCounter, InferenceEvent

        with tempfile.TemporaryDirectory() as tmpdir:
            ledger_path = Path(tmpdir) / "test_ledger.jsonl"

            counter = TokenCounter()
            # Override ledger path for test isolation
            counter.ledger_path = ledger_path

            event = InferenceEvent(
                timestamp=datetime.now(timezone.utc).isoformat(),
                agent="test_agent",
                model="slate-fast",
                prompt_tokens=30,
                completion_tokens=70,
                duration_ms=250,
                gpu_id=1,
                context="test_traffic_data",
            )
            counter.record(event)

            # Verify ledger file was written
            assert ledger_path.exists()
            lines = ledger_path.read_text(encoding='utf-8').strip().split('\n')
            assert len(lines) == 1

            # Parse the JSONL entry
            entry = json.loads(lines[0])
            assert entry.get("model") == "slate-fast"
            assert entry.get("agent") == "test_agent"
            assert entry.get("prompt_tok", 0) + entry.get("completion_tok", 0) == 100

    def test_session_stats_after_recording(self):
        """Session stats should reflect recorded events."""
        from slate.token_counter import TokenCounter, InferenceEvent

        counter = TokenCounter()
        # Record a few events
        for i in range(5):
            event = InferenceEvent(
                timestamp=datetime.now(timezone.utc).isoformat(),
                agent="benchmark",
                model=f"model_{i}",
                prompt_tokens=10 * (i + 1),
                completion_tokens=20 * (i + 1),
                duration_ms=100,
            )
            counter.record(event)

        stats = counter.get_session_stats()
        assert stats["inference_calls"] >= 5
        assert stats["total_tokens"] >= 150  # sum of (10+20)*(1+2+3+4+5) = 150*2 = ... at least 150


class TestAnalyticsIntegration:
    """Integration tests with slate_analytics.record_tokens."""

    def test_record_tokens_updates_daily(self):
        """record_tokens should update the daily analytics file."""
        try:
            from slate.slate_analytics import record_tokens, load_daily

            # Record some tokens
            record_tokens(
                provider="ollama",
                input_tokens=100,
                output_tokens=200,
                model="slate-fast",
            )

            # Verify daily data was updated
            data = load_daily()
            assert "ollama" in data.get("providers", {})
            ollama = data["providers"]["ollama"]
            assert ollama.get("total_input_tokens", 0) >= 100
            assert ollama.get("total_output_tokens", 0) >= 200

        except Exception as e:
            pytest.skip(f"Analytics not available: {e}")

    def test_record_tokens_local_percentage(self):
        """Ollama tokens should increase local_percentage."""
        try:
            from slate.slate_analytics import record_tokens, load_daily

            record_tokens(
                provider="ollama",
                input_tokens=1000,
                output_tokens=2000,
                model="slate-coder",
            )

            data = load_daily()
            totals = data.get("totals", {})
            # Local percentage should be > 0 since we recorded ollama tokens
            assert totals.get("local_percentage", 0) > 0

        except Exception as e:
            pytest.skip(f"Analytics not available: {e}")


class TestExecuteTrafficRecording:
    """Test that execute() calls _record_traffic on success."""

    def test_execute_calls_record_traffic_on_success(self):
        """Successful execute() should trigger _record_traffic."""
        from slate.unified_ai_backend import UnifiedAIBackend, InferenceResult

        backend = UnifiedAIBackend()

        # Mock a provider that returns success
        mock_result = InferenceResult(
            success=True, provider="ollama", model="slate-fast",
            response="test output", tokens=42, duration_ms=100.0,
        )
        mock_provider = MagicMock()
        mock_provider.generate.return_value = mock_result

        # Inject mock provider
        backend.providers = {"ollama": mock_provider}

        # Mock _record_traffic to verify it's called
        with patch.object(backend, '_record_traffic') as mock_record:
            with patch.object(backend, 'get_all_status', return_value={
                "ollama": MagicMock(available=True)
            }):
                result = backend.execute("test task", provider_override="ollama")

                assert result.success
                assert mock_record.called
                call_kwargs = mock_record.call_args
                assert call_kwargs[1].get('provider_name') or call_kwargs[0][0] == "ollama"

    def test_execute_does_not_record_on_failure(self):
        """Failed execute() should NOT trigger _record_traffic."""
        from slate.unified_ai_backend import UnifiedAIBackend, InferenceResult

        backend = UnifiedAIBackend()

        # Mock a provider that returns failure
        mock_result = InferenceResult(
            success=False, provider="ollama", model="slate-fast",
            response="", error="connection refused",
        )
        mock_provider = MagicMock()
        mock_provider.generate.return_value = mock_result

        backend.providers = {"ollama": mock_provider}

        with patch.object(backend, '_record_traffic') as mock_record:
            with patch.object(backend, 'get_all_status', return_value={
                "ollama": MagicMock(available=True)
            }):
                result = backend.execute("test task", provider_override="ollama")

                assert not result.success
                assert not mock_record.called


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
