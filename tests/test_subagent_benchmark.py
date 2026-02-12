# test_subagent_benchmark.py

import pytest
from slate.subagent_benchmark import benchmark_subagent

@pytest.fixture
def mock_response():
    # Mock response data for testing purposes
    return {
        "model": "test_model",
        "elapsed_s": 0.5,
        "tokens": 100,
        "tok_per_s": 200,
        "pure_tok_per_s": 180,
        "load_duration_s": 0.1,
        "prompt_eval_s": 0.2,
        "eval_duration_s": 0.3,
        "response": "test_response"
    }

def test_benchmark_subagent_valid_input(mock_response):
    # Test with valid input
    result = benchmark_subagent("test_model", "test_prompt")
    assert result == mock_response

def test_benchmark_subagent_invalid_model():
    # Test with invalid model name
    with pytest.raises(Exception):  # Replace Exception with the expected exception type if known
        benchmark_subagent("invalid_model", "test_prompt")

def test_benchmark_subagent_empty_prompt():
    # Test with empty prompt
    result = benchmark_subagent("test_model", "")
    assert result["response"] == ""