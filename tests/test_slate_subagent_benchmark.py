# test_slate_subagent_benchmark.py

import pytest
from pathlib import Path
from slate.slate_subagent_benchmark import WORKSPACE_ROOT, OLLAMA_URL, BENCHMARK_TASKS

@pytest.fixture
def benchmark_tasks():
    return BENCHMARK_TASKS

def test_task_prompt_length(benchmark_tasks):
    for task in benchmark_tasks:
        assert len(task["prompt"]) > 0, f"Prompt is empty for task {task['id']}"

def test_task_expected_contains(benchmark_tasks):
    for task in benchmark_tasks:
        assert isinstance(task["expected_contains"], list), f"Expected contains must be a list for task {task['id']}"
        assert len(task["expected_contains"]) > 0, f"No expected contains provided for task {task['id']}"

def test_task_max_tokens(benchmark_tasks):
    for task in benchmark_tasks:
        assert isinstance(task["max_tokens"], int), f"Max tokens must be an integer for task {task['id']}"
        assert task["max_tokens"] > 0, f"Max tokens cannot be zero or negative for task {task['id']}"

def test_ollama_url():
    assert OLLAMA_URL == "http://127.0.0.1:11434", "OLLAMA_URL should be 'http://127.0.0.1:11434'"