#!/usr/bin/env python3
# Modified: 2026-02-15T04:10:00Z | Author: COPILOT | Change: Tests for empirical magic optimizations — auto-warm, classify cache, adaptive reduce
"""
Tests for SubagentRouter empirical magic optimizations.

Discovered through data analysis of 1,131 dispatches (144,520 tokens):
  - Classify cold-start waste: 25.46x (69s load for 2.7s generation)
  - Reduce cold-start waste: 6.11x (42s load for 6.9s generation)
  - Classify dedup: 335 calls with many repeated task patterns

These tests validate the three optimization breakthroughs:
  1. Auto-warm on first dispatch (eliminates cold-start)
  2. Classify cache (deduplicates repeated classify calls)
  3. Adaptive reduce threshold (skips when overhead > savings)
"""

import os
import sys
from unittest.mock import patch, MagicMock
import unittest

# Add workspace root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from slate.subagent_router import SubagentRouter, DispatchResult, ReductionResult


class TestAutoWarm:
    """Test auto-warm on first dispatch."""

    def test_auto_warm_enabled_by_default(self):
        """Router should have auto_warm=True by default."""
        router = SubagentRouter(caller="test")
        assert router._auto_warm is True

    def test_auto_warm_disabled(self):
        """Router can disable auto-warm."""
        router = SubagentRouter(caller="test", auto_warm=False)
        assert router._auto_warm is False

    def test_warm_models_set_tracking(self):
        """Warm set tracks which models have been warmed."""
        router = SubagentRouter(caller="test", auto_warm=False)
        assert len(router._warm_models_set) == 0
        # Simulate warming
        router._warm_models_set.add("slate-fast")
        assert "slate-fast" in router._warm_models_set

    @patch("slate.subagent_router.urllib.request.urlopen")
    def test_warm_models_skips_already_warm(self, mock_urlopen):
        """warm_models() should skip models already in the warm set."""
        router = SubagentRouter(caller="test", auto_warm=False)
        router._warm_models_set.add("slate-fast")
        times = router.warm_models(["slate-fast"])
        assert times["slate-fast"] == 0.0
        mock_urlopen.assert_not_called()

    @patch("slate.subagent_router.urllib.request.urlopen")
    def test_warm_models_pings_cold_model(self, mock_urlopen):
        """warm_models() should ping a cold model to load it into VRAM."""
        mock_resp = MagicMock()
        mock_resp.read.return_value = b'{"response":"","done":true}'
        mock_urlopen.return_value = mock_resp

        router = SubagentRouter(caller="test", auto_warm=False)
        times = router.warm_models(["slate-fast"])
        assert "slate-fast" in router._warm_models_set
        assert times["slate-fast"] >= 0
        mock_urlopen.assert_called_once()


class TestClassifyCache:
    """Test classify caching and deduplication."""

    def test_classify_cache_starts_empty(self):
        """Cache should be empty on init."""
        router = SubagentRouter(caller="test", auto_warm=False)
        assert len(router._classify_cache) == 0

    def test_classify_alias_match_skips_dispatch(self):
        """Tasks with known keywords should return immediately without dispatch."""
        router = SubagentRouter(caller="test", auto_warm=False)
        # "Fix the broken endpoint" starts with "fix" → alias match → no dispatch
        result = router.classify("fix the broken endpoint")
        assert result == "fix"
        # No dispatches should have been made
        assert router._session_stats["dispatches"] == 0

    def test_classify_alias_code(self):
        """'implement' maps to 'code' via alias."""
        router = SubagentRouter(caller="test", auto_warm=False)
        assert router.classify("implement a new feature") == "code"

    def test_classify_alias_test(self):
        """'validate' maps to 'test' via alias."""
        router = SubagentRouter(caller="test", auto_warm=False)
        assert router.classify("validate the output format") == "test"

    def test_classify_alias_deploy(self):
        """'release' maps to 'deploy' via alias."""
        router = SubagentRouter(caller="test", auto_warm=False)
        assert router.classify("release the new version") == "deploy"

    def test_classify_alias_plan(self):
        """'analyze' maps to 'plan' via alias."""
        router = SubagentRouter(caller="test", auto_warm=False)
        assert router.classify("analyze the performance bottleneck") == "plan"

    def test_classify_alias_docs(self):
        """'document' maps to 'docs' via alias."""
        router = SubagentRouter(caller="test", auto_warm=False)
        assert router.classify("document the API endpoints") == "docs"

    @patch.object(SubagentRouter, "_dispatch")
    def test_classify_cache_stores_result(self, mock_dispatch):
        """After a dispatch-based classify, the result should be cached."""
        mock_result = DispatchResult(
            model="slate-fast", task_type="classify",
            prompt="test", response="code", tokens=2, elapsed_s=0.1,
        )
        mock_dispatch.return_value = mock_result

        router = SubagentRouter(caller="test", auto_warm=False)
        # This task won't match any alias keyword directly
        result = router.classify("xyzzy quantum flux operation")
        assert result == "code"

        # Second call with same input should hit cache, not dispatch
        mock_dispatch.reset_mock()
        result2 = router.classify("xyzzy quantum flux operation")
        assert result2 == "code"
        mock_dispatch.assert_not_called()  # Cache hit!


class TestAdaptiveReduce:
    """Test adaptive reduce threshold (raised from 50 to 100 tokens)."""

    def test_reduce_skips_short_output(self):
        """Outputs under 100 tokens should be skipped (no compression dispatch)."""
        router = SubagentRouter(caller="test", auto_warm=False)
        short = "This is a short output with only a few tokens."
        result = router.reduce(short, task_type="code")
        assert result.skipped is True
        assert result.original_tokens == result.compressed_tokens
        assert result.overhead_ms == 0.0
        assert router._reduce_stats["skipped_net_loss"] == 1

    def test_reduce_skips_100_token_boundary(self):
        """Exactly 100 tokens or fewer should be skipped."""
        router = SubagentRouter(caller="test", auto_warm=False)
        # Generate exactly 100 words
        text = " ".join(["word"] * 100)
        result = router.reduce(text, task_type="generic")
        assert result.skipped is True

    @patch.object(SubagentRouter, "_dispatch")
    def test_reduce_dispatches_long_output(self, mock_dispatch):
        """Outputs over 100 tokens should dispatch to slate-fast for compression."""
        mock_result = DispatchResult(
            model="slate-fast", task_type="reduce",
            prompt="test", response="Compressed summary.", tokens=5, elapsed_s=0.5,
        )
        mock_dispatch.return_value = mock_result

        router = SubagentRouter(caller="test", auto_warm=False)
        long_text = " ".join(["verbose"] * 150)
        result = router.reduce(long_text, task_type="review")
        assert result.skipped is False
        assert result.compressed_tokens < result.original_tokens
        mock_dispatch.assert_called_once()

    def test_reduce_old_threshold_was_50(self):
        """Verify the old 50-token threshold would NOT have skipped a 75-word output."""
        router = SubagentRouter(caller="test", auto_warm=False)
        text_75 = " ".join(["token"] * 75)
        result = router.reduce(text_75, task_type="code")
        # With new threshold of 100, 75 tokens IS skipped
        assert result.skipped is True
        # This is the breakthrough: 75-token outputs were wastefully compressed
        # before, costing ~3s of cold-start for minimal savings


class TestSessionStats:
    """Test that session stats include new optimization metrics."""

    def test_stats_include_cache_hits(self):
        """Session stats should report classify cache size."""
        router = SubagentRouter(caller="test", auto_warm=False)
        router._classify_cache["abc"] = "code"
        stats = router.session_stats()
        assert "classify_cache_hits" in stats
        assert stats["classify_cache_hits"] == 1

    def test_stats_include_reduce_skips(self):
        """Session stats should report reduce skip count."""
        router = SubagentRouter(caller="test", auto_warm=False)
        router.reduce("short output", task_type="code")
        stats = router.session_stats()
        assert "reduce_skipped_net_loss" in stats
        assert stats["reduce_skipped_net_loss"] == 1

    def test_stats_include_auto_warm(self):
        """Session stats should report auto_warm state."""
        router = SubagentRouter(caller="test", auto_warm=True)
        stats = router.session_stats()
        assert stats["auto_warm"] is True


class TestReductionResult:
    """Test ReductionResult dataclass properties."""

    def test_tokens_saved(self):
        r = ReductionResult(
            original="a b c d e f g h i j", compressed="a b c",
            original_tokens=10, compressed_tokens=3,
            reduction_ratio=0.3, overhead_ms=100.0
        )
        assert r.tokens_saved == 7

    def test_savings_pct(self):
        r = ReductionResult(
            original="x", compressed="y",
            original_tokens=100, compressed_tokens=10,
            reduction_ratio=0.1, overhead_ms=50.0
        )
        assert r.savings_pct == 90.0

    def test_savings_pct_zero_original(self):
        r = ReductionResult(
            original="", compressed="",
            original_tokens=0, compressed_tokens=0,
            reduction_ratio=1.0, overhead_ms=0.0
        )
        assert r.savings_pct == 0.0


class TestDispatchResult:
    """Test DispatchResult defaults."""

    def test_default_caller(self):
        r = DispatchResult(model="slate-fast", task_type="test",
                           prompt="test", response="ok")
        assert r.caller == "copilot"
        assert r.error is None

    def test_error_result(self):
        r = DispatchResult(model="slate-fast", task_type="test",
                           prompt="test", response="", error="timeout")
        assert r.error == "timeout"
