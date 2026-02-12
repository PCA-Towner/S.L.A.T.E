# test_intensive_benchmark.py

import pytest
from pathlib import Path
import sys
import slate.intensive_benchmark as ib

WORKSPACE = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE))

@pytest.fixture
def backend():
    return UnifiedAIBackend()

@pytest.fixture
def token_counter():
    return TokenCounter()

def test_generate_traffic_data(backend):
    # Test generate_traffic_data function with mock data
    traffic_data = ib.generate_traffic_data(backend, 10)
    assert len(traffic_data) == 10

def test_benchmark_hardware(backend, token_counter):
    # Test benchmark_hardware function with mock backend and token counter
    result = ib.benchmark_hardware(backend, token_counter, "GPU", 5)
    assert isinstance(result, float)

def test_code_gen_tasks():
    # Test CODE_GEN_TASKS list contains expected tasks
    assert len(ib.CODE_GEN_TASKS) == 5
    assert "Write a Python function that implements binary search on a sorted list." in ib.CODE_GEN_TASKS

def test_summarization_tasks():
    # Test SUMMARIZATION_TASKS list contains expected tasks
    assert len(ib.SUMMARIZATION_TASKS) == 4
    assert "Summarize in 2 sentences: SLATE is a local-first AI agent orchestration framework that coordinates multiple AI providers (Ollama, Claude, Gemini, Copilot)" in ib.SUMMARIZATION_TASKS