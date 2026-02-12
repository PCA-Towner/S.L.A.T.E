# test_test_slate_gpu_worker.py

import pytest
from slate.slate_gpu_worker import generate_test_for_module, batch_generate_tests

def test_generate_test_for_module():
    # Arrange
    client = MagicMock()
    module = {'module': 'test_module', 'header': '# Test header\n'}
    expected_output = {
        'module': 'test_module',
        'header': '# Test header\n',
        'tests': []
    }

    # Act
    result = generate_test_for_module(client, module)

    # Assert
    assert result == expected_output

def test_batch_generate_tests_max_modules():
    # Arrange
    max_modules = 5
    expected_results_length = min(max_modules, len(untested))

    # Act
    results = batch_generate_tests(max_modules)

    # Assert
    assert len(results) == expected_results_length

def test_batch_generate_tests_offline_client():
    # Arrange
    with patch('slate.slate_gpu_worker.OllamaClient') as MockOllamaClient:
        MockOllamaClient.return_value.is_running.return_value = False

        # Act
        results = batch_generate_tests()

        # Assert
        assert "error" in results
        assert results["error"] == "Ollama offline"