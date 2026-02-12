# test_subagent_router.py

import pytest
from slate.subagent_router import ReductionResult, SubagentRouter

def test_reduction_result_tokens_saved():
    rr = ReductionResult(original="hello", compressed="hi", original_tokens=5, compressed_tokens=2)
    assert rr.tokens_saved() == 3

def test_reduction_result_savings_pct():
    rr = ReductionResult(original="hello", compressed="hi", original_tokens=5, compressed_tokens=2)
    assert round(rr.savings_pct(), 1) == 60.0
    rr = ReductionResult(original="", compressed="hi", original_tokens=0, compressed_tokens=3)
    assert round(rr.savings_pct(), 1) == 0.0

def test_subagent_router_warm_models():
    sr = SubagentRouter(MODELS={"a": "A", "b": "B"})
    times = sr.warm_models(["A", "C"])
    assert set(times.keys()) == {"A"}
    assert times["A"] == 0.0