# test_humaneval_evaluator.py

import pytest
from slate.humaneval_evaluator import load_solutions, run_solution_with_tests, run_base_tests

def test_load_solutions():
    solutions = load_solutions("path/to/solutions.jsonl")
    assert isinstance(solutions, dict)
    assert "task_id" in solutions
    assert isinstance(solutions["task_id"], str)

def test_run_solution_with_tests():
    result = run_solution_with_tests(
        prompt="Test prompt",
        completion="Test completion",
        test_code="assert True",
        entry_point="execute"
    )
    assert isinstance(result, dict)
    assert "pass" in result
    assert "runtime_s" in result

def test_run_base_tests():
    result = run_base_tests(
        prompt="Test prompt",
        completion="Test completion",
        test_code="assert True",
        entry_point="execute"
    )
    assert isinstance(result, dict)
    assert "pass" in result
    assert "runtime_s" in result