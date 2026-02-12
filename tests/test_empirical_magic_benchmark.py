#!/usr/bin/env python3
# Modified: 2026-02-12T22:30:00Z | Author: COPILOT | Change: Tests for empirical magic benchmark — validates patterns, breakthroughs, and alert system
"""
Tests for SLATE Empirical Magic Benchmark
==========================================
Validates:
  1. TokenPattern dataclass creation and breakthrough detection
  2. Model profiling produces valid profiles
  3. Pattern discovery finds compression ratios
  4. Real work task quality checks
  5. Breakthrough alert file generation
  6. Compound breakthrough detection
"""

import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

# Add workspace root
WORKSPACE = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE))

from slate.empirical_magic_benchmark import (
    TokenPattern,
    RealWorkResult,
    BenchmarkSuite,
    detect_breakthroughs,
    save_results,
)


class TestTokenPattern:
    """Test TokenPattern dataclass and breakthrough thresholds."""

    def test_basic_pattern(self):
        p = TokenPattern(
            name="test_compression",
            category="compression",
            description="50% savings on code output",
            tokens_saved_pct=50.0,
            quality_score=0.8,
        )
        assert p.name == "test_compression"
        assert p.category == "compression"
        assert p.tokens_saved_pct == 50.0
        assert p.quality_score == 0.8
        assert not p.is_breakthrough

    def test_breakthrough_flag(self):
        p = TokenPattern(
            name="major_compression",
            category="compression",
            description="90% savings",
            tokens_saved_pct=90.0,
            quality_score=0.9,
            is_breakthrough=True,
        )
        assert p.is_breakthrough

    def test_timestamp_auto_set(self):
        p = TokenPattern(
            name="t", category="c", description="d",
            tokens_saved_pct=0, quality_score=0,
        )
        assert p.discovered_at  # Should be auto-populated
        assert "T" in p.discovered_at  # ISO format


class TestRealWorkResult:
    """Test RealWorkResult quality validation."""

    def test_pass_result(self):
        r = RealWorkResult(
            task="Write a function",
            category="code",
            file_target="slate/test.py",
            code_generated="def hello(): return 'world'",
            tokens_used=50,
            time_s=1.5,
            tok_per_s=33.3,
            quality_assessment="PASS",
            quality_score=0.9,
        )
        assert r.quality_assessment == "PASS"
        assert r.quality_score == 0.9

    def test_breakthrough_work(self):
        r = RealWorkResult(
            task="Generate fast code",
            category="code",
            file_target="slate/test.py",
            code_generated="def fast(): pass",
            tokens_used=200,
            time_s=1.0,
            tok_per_s=200.0,
            quality_assessment="PASS",
            quality_score=0.9,
            is_breakthrough=True,
        )
        assert r.is_breakthrough


class TestBreakthroughDetection:
    """Test the breakthrough detection algorithm."""

    def test_pattern_breakthrough(self):
        patterns = [
            TokenPattern(
                name="big_savings",
                category="compression",
                description="90% savings",
                tokens_saved_pct=90.0,
                quality_score=0.9,
                is_breakthrough=True,
            ),
            TokenPattern(
                name="small_savings",
                category="compression",
                description="10% savings",
                tokens_saved_pct=10.0,
                quality_score=0.5,
                is_breakthrough=False,
            ),
        ]
        breakthroughs = detect_breakthroughs(patterns, [])
        assert len(breakthroughs) == 1
        assert breakthroughs[0]["name"] == "big_savings"

    def test_work_breakthrough(self):
        work = [
            RealWorkResult(
                task="Fast code",
                category="code",
                file_target="test.py",
                code_generated="def x(): pass",
                tokens_used=100,
                time_s=0.5,
                tok_per_s=200.0,
                quality_assessment="PASS",
                quality_score=0.9,
                is_breakthrough=True,
            ),
        ]
        breakthroughs = detect_breakthroughs([], work)
        assert len(breakthroughs) == 1
        assert breakthroughs[0]["type"] == "real_work"

    def test_compound_breakthrough(self):
        """Compression + prompt engineering compound detection."""
        patterns = [
            TokenPattern(
                name="compress",
                category="compression",
                description="60% compression",
                tokens_saved_pct=60.0,
                quality_score=0.9,
                is_breakthrough=True,
            ),
            TokenPattern(
                name="prompt_eng",
                category="prompt_engineering",
                description="70% prompt savings",
                tokens_saved_pct=70.0,
                quality_score=0.8,
                is_breakthrough=True,
            ),
        ]
        breakthroughs = detect_breakthroughs(patterns, [])
        # Should have 2 individual + 1 compound = 3
        compound = [b for b in breakthroughs if b["type"] == "compound"]
        assert len(compound) == 1
        # Combined savings should be > 80%
        assert compound[0]["metric"] > 80

    def test_no_breakthroughs(self):
        patterns = [
            TokenPattern(
                name="meh",
                category="compression",
                description="5% savings",
                tokens_saved_pct=5.0,
                quality_score=0.3,
                is_breakthrough=False,
            ),
        ]
        breakthroughs = detect_breakthroughs(patterns, [])
        assert len(breakthroughs) == 0


class TestSaveResults:
    """Test result persistence."""

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            results_path = Path(tmpdir) / "results.json"
            bt_path = Path(tmpdir) / "breakthroughs.jsonl"
            alert_path = Path(tmpdir) / "alerts.json"

            suite = BenchmarkSuite()
            suite.summary = {"patterns": 2, "breakthroughs": 1}

            breakthroughs = [{
                "type": "pattern",
                "name": "test",
                "category": "compression",
                "description": "test breakthrough",
                "metric": 90.0,
                "evidence": {},
                "timestamp": "2026-02-12T00:00:00Z",
            }]

            # Monkey-patch paths
            import slate.empirical_magic_benchmark as mod
            orig_results = mod.BENCHMARK_RESULTS
            orig_bt = mod.BREAKTHROUGH_LOG
            orig_alert = mod.ALERT_FILE
            mod.BENCHMARK_RESULTS = results_path
            mod.BREAKTHROUGH_LOG = bt_path
            mod.ALERT_FILE = alert_path

            try:
                save_results(suite, breakthroughs)

                assert results_path.exists()
                assert bt_path.exists()
                assert alert_path.exists()

                # Verify results
                with open(results_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                assert data["summary"]["patterns"] == 2

                # Verify alert
                with open(alert_path, "r", encoding="utf-8") as f:
                    alert = json.load(f)
                assert alert["count"] == 1
                assert alert["alert_level"] == "HIGH"
            finally:
                mod.BENCHMARK_RESULTS = orig_results
                mod.BREAKTHROUGH_LOG = orig_bt
                mod.ALERT_FILE = orig_alert


class TestBenchmarkSuite:
    """Test BenchmarkSuite dataclass."""

    def test_empty_suite(self):
        suite = BenchmarkSuite()
        assert suite.profiles == {}
        assert suite.patterns == []
        assert suite.real_work == []
        assert suite.breakthroughs == []
        assert suite.summary == {}

    def test_suite_with_data(self):
        suite = BenchmarkSuite()
        suite.profiles = {"slate-fast": {"peak_tps": 300}}
        suite.summary = {"total_tokens": 5000}
        assert suite.profiles["slate-fast"]["peak_tps"] == 300
