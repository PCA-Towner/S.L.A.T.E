# test_concurrent_gpu_benchmark.py

import pytest
from slate.concurrent_gpu_benchmark import run_single_task, UnifiedAIBackend

@pytest.fixture
def mock_unified_ai_backend(mocker):
    return mocker.MagicMock(spec=UnifiedAIBackend)

def test_run_single_task_success(mock_unified_ai_backend):
    backend = mock_unified_ai_backend
    model = "test_model"
    task_type = "text-generation"
    prompt = "Test prompt"
    task_id = 1

    result = run_single_task(backend, model, task_type, prompt, task_id)

    assert isinstance(result, dict)
    backend.execute.assert_called_once_with(
        task=prompt,
        provider_override="ollama",
    )

def test_run_single_task_failure(mock_unified_ai_backend):
    backend = mock_unified_ai_backend
    model = "test_model"
    task_type = "text-generation"
    prompt = "Test prompt"
    task_id = 1

    # Mock the execute method to raise an exception
    backend.execute.side_effect = Exception("Test error")

    with pytest.raises(Exception) as exc_info:
        run_single_task(backend, model, task_type, prompt, task_id)

    assert "Test error" in str(exc_info.value)
    assert backend.execute.call_count == 1

def test_run_single_task_no_prompt(mock_unified_ai_backend):
    backend = mock_unified_ai_backend
    model = "test_model"
    task_type = "text-generation"
    prompt = ""
    task_id = 1

    with pytest.raises(ValueError) as exc_info:
        run_single_task(backend, model, task_type, prompt, task_id)

    assert "Prompt cannot be empty" in str(exc_info.value)
    assert backend.execute.call_count == 0