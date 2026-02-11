#!/usr/bin/env python3
# Modified: 2026-02-11T06:20:00Z | Author: COPILOT | Change: Create tests for codebase honesty audit
"""Tests for the codebase honesty audit module."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

# Ensure slate is importable
sys.path.insert(0, str(Path(__file__).parent.parent))

from slate.codebase_honesty_audit import (
    calculate_corrected_multiplier,
    measure_boilerplate_ratio,
    measure_code_composition,
    measure_instruction_duplication,
    get_git_timeline,
    run_full_audit,
)


class TestInstructionDuplication:
    """Test instruction duplication detection."""

    def test_detects_duplication(self):
        result = measure_instruction_duplication()
        assert result["instruction_files"] >= 2, "Should find at least 2 instruction files"
        assert result["total_instruction_lines"] > 1000, "Instructions should exceed 1000 lines"
        assert result["duplication_ratio"] > 1, "Duplication ratio should be > 1"

    def test_counts_known_rules(self):
        result = measure_instruction_duplication()
        details = result["details"]
        # ActionGuard is a core rule that appears everywhere
        assert "ActionGuard" in details
        assert details["ActionGuard"]["occurrences"] >= 3, "ActionGuard should be mentioned in multiple files"

    def test_127_0_0_1_rule(self):
        result = measure_instruction_duplication()
        details = result["details"]
        assert "127.0.0.1" in details
        assert details["127.0.0.1"]["occurrences"] >= 3, "127.0.0.1 rule should be repeated"


class TestBoilerplateRatio:
    """Test boilerplate detection."""

    def test_detects_argparse(self):
        result = measure_boilerplate_ratio()
        assert result["argparse_files"] > 50, "Should find many argparse files"

    def test_counts_functions(self):
        result = measure_boilerplate_ratio()
        assert result["total_functions"] > 500, "Should find hundreds of function definitions"

    def test_detects_novel_logic(self):
        result = measure_boilerplate_ratio()
        indicators = result["novel_logic_indicators"]
        assert indicators["gpu_ml"] > 10, "Should find GPU/ML logic in multiple files"
        assert indicators["security"] > 10, "Should find security logic in multiple files"


class TestCodeComposition:
    """Test code composition measurement."""

    def test_finds_core_sdk(self):
        result = measure_code_composition()
        assert "core_sdk" in result["categories"]
        assert result["categories"]["core_sdk"]["lines"] > 50000

    def test_finds_tests(self):
        result = measure_code_composition()
        assert "tests" in result["categories"]
        assert result["categories"]["tests"]["lines"] > 10000

    def test_total_exceeds_100k(self):
        result = measure_code_composition()
        assert result["total_lines"] > 100000, "Total codebase should exceed 100K lines"


class TestCorrectedMultiplier:
    """Test the corrected multiplier calculation."""

    def test_multiplier_is_reasonable(self):
        """The corrected multiplier should be between 10x and 500x — not 800x fantasy."""
        comp = measure_code_composition()
        dup = measure_instruction_duplication()
        bp = measure_boilerplate_ratio()
        timeline = get_git_timeline()
        tests = {"passed": 2419, "failed": 5, "total": 2425, "pass_rate_pct": 99.8}

        result = calculate_corrected_multiplier(comp, bp, dup, tests, timeline)
        mult = result["productivity"]["corrected_multiplier"]

        assert mult > 10, f"Multiplier {mult}x is too low — this is a real system"
        assert mult < 500, f"Multiplier {mult}x is inflated — check your math"

    def test_effective_less_than_gross(self):
        """Effective lines should always be less than gross lines."""
        comp = measure_code_composition()
        dup = measure_instruction_duplication()
        bp = measure_boilerplate_ratio()
        timeline = get_git_timeline()
        tests = {"passed": 2419, "failed": 5, "total": 2425, "pass_rate_pct": 99.8}

        result = calculate_corrected_multiplier(comp, bp, dup, tests, timeline)
        
        effective = result["effective_lines"]["total"]
        gross = result["raw_totals"]["gross_lines"]
        assert effective < gross, "Effective lines must be less than gross (honesty discounts applied)"

    def test_includes_reality_check(self):
        """Output should include published productivity benchmarks for comparison."""
        comp = measure_code_composition()
        dup = measure_instruction_duplication()
        bp = measure_boilerplate_ratio()
        timeline = get_git_timeline()
        tests = {"passed": 2419, "failed": 5, "total": 2425, "pass_rate_pct": 99.8}

        result = calculate_corrected_multiplier(comp, bp, dup, tests, timeline)
        
        rc = result["reality_check"]
        assert "github_copilot_claim" in rc
        assert "mckinsey_claim" in rc
        assert "inflated_claim_was" in rc
        assert "800x" in rc["inflated_claim_was"]


class TestFullAudit:
    """Test the full audit run."""

    def test_audit_completes(self):
        result = run_full_audit(run_tests=False)
        assert "timestamp" in result
        assert "composition" in result
        assert "instruction_duplication" in result
        assert "boilerplate_analysis" in result
        assert "corrected_multiplier" in result

    def test_audit_json_serializable(self):
        result = run_full_audit(run_tests=False)
        # Must be JSON serializable for --json flag
        json_str = json.dumps(result, default=str)
        assert len(json_str) > 1000, "JSON output should be substantial"


class TestGitTimeline:
    """Test git timeline analysis."""

    def test_finds_commits(self):
        result = get_git_timeline()
        assert "total_commits" in result
        assert result["total_commits"] > 100, "Should find 100+ commits"

    def test_active_days(self):
        result = get_git_timeline()
        assert result["active_days"] >= 1, "Should have at least 1 active day"
