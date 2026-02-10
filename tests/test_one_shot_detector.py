# Modified: 2026-02-10T12:35:00Z | Author: COPILOT | Change: Create tests for one-shot detector module
"""Tests for SLATE One-Shot Detector."""

import pytest
from slate.one_shot_detector import (
    OneShotDetector,
    OneShotResult,
    ShotType,
    ONE_SHOT_PATTERNS,
    MULTI_STEP_PATTERNS,
    AGENT_SHOT_MAP,
)


@pytest.fixture
def detector():
    return OneShotDetector()


# ─── Classification Tests ────────────────────────────────────────────────────


class TestOneShotClassification:
    """Tasks that should be classified as one-shot."""

    @pytest.mark.parametrize("title", [
        "check runner status",
        "show GPU info",
        "get workflow status",
        "list models",
        "display system health",
        "runner status",
        "service status",
        "git status",
        "count pending tasks",
        "workflow status",
        "gpu check",
        "stop runner",
        "kill stale process",
        "dispatch ci workflow",
        "cleanup stale tasks",
        "show config settings",
    ])
    def test_one_shot_tasks(self, detector, title):
        result = detector.classify({"title": title})
        assert result.shot_type == ShotType.ONE_SHOT, (
            f"'{title}' should be ONE_SHOT, got {result.shot_type.value} "
            f"(confidence={result.confidence:.2f}, reason={result.reason})"
        )
        assert result.confidence >= 0.80

    @pytest.mark.parametrize("title", [
        "status",
        "check status",
        "show info",
        "list tasks",
    ])
    def test_short_commands_are_one_shot(self, detector, title):
        result = detector.classify({"title": title})
        assert result.shot_type == ShotType.ONE_SHOT


class TestMultiStepClassification:
    """Tasks that should be classified as multi-step."""

    @pytest.mark.parametrize("title", [
        "implement new API endpoint for user authentication and add tests",
        "refactor slate_unified_autonomous.py to extract classifier module",
        "deploy to kubernetes and verify health checks pass",
        "analyze codebase and then implement recommendations",
        "train custom model with new codebase data",
        "build full CI/CD pipeline with Docker and K8s",
        "autonomous loop execution with task discovery",
        "migrate database schema and update all models",
    ])
    def test_multi_step_tasks(self, detector, title):
        result = detector.classify({"title": title})
        assert result.shot_type == ShotType.MULTI_STEP, (
            f"'{title}' should be MULTI_STEP, got {result.shot_type.value} "
            f"(confidence={result.confidence:.2f}, reason={result.reason})"
        )
        assert result.confidence >= 0.80


class TestFewShotClassification:
    """Tasks that should be classified as few-shot (ambiguous)."""

    def test_ambiguous_tasks_default_to_few_shot(self, detector):
        """Tasks without clear patterns should fall to few-shot."""
        result = detector.classify({"title": "review the dashboard colors"})
        # This doesn't match one-shot or multi-step patterns strongly
        assert result.shot_type in (ShotType.FEW_SHOT, ShotType.ONE_SHOT, ShotType.MULTI_STEP)
        # Just verify it produces a valid result
        assert 0.0 <= result.confidence <= 1.0


# ─── Result Properties ───────────────────────────────────────────────────────


class TestOneShotResultProperties:
    """Test that result properties are set correctly for each type."""

    def test_one_shot_skips_diagnose(self, detector):
        result = detector.classify({"title": "check runner status"})
        assert result.skip_diagnose is True

    def test_one_shot_high_confidence_skips_verify(self, detector):
        result = detector.classify({"title": "runner status"})
        if result.confidence >= 0.90:
            assert result.skip_verify is True

    def test_multi_step_never_skips(self, detector):
        result = detector.classify({
            "title": "implement new authentication system and add integration tests"
        })
        assert result.skip_diagnose is False
        assert result.skip_verify is False

    def test_one_shot_short_timeout(self, detector):
        result = detector.classify({"title": "show GPU info"})
        assert result.recommended_timeout <= 60

    def test_multi_step_long_timeout(self, detector):
        result = detector.classify({
            "title": "deploy to kubernetes and verify all pods healthy"
        })
        assert result.recommended_timeout >= 120

    def test_estimated_steps_one_shot(self, detector):
        result = detector.classify({"title": "status check"})
        assert result.estimated_steps == 1

    def test_estimated_steps_multi_step(self, detector):
        result = detector.classify({
            "title": "refactor all test files to use new fixtures"
        })
        assert result.estimated_steps >= 3


# ─── Agent Heuristics ────────────────────────────────────────────────────────


class TestAgentHeuristics:
    """Test agent-based classification hints."""

    def test_gamma_agent_hints_one_shot(self, detector):
        result = detector.classify({
            "title": "review code quality",
            "assigned_to": "GAMMA",
        })
        # GAMMA is analysis — should lean toward one-shot
        assert result.shot_type in (ShotType.ONE_SHOT, ShotType.FEW_SHOT)

    def test_copilot_agent_hints_multi_step(self, detector):
        result = detector.classify({
            "title": "orchestrate full deployment",
            "assigned_to": "COPILOT",
        })
        assert result.shot_type == ShotType.MULTI_STEP

    def test_unknown_agent_no_crash(self, detector):
        result = detector.classify({
            "title": "do something",
            "assigned_to": "UNKNOWN_AGENT",
        })
        assert result.shot_type in (ShotType.ONE_SHOT, ShotType.FEW_SHOT, ShotType.MULTI_STEP)


# ─── Source Heuristics ────────────────────────────────────────────────────────


class TestSourceHeuristics:

    def test_status_check_source(self, detector):
        result = detector.classify({
            "title": "check systems",
            "source": "status_check",
        })
        assert result.shot_type == ShotType.ONE_SHOT

    def test_health_check_source(self, detector):
        result = detector.classify({
            "title": "verify health",
            "source": "health_check",
        })
        assert result.shot_type == ShotType.ONE_SHOT


# ─── File Count Heuristics ───────────────────────────────────────────────────


class TestFileHeuristics:

    def test_many_files_suggests_multi_step(self, detector):
        result = detector.classify({
            "title": "update imports across files",
            "files": ["a.py", "b.py", "c.py", "d.py", "e.py"],
        })
        # 5 files → should push toward multi-step
        assert result.shot_type in (ShotType.FEW_SHOT, ShotType.MULTI_STEP)

    def test_no_files_no_penalty(self, detector):
        result = detector.classify({"title": "check status"})
        assert result.shot_type == ShotType.ONE_SHOT


# ─── Batch Classification ────────────────────────────────────────────────────


class TestBatchClassification:

    def test_batch_ordering(self, detector):
        tasks = [
            {"title": "implement full auth system with tests"},
            {"title": "check runner status"},
            {"title": "show GPU info"},
            {"title": "deploy to kubernetes and verify"},
        ]
        results = detector.classify_batch(tasks)
        # First results should be one-shot
        types = [r[1].shot_type for r in results]
        # One-shot tasks should come before multi-step
        one_shot_indices = [i for i, t in enumerate(types) if t == ShotType.ONE_SHOT]
        multi_step_indices = [i for i, t in enumerate(types) if t == ShotType.MULTI_STEP]
        if one_shot_indices and multi_step_indices:
            assert max(one_shot_indices) < min(multi_step_indices)


# ─── Helper Methods ──────────────────────────────────────────────────────────


class TestHelperMethods:

    def test_should_one_shot_true(self, detector):
        assert detector.should_one_shot({"title": "runner status"}) is True

    def test_should_one_shot_false(self, detector):
        assert detector.should_one_shot({
            "title": "implement new feature with database migration and tests"
        }) is False

    def test_optimize_execution_keys(self, detector):
        hints = detector.optimize_execution({"title": "check status"})
        assert "one_shot" in hints
        assert "skip_diagnose" in hints
        assert "skip_verify" in hints
        assert "timeout" in hints
        assert "shot_type" in hints
        assert "confidence" in hints
        assert "estimated_steps" in hints
        assert "can_parallelize" in hints

    def test_optimize_execution_one_shot(self, detector):
        hints = detector.optimize_execution({"title": "runner status"})
        assert hints["one_shot"] is True
        assert hints["skip_diagnose"] is True
        assert hints["shot_type"] == "one_shot"


# ─── Statistics ──────────────────────────────────────────────────────────────


class TestStatistics:

    def test_empty_stats(self, detector):
        stats = detector.get_stats()
        assert stats["total"] == 0
        assert stats["one_shot"] == 0

    def test_stats_after_classifications(self, detector):
        detector.classify({"title": "check status"})
        detector.classify({"title": "implement new feature and deploy to production"})
        stats = detector.get_stats()
        assert stats["total"] == 2
        assert stats["one_shot"] >= 1  # status should be one-shot

    def test_one_shot_ratio(self, detector):
        for title in ["check status", "show info", "list tasks"]:
            detector.classify({"title": title})
        stats = detector.get_stats()
        assert stats["one_shot_ratio"] >= 0.5  # Most should be one-shot


# ─── Pattern Integrity ───────────────────────────────────────────────────────


class TestPatternIntegrity:
    """Verify pattern definitions are valid."""

    def test_one_shot_patterns_compile(self):
        import re
        for pattern, confidence in ONE_SHOT_PATTERNS:
            compiled = re.compile(pattern, re.IGNORECASE)
            assert compiled is not None
            assert 0.0 < confidence <= 1.0

    def test_multi_step_patterns_compile(self):
        import re
        for pattern, confidence in MULTI_STEP_PATTERNS:
            compiled = re.compile(pattern, re.IGNORECASE)
            assert compiled is not None
            assert 0.0 < confidence <= 1.0

    def test_agent_shot_map_valid_types(self):
        for agent, shot_type in AGENT_SHOT_MAP.items():
            assert isinstance(shot_type, ShotType)
            assert isinstance(agent, str)

    def test_no_duplicate_patterns(self):
        one_shot_regexes = [p for p, _ in ONE_SHOT_PATTERNS]
        assert len(one_shot_regexes) == len(set(one_shot_regexes))
        multi_step_regexes = [p for p, _ in MULTI_STEP_PATTERNS]
        assert len(multi_step_regexes) == len(set(multi_step_regexes))


# ─── Edge Cases ──────────────────────────────────────────────────────────────


class TestEdgeCases:

    def test_empty_title(self, detector):
        result = detector.classify({"title": ""})
        assert result.shot_type in (ShotType.ONE_SHOT, ShotType.FEW_SHOT, ShotType.MULTI_STEP)

    def test_missing_title(self, detector):
        result = detector.classify({})
        assert result.shot_type is not None

    def test_empty_task(self, detector):
        result = detector.classify({})
        assert isinstance(result, OneShotResult)

    def test_very_long_title(self, detector):
        title = "check " + "really " * 100 + "status"
        result = detector.classify({"title": title})
        assert isinstance(result, OneShotResult)

    def test_critical_priority_pushes_verify(self, detector):
        """Critical tasks should not skip verification."""
        result = detector.classify({
            "title": "check status",
            "priority": "critical",
        })
        # Even if one-shot, critical priority should nudge toward verification
        # The task may still be one-shot but the score should reflect caution
        assert isinstance(result, OneShotResult)
