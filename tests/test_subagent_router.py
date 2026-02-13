# test_subagent_router.py
# Modified: 2026-02-12T22:30:00Z | Author: COPILOT | Change: Fix ReductionResult to include required fields, properties not methods, SubagentRouter init signature

import pytest
from slate.subagent_router import ReductionResult, SubagentRouter

def test_reduction_result_tokens_saved():
    rr = ReductionResult(original="hello", compressed="hi", original_tokens=5,
                         compressed_tokens=2, reduction_ratio=0.4, overhead_ms=1.0)
    assert rr.tokens_saved == 3

def test_reduction_result_savings_pct():
    rr = ReductionResult(original="hello", compressed="hi", original_tokens=5,
                         compressed_tokens=2, reduction_ratio=0.4, overhead_ms=1.0)
    assert round(rr.savings_pct, 1) == 60.0
    rr = ReductionResult(original="", compressed="hi", original_tokens=0,
                         compressed_tokens=3, reduction_ratio=1.0, overhead_ms=0.0)
    assert round(rr.savings_pct, 1) == 0.0

def test_subagent_router_warm_models():
    sr = SubagentRouter(caller="test", auto_warm=False)
    # Pre-mark a model as warm to test idempotency
    sr._warm_models_set.add("A")
    times = sr.warm_models(["A"])
    assert "A" in times
    assert times["A"] == 0.0