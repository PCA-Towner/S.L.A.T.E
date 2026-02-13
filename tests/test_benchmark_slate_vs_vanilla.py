#!/usr/bin/env python3
# Modified: 2026-02-12T08:50:00Z | Author: COPILOT | Change: Complete rewrite — add check_quality unit tests + BENCHMARK_TASKS validation
# NOTE: All AIs modifying this file must add a dated comment.
"""Tests for slate/benchmark_slate_vs_vanilla.py — SLATE vs vanilla benchmark."""

import pytest

from slate.benchmark_slate_vs_vanilla import check_quality, BENCHMARK_TASKS


# ═══════════════════════════════════════════════════════════════════════════
# §1 — BENCHMARK_TASKS definition
# ═══════════════════════════════════════════════════════════════════════════

class TestBenchmarkTasks:
    def test_has_15_tasks(self):
        assert len(BENCHMARK_TASKS) == 15

    def test_all_have_required_fields(self):
        for task in BENCHMARK_TASKS:
            assert "id" in task, f"Missing 'id' in task"
            assert "name" in task, f"Missing 'name' in {task.get('id')}"
            assert "method" in task, f"Missing 'method' in {task.get('id')}"
            assert "input" in task, f"Missing 'input' in {task.get('id')}"
            assert "max_score" in task, f"Missing 'max_score' in {task.get('id')}"

    def test_task_ids_unique(self):
        ids = [t["id"] for t in BENCHMARK_TASKS]
        assert len(ids) == len(set(ids))

    def test_task_ids_sequential(self):
        ids = [t["id"] for t in BENCHMARK_TASKS]
        expected = [f"T{i}" for i in range(1, 16)]
        assert ids == expected

    def test_methods_are_known(self):
        known_methods = {"classify", "summarize", "plan", "generate", "review", "chain", "batch_classify"}
        for task in BENCHMARK_TASKS:
            assert task["method"] in known_methods, f"Unknown method '{task['method']}' in {task['id']}"


# ═══════════════════════════════════════════════════════════════════════════
# §2 — check_quality: exact match (classification)
# ═══════════════════════════════════════════════════════════════════════════

class TestCheckQualityExactMatch:
    def _classify_task(self, expected_exact):
        return {"id": "T1", "method": "classify", "expected_exact": expected_exact, "max_score": 1.0}

    def test_exact_match_pass(self):
        task = self._classify_task(["code"])
        score, notes = check_quality(task, "code", 0.5)
        assert score == 1.0
        assert any("PASS" in n for n in notes)

    def test_exact_match_case_insensitive(self):
        task = self._classify_task(["code"])
        score, notes = check_quality(task, "Code", 0.5)
        assert score == 1.0

    def test_exact_match_fail(self):
        task = self._classify_task(["code"])
        score, notes = check_quality(task, "debug", 0.5)
        assert score == 0.0
        assert any("FAIL" in n for n in notes)

    def test_exact_match_empty_response(self):
        task = self._classify_task(["code"])
        score, notes = check_quality(task, "", 0.5)
        assert score == 0
        assert any("EMPTY" in n for n in notes)


# ═══════════════════════════════════════════════════════════════════════════
# §3 — check_quality: substring match (summarization)
# ═══════════════════════════════════════════════════════════════════════════

class TestCheckQualitySubstring:
    def _summarize_task(self, expected_contains):
        return {"id": "T5", "method": "summarize", "expected_contains": expected_contains, "max_score": 1.0}

    def test_all_substrings_present(self):
        task = self._summarize_task(["model", "token"])
        score, notes = check_quality(task, "The model uses token routing", 1.0)
        assert score == 1.0
        assert any("PASS: all" in n for n in notes)

    def test_partial_substrings(self):
        task = self._summarize_task(["model", "token"])
        score, notes = check_quality(task, "The model is good", 1.0)
        assert 0 < score < 1.0
        assert any("PARTIAL" in n for n in notes)

    def test_no_substrings(self):
        task = self._summarize_task(["model", "token"])
        score, notes = check_quality(task, "Hello world", 1.0)
        assert score == 0.0

    def test_case_insensitive(self):
        task = self._summarize_task(["model"])
        score, notes = check_quality(task, "The MODEL is fast", 1.0)
        assert score == 1.0


# ═══════════════════════════════════════════════════════════════════════════
# §4 — check_quality: step count (planning)
# ═══════════════════════════════════════════════════════════════════════════

class TestCheckQualityStepCount:
    def _plan_task(self, min_steps):
        return {"id": "T6", "method": "plan", "expected_min_steps": min_steps, "max_score": 1.0}

    def test_enough_steps_as_list(self):
        task = self._plan_task(3)
        score, notes = check_quality(task, ["step1", "step2", "step3", "step4"], 1.0)
        assert score == 1.0
        assert any("PASS" in n for n in notes)

    def test_steps_as_numbered_text(self):
        task = self._plan_task(3)
        text = "1. First step\n2. Second step\n3. Third step"
        score, notes = check_quality(task, text, 1.0)
        assert score == 1.0

    def test_steps_as_bulleted_text(self):
        task = self._plan_task(2)
        text = "- Setup project\n- Add tests"
        score, notes = check_quality(task, text, 1.0)
        assert score == 1.0

    def test_not_enough_steps(self):
        task = self._plan_task(5)
        score, notes = check_quality(task, ["only one"], 1.0)
        assert 0 < score < 1.0
        assert any("PARTIAL" in n for n in notes)


# ═══════════════════════════════════════════════════════════════════════════
# §5 — check_quality: chain checks
# ═══════════════════════════════════════════════════════════════════════════

class TestCheckQualityChain:
    def _chain_task(self):
        return {
            "id": "T10", "method": "chain",
            "expected_chain_category": ["code"],
            "expected_chain_steps_min": 2,
            "max_score": 2.0,
        }

    def test_full_chain_success(self):
        task = self._chain_task()
        result = {"category": "code", "steps": ["plan", "implement", "test"], "code": "def f(): pass"}
        score, notes = check_quality(task, result, 1.0)
        assert score == 2.0  # 0.5 category + 0.5 steps + 1.0 code = 2.0, capped at max_score

    def test_chain_wrong_category(self):
        task = self._chain_task()
        result = {"category": "docs", "steps": ["s1", "s2"], "code": "x"}
        score, notes = check_quality(task, result, 1.0)
        assert any("FAIL category" in n for n in notes)

    def test_chain_no_code(self):
        task = self._chain_task()
        result = {"category": "code", "steps": ["s1", "s2"]}
        score, notes = check_quality(task, result, 1.0)
        assert any("FAIL: no code" in n for n in notes)

    def test_chain_too_few_steps(self):
        task = self._chain_task()
        result = {"category": "code", "steps": ["only one"], "code": "x"}
        score, notes = check_quality(task, result, 1.0)
        assert any("PARTIAL" in n for n in notes)


# ═══════════════════════════════════════════════════════════════════════════
# §6 — check_quality: batch classify
# ═══════════════════════════════════════════════════════════════════════════

class TestCheckQualityBatch:
    def _batch_task(self):
        return {
            "id": "T15", "method": "batch_classify",
            "input": ["a", "b", "c", "d"],
            "expected_exact": ["code", "test", "docs", "fix"],
            "max_score": 1.0,
        }

    def test_batch_all_correct(self):
        task = self._batch_task()
        score, notes = check_quality(task, ["code", "test", "docs", "fix"], 1.0)
        assert score == 1.0
        assert any("PASS: batch" in n for n in notes)

    def test_batch_partial(self):
        task = self._batch_task()
        score, notes = check_quality(task, ["code", "wrong", "docs", "fix"], 1.0)
        assert 0.5 < score < 1.0
        assert any("PARTIAL" in n for n in notes)

    def test_batch_all_wrong(self):
        task = self._batch_task()
        score, notes = check_quality(task, ["a", "b", "c", "d"], 1.0)
        assert score == 0.0


# ═══════════════════════════════════════════════════════════════════════════
# §7 — check_quality: edge cases
# ═══════════════════════════════════════════════════════════════════════════

class TestCheckQualityEdgeCases:
    def test_dict_result_serialized(self):
        task = {"id": "T", "method": "summarize", "expected_contains": ["key"], "max_score": 1.0}
        score, notes = check_quality(task, {"key": "value"}, 1.0)
        assert score == 1.0

    def test_whitespace_only_is_empty(self):
        task = {"id": "T", "method": "classify", "expected_exact": ["code"], "max_score": 1.0}
        score, notes = check_quality(task, " ", 1.0)
        assert score == 0
        assert any("EMPTY" in n for n in notes)

    def test_score_capped_at_max(self):
        """Score should never exceed max_score even if multiple checks pass."""
        task = {
            "id": "T", "method": "classify",
            "expected_exact": ["code"],
            "expected_contains": ["code"],
            "max_score": 1.0,
        }
        score, notes = check_quality(task, "code", 1.0)
        assert score <= 1.0