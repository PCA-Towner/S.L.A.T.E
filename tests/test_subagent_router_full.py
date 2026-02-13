#!/usr/bin/env python3
# Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Comprehensive unit tests for subagent_router.py — classify, reduce, cache, stats, log analysis, training quality
"""
Tests for SubagentRouter
==========================
Covers:
  1. DispatchResult / ReductionResult data classes
  2. Classify — alias matching, cache dedup, fallback dispatch
  3. Reduce — adaptive threshold, skipping short outputs, compression pass
  4. Session stats — counters, cache hits, reduce stats
  5. _is_usable_pair — training data quality filter
  6. _validate_training_quality — function mismatch, silent fix detection
  7. get_log_stats — dispatch log analysis
  8. warm_models — idempotency, failure handling
  9. _log — JSONL append with quality validation
  10. plan / generate / review / summarize — via mocked _dispatch
  11. chain — parallel vs sequential
  12. batch_classify
  13. dispatch_reduced
  14. CLASSIFY_ALIASES completeness
  15. MODELS mapping
"""

import json
import hashlib
from dataclasses import asdict
from unittest.mock import patch, MagicMock

import pytest

import unittest
from slate.subagent_router import (
    DispatchResult,
    ReductionResult,
    SubagentRouter,
)


# ═══════════════════════════════════════════════════════════════════════════════
# Fixtures
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def router():
    """Fresh SubagentRouter with auto_warm disabled (no network)."""
    return SubagentRouter(caller="test", auto_warm=False)


@pytest.fixture
def tmp_log(tmp_path, monkeypatch):
    """Redirect dispatch log to tmp for isolation."""
    log = tmp_path / "data" / "subagent_dispatch_log.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr("slate.subagent_router.LOG_PATH", log)
    return log


def _make_dispatch_result(**overrides) -> DispatchResult:
    base = DispatchResult(
        model="slate-fast", task_type="classify", prompt="test",
        response="code", tokens=2, elapsed_s=0.5, caller="test",
    )
    for k, v in overrides.items():
        setattr(base, k, v)
    return base


# ═══════════════════════════════════════════════════════════════════════════════
# §1 — Data Classes
# ═══════════════════════════════════════════════════════════════════════════════

class TestDispatchResult:
    def test_fields(self):
        dr = DispatchResult(
            model="slate-coder", task_type="code", prompt="write",
            response="def foo(): pass", tokens=10, elapsed_s=1.0,
        )
        assert dr.model == "slate-coder"
        assert dr.error is None
        assert dr.caller == "copilot"

    def test_asdict(self):
        dr = DispatchResult(
            model="m", task_type="t", prompt="p", response="r",
        )
        d = asdict(dr)
        assert "model" in d
        assert "timestamp" in d


class TestReductionResult:
    def test_tokens_saved(self):
        rr = ReductionResult(
            original="a b c d e", compressed="a b",
            original_tokens=5, compressed_tokens=2,
            reduction_ratio=0.4, overhead_ms=10.0,
        )
        assert rr.tokens_saved == 3

    def test_savings_pct(self):
        rr = ReductionResult(
            original="a b c d e", compressed="a b",
            original_tokens=5, compressed_tokens=2,
            reduction_ratio=0.4, overhead_ms=10.0,
        )
        assert rr.savings_pct == 60.0

    def test_zero_tokens(self):
        rr = ReductionResult(
            original="", compressed="x",
            original_tokens=0, compressed_tokens=1,
            reduction_ratio=1.0, overhead_ms=0.0,
        )
        assert rr.savings_pct == 0.0

    def test_skipped_flag(self):
        rr = ReductionResult(
            original="short", compressed="short",
            original_tokens=1, compressed_tokens=1,
            reduction_ratio=1.0, overhead_ms=0.0, skipped=True,
        )
        assert rr.skipped is True
        assert rr.tokens_saved == 0


# ═══════════════════════════════════════════════════════════════════════════════
# §2 — Classify: Alias Matching
# ═══════════════════════════════════════════════════════════════════════════════

class TestClassifyAliasMatch:
    def test_implement_maps_to_code(self, router):
        assert router.classify("implement dark mode") == "code"

    def test_fix_maps_to_fix(self, router):
        assert router.classify("fix the login bug") == "fix"

    def test_test_maps_to_test(self, router):
        assert router.classify("validate the output") == "test"

    def test_deploy_maps_to_deploy(self, router):
        assert router.classify("deploy to production") == "deploy"

    def test_plan_maps_to_plan(self, router):
        assert router.classify("analyze performance") == "plan"

    def test_docs_maps_to_docs(self, router):
        assert router.classify("document the API") == "docs"

    def test_bug_maps_to_fix(self, router):
        assert router.classify("bug in the renderer") == "fix"

    def test_zero_dispatches_for_alias(self, router):
        """Alias matches should NOT hit Ollama."""
        router.classify("implement a cache")
        router.classify("fix the crash")
        router.classify("validate outputs")
        assert router._session_stats["dispatches"] == 0

    def test_case_insensitive(self, router):
        assert router.classify("IMPLEMENT dark mode") == "code"

    def test_punctuation_stripping(self, router):
        assert router.classify('"fix" the **bug**') == "fix"


# ═══════════════════════════════════════════════════════════════════════════════
# §3 — Classify: Cache Dedup
# ═══════════════════════════════════════════════════════════════════════════════

class TestClassifyCache:
    def test_cache_populated_on_alias_miss_dispatch(self, router):
        """When alias matches, cache is NOT populated (no need — alias is instant)."""
        router.classify("implement a thing")
        # Alias hit → cache not needed
        assert len(router._classify_cache) == 0

    def test_repeated_calls_use_cache_after_dispatch(self, router):
        """If a prompt needs dispatch, second call for same prompt uses cache."""
        # Manually populate cache to simulate a dispatch result
        key = hashlib.md5("unique query xyz".encode()).hexdigest()[:12]
        router._classify_cache[key] = "plan"
        result = router.classify("unique query xyz")
        # Should NOT alias-match first (no alias keyword), but hits cache
        # Actually "unique" doesn't match aliases, so cache check happens
        assert result == "plan"
        assert router._session_stats["dispatches"] == 0


# ═══════════════════════════════════════════════════════════════════════════════
# §4 — Reduce: Adaptive Threshold
# ═══════════════════════════════════════════════════════════════════════════════

class TestReduceAdaptive:
    def test_short_output_skipped(self, router):
        """Outputs <= 100 tokens should be skipped."""
        short = " ".join(["word"] * 75)
        result = router.reduce(short, task_type="code")
        assert result.skipped is True
        assert result.compressed == short
        assert result.reduction_ratio == 1.0
        assert result.overhead_ms == 0.0

    def test_exactly_100_tokens_skipped(self, router):
        text = " ".join(["word"] * 100)
        result = router.reduce(text, task_type="code")
        assert result.skipped is True

    def test_101_tokens_not_skipped(self, router):
        """Outputs > 100 tokens should attempt compression via dispatch."""
        text = " ".join(["word"] * 101)
        with patch.object(router, "_dispatch") as mock_dispatch:
            mock_dispatch.return_value = _make_dispatch_result(
                response="compressed output here",
                task_type="reduce",
            )
            result = router.reduce(text, task_type="code")
            assert result.skipped is False
            assert mock_dispatch.called

    def test_reduce_stats_tracked(self, router):
        short = " ".join(["word"] * 50)
        router.reduce(short)
        router.reduce(short)
        assert router._reduce_stats["skipped_net_loss"] == 2
        assert router._reduce_stats["calls"] == 2

    def test_reduce_with_dispatch(self, router):
        """Long output gets compressed via slate-fast dispatch."""
        long_text = " ".join(["verbose"] * 200)
        with patch.object(router, "_dispatch") as mock_dispatch:
            mock_dispatch.return_value = _make_dispatch_result(
                response="concise summary",
                task_type="reduce",
            )
            result = router.reduce(long_text, task_type="review")
            assert result.skipped is False
            assert result.compressed == "concise summary"
            assert result.compressed_tokens < result.original_tokens
            assert result.reduction_ratio < 1.0

    def test_reduce_empty_response_fallback(self, router):
        """If dispatch returns empty, fallback to original."""
        long_text = " ".join(["word"] * 200)
        with patch.object(router, "_dispatch") as mock_dispatch:
            mock_dispatch.return_value = _make_dispatch_result(
                response="", task_type="reduce",
            )
            result = router.reduce(long_text)
            assert result.compressed == long_text


# ═══════════════════════════════════════════════════════════════════════════════
# §5 — Session Stats
# ═══════════════════════════════════════════════════════════════════════════════

class TestSessionStats:
    def test_initial_stats(self, router):
        stats = router.session_stats()
        assert stats["dispatches"] == 0
        assert stats["total_tokens"] == 0
        assert stats["avg_tok_per_s"] == 0
        assert stats["cost_usd"] == 0.00
        assert stats["auto_warm"] is False

    def test_classify_cache_hits_tracked(self, router):
        router._classify_cache["abc"] = "code"
        router._classify_cache["def"] = "fix"
        stats = router.session_stats()
        assert stats["classify_cache_hits"] == 2

    def test_reduce_skipped_tracked(self, router):
        router.reduce(" ".join(["w"] * 50))
        stats = router.session_stats()
        assert stats["reduce_skipped_net_loss"] == 1


# ═══════════════════════════════════════════════════════════════════════════════
# §6 — Training Data Quality: _is_usable_pair
# ═══════════════════════════════════════════════════════════════════════════════

class TestIsUsablePair:
    def test_code_response_too_short(self):
        entry = {"prompt": "write a function", "response": "ok",
                 "task_type": "code"}
        assert SubagentRouter._is_usable_pair(entry) is False

    def test_code_response_long_enough(self):
        entry = {"prompt": "write a function", "response": "def foo():\n    return 42",
                 "task_type": "code"}
        assert SubagentRouter._is_usable_pair(entry) is True

    def test_classify_valid_category(self):
        entry = {"prompt": "implement a cache", "response": "code",
                 "task_type": "classify"}
        assert SubagentRouter._is_usable_pair(entry) is True

    def test_classify_invalid_category(self):
        entry = {"prompt": "implement a cache", "response": "banana",
                 "task_type": "classify"}
        assert SubagentRouter._is_usable_pair(entry) is False

    def test_error_entry_rejected(self):
        entry = {"prompt": "test", "response": "code",
                 "task_type": "classify", "error": "timeout"}
        assert SubagentRouter._is_usable_pair(entry) is False

    def test_empty_prompt_rejected(self):
        entry = {"prompt": "", "response": "code", "task_type": "classify"}
        assert SubagentRouter._is_usable_pair(entry) is False

    def test_empty_response_rejected(self):
        entry = {"prompt": "test", "response": "", "task_type": "classify"}
        assert SubagentRouter._is_usable_pair(entry) is False

    def test_summarize_too_short(self):
        entry = {"prompt": "long text", "response": "ok",
                 "task_type": "summarize"}
        assert SubagentRouter._is_usable_pair(entry) is False

    def test_summarize_long_enough(self):
        entry = {"prompt": "long text", "response": "This is a reasonable summary.",
                 "task_type": "summarize"}
        assert SubagentRouter._is_usable_pair(entry) is True


# ═══════════════════════════════════════════════════════════════════════════════
# §7 — Training Quality Validation
# ═══════════════════════════════════════════════════════════════════════════════

class TestValidateTrainingQuality:
    def test_code_function_mismatch_rejected(self, router):
        """Code that defines wrong function is rejected."""
        result = _make_dispatch_result(
            task_type="code",
            prompt="Write a function called calculate_total",
            response="def summarize(): return 0",
        )
        assert router._validate_training_quality(result) is False

    def test_code_correct_function_accepted(self, router):
        result = _make_dispatch_result(
            task_type="code",
            prompt="Write a function called calculate_total",
            response="def calculate_total(items): return sum(items)",
        )
        assert router._validate_training_quality(result) is True

    def test_review_silent_fix_rejected(self, router):
        """Review saying 'no bugs' but containing code blocks is suspect."""
        result = _make_dispatch_result(
            task_type="review",
            prompt="Review this:\n```python\ndef foo(): pass\n```",
            response="No issues found.\n```python\ndef foo(): return 42\n```",
        )
        assert router._validate_training_quality(result) is False

    def test_review_genuine_no_bugs_accepted(self, router):
        """Review saying 'no bugs' without code blocks is fine."""
        result = _make_dispatch_result(
            task_type="review",
            prompt="Review this function for bugs",
            response="No issues found. The logic is correct and handles edge cases.",
        )
        assert router._validate_training_quality(result) is True

    def test_classify_always_passes(self, router):
        result = _make_dispatch_result(task_type="classify", response="code")
        assert router._validate_training_quality(result) is True


# ═══════════════════════════════════════════════════════════════════════════════
# §8 — Log & Log Stats
# ═══════════════════════════════════════════════════════════════════════════════

class TestLogging:
    def test_log_writes_jsonl(self, router, tmp_log):
        result = _make_dispatch_result()
        router._log(result)
        assert tmp_log.exists()
        data = json.loads(tmp_log.read_text(encoding="utf-8").strip())
        assert data["model"] == "slate-fast"

    def test_log_skips_bad_quality(self, router, tmp_log):
        result = _make_dispatch_result(
            task_type="code",
            prompt="Write a function called foo",
            response="def bar(): pass",
        )
        router._log(result)
        # Should NOT write — function name mismatch
        assert not tmp_log.exists() or tmp_log.read_text(encoding="utf-8").strip() == ""


class TestGetLogStats:
    def test_empty_log(self, tmp_log):
        assert SubagentRouter.get_log_stats()["total_dispatches"] == 0

    def test_stats_from_entries(self, tmp_log):
        entries = [
            {"model": "slate-fast", "task_type": "classify", "prompt": "test",
             "response": "code", "tokens": 2, "elapsed_s": 0.5},
            {"model": "slate-coder", "task_type": "code", "prompt": "write foo",
             "response": "def foo(): return 42", "tokens": 15, "elapsed_s": 2.0},
            {"model": "slate-fast", "task_type": "classify", "prompt": "test2",
             "response": "fix", "tokens": 1, "elapsed_s": 0.3, "error": "timeout"},
        ]
        with open(tmp_log, "w", encoding="utf-8") as f:
            for e in entries:
                f.write(json.dumps(e) + "\n")

        stats = SubagentRouter.get_log_stats()
        assert stats["total_dispatches"] == 3
        assert stats["total_tokens"] == 18
        assert stats["errors"] == 1
        assert stats["cost_usd"] == 0.00
        assert "classify" in stats["by_type"]
        assert stats["by_type"]["classify"] == 2
        assert stats["by_model"]["slate-fast"]["count"] == 2

    def test_malformed_line_skipped(self, tmp_log):
        with open(tmp_log, "w", encoding="utf-8") as f:
            f.write("not json\n")
            f.write(json.dumps({"model": "m", "task_type": "t",
                                "tokens": 5, "elapsed_s": 1.0}) + "\n")
        stats = SubagentRouter.get_log_stats()
        assert stats["total_dispatches"] == 1


# ═══════════════════════════════════════════════════════════════════════════════
# §9 — Warm Models
# ═══════════════════════════════════════════════════════════════════════════════

class TestWarmModels:
    def test_already_warm_skipped(self, router):
        router._warm_models_set.add("slate-fast")
        times = router.warm_models(["slate-fast"])
        assert times["slate-fast"] == 0.0

    def test_warm_failure_returns_neg1(self, router):
        with patch("urllib.request.urlopen", side_effect=Exception("fail")):
            times = router.warm_models(["nonexistent-model"])
            assert times["nonexistent-model"] == -1.0

    def test_warm_success_adds_to_set(self, router):
        mock_resp = MagicMock()
        mock_resp.read.return_value = b'{"response": ""}'
        with patch("urllib.request.urlopen", return_value=mock_resp):
            times = router.warm_models(["slate-fast"])
            assert "slate-fast" in router._warm_models_set
            assert times["slate-fast"] >= 0

    def test_default_warms_all_models(self, router):
        """No argument → warms all unique models in MODELS dict."""
        mock_resp = MagicMock()
        mock_resp.read.return_value = b'{"response": ""}'
        with patch("urllib.request.urlopen", return_value=mock_resp):
            times = router.warm_models()
            # Should warm at least slate-fast, slate-planner, slate-coder
            assert len(times) >= 3


# ═══════════════════════════════════════════════════════════════════════════════
# §10 — Public API (Mocked _dispatch)
# ═══════════════════════════════════════════════════════════════════════════════

class TestPlan:
    def test_plan_returns_steps(self, router):
        with patch.object(router, "_dispatch") as mock:
            mock.return_value = _make_dispatch_result(
                response="1. Set up the database\n2. Add the API\n3. Test everything",
                task_type="plan",
            )
            steps = router.plan("Build a REST API")
            assert len(steps) >= 3
            assert "Set up the database" in steps[0]

    def test_plan_single_line_fallback(self, router):
        with patch.object(router, "_dispatch") as mock:
            mock.return_value = _make_dispatch_result(
                response="Just do everything", task_type="plan",
            )
            steps = router.plan("Build a thing")
            # No numbered steps → fallback to full response
            assert len(steps) == 1


class TestGenerate:
    def test_generate_returns_response(self, router):
        with patch.object(router, "_dispatch") as mock:
            mock.return_value = _make_dispatch_result(
                response="def hello(): print('hi')", task_type="code",
            )
            code = router.generate("Write hello world")
            assert "def hello" in code


class TestReview:
    def test_review_returns_response(self, router):
        with patch.object(router, "_dispatch") as mock:
            mock.return_value = _make_dispatch_result(
                response="HIGH: Missing error handling on line 5",
                task_type="review",
            )
            review = router.review("def foo(): pass")
            assert "HIGH" in review


class TestSummarize:
    def test_summarize_returns_response(self, router):
        with patch.object(router, "_dispatch") as mock:
            mock.return_value = _make_dispatch_result(
                response="The system uses dual GPUs.", task_type="summarize",
            )
            summary = router.summarize("Long text about GPU architecture...")
            assert "GPU" in summary


# ═══════════════════════════════════════════════════════════════════════════════
# §11 — Chain
# ═══════════════════════════════════════════════════════════════════════════════

class TestChain:
    def test_chain_parallel(self, router):
        with patch.object(router, "classify", return_value="code"), \
             patch.object(router, "plan", return_value=["Step 1"]), \
             patch.object(router, "generate", return_value="def foo(): pass"):
            result = router.chain("Build a cache", parallel=True)
            assert result["category"] == "code"
            assert result["steps"] == ["Step 1"]
            assert result["code"] == "def foo(): pass"

    def test_chain_sequential(self, router):
        with patch.object(router, "classify", return_value="plan"), \
             patch.object(router, "plan", return_value=["Research first"]):
            result = router.chain("Research caching strategies", parallel=False)
            assert result["category"] == "plan"
            # Non-code category → no code generation
            assert result["code"] is None

    def test_chain_fix_category_generates_code(self, router):
        with patch.object(router, "classify", return_value="fix"), \
             patch.object(router, "plan", return_value=["Fix the bug"]), \
             patch.object(router, "generate", return_value="patched code"):
            result = router.chain("Fix the login crash", parallel=False)
            assert result["code"] == "patched code"


# ═══════════════════════════════════════════════════════════════════════════════
# §12 — Batch Classify
# ═══════════════════════════════════════════════════════════════════════════════

class TestBatchClassify:
    def test_batch_returns_correct_count(self, router):
        tasks = ["implement X", "test Y", "fix Z", "deploy Q"]
        results = router.batch_classify(tasks)
        assert len(results) == 4

    def test_batch_preserves_order(self, router):
        tasks = ["implement X", "test Y", "fix Z"]
        results = router.batch_classify(tasks)
        assert results[0] == "code"
        assert results[1] == "test"
        assert results[2] == "fix"


# ═══════════════════════════════════════════════════════════════════════════════
# §13 — Dispatch Reduced
# ═══════════════════════════════════════════════════════════════════════════════

class TestDispatchReduced:
    def test_dispatch_reduced_with_short_output(self, router):
        with patch.object(router, "_dispatch") as mock:
            mock.return_value = _make_dispatch_result(
                response="short answer", task_type="code",
            )
            original, reduction = router.dispatch_reduced("code", "test prompt")
            assert reduction is not None
            assert reduction.skipped is True  # "short answer" < 100 tokens

    def test_dispatch_reduced_error_returns_none(self, router):
        with patch.object(router, "_dispatch") as mock:
            mock.return_value = _make_dispatch_result(error="timeout")
            original, reduction = router.dispatch_reduced("code", "test")
            assert reduction is None

    def test_dispatch_reduced_long_output_compresses(self, router):
        long_response = " ".join(["verbose"] * 200)
        call_count = [0]

        def side_effect(model, prompt, max_tokens=300, temperature=0.2, task_type="generic"):
            call_count[0] += 1
            if call_count[0] == 1:
                return _make_dispatch_result(response=long_response, task_type="code")
            return _make_dispatch_result(response="concise summary", task_type="reduce")

        with patch.object(router, "_dispatch", side_effect=side_effect):
            original, reduction = router.dispatch_reduced("code", "generate verbose output")
            assert reduction is not None
            assert reduction.skipped is False


# ═══════════════════════════════════════════════════════════════════════════════
# §14 — Constants
# ═══════════════════════════════════════════════════════════════════════════════

class TestConstants:
    def test_models_mapping(self):
        assert SubagentRouter.MODELS["classify"] == "slate-fast"
        assert SubagentRouter.MODELS["code"] == "slate-coder"
        assert SubagentRouter.MODELS["plan"] == "slate-planner"
        assert SubagentRouter.MODELS["summarize"] == "slate-fast"
        assert SubagentRouter.MODELS["review"] == "slate-coder"

    def test_classify_aliases_complete(self):
        aliases = SubagentRouter.CLASSIFY_ALIASES
        # All 6 output categories should be reachable
        values = set(aliases.values())
        assert values == {"code", "test", "plan", "docs", "fix", "deploy"}

    def test_aliases_are_lowercase(self):
        for key in SubagentRouter.CLASSIFY_ALIASES:
            assert key == key.lower(), f"Alias key '{key}' is not lowercase"

    def test_all_categories_have_multiple_aliases(self):
        by_category = {}
        for key, cat in SubagentRouter.CLASSIFY_ALIASES.items():
            by_category.setdefault(cat, []).append(key)
        for cat, keys in by_category.items():
            assert len(keys) >= 2, f"Category '{cat}' has only {len(keys)} alias(es)"


# ═══════════════════════════════════════════════════════════════════════════════
# §15 — Auto-Warm Integration
# ═══════════════════════════════════════════════════════════════════════════════

class TestAutoWarm:
    def test_auto_warm_default_true(self):
        with patch.object(SubagentRouter, "warm_models", return_value={}):
            r = SubagentRouter(caller="test")
            assert r._auto_warm is True

    def test_auto_warm_false_skips(self):
        r = SubagentRouter(caller="test", auto_warm=False)
        assert r._auto_warm is False

    def test_dispatch_auto_warms_on_first_call(self, router):
        """When auto_warm=True and model not warm, dispatch calls warm_models."""
        router._auto_warm = True
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({
            "response": "code", "eval_count": 2,
            "eval_duration": 100000000, "load_duration": 50000000,
            "prompt_eval_duration": 30000000,
        }).encode("utf-8")
        with patch("urllib.request.urlopen", return_value=mock_resp):
            router._dispatch("slate-fast", "test", task_type="classify")
            assert "slate-fast" in router._warm_models_set
