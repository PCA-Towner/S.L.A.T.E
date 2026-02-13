# test_slate_stress_benchmark.py

import pytest
from slate.slate_stress_benchmark import GPUMonitor
import unittest

@pytest.fixture
def mock_client():
    with unittest.mock.patch('slate_core.ollama_client.OllamaClient') as Mock:
        yield Mock.return_value

@pytest.fixture
def gpu_monitor():
    return GPUMonitor()

def test_gpu_monitor_init(gpu_monitor):
    assert hasattr(gpu_monitor, '_samples')
    assert isinstance(gpu_monitor._samples, list)
    assert len(gpu_monitor._samples) == 0

def test_gpu_monitor_summary_empty(gpu_monitor):
    result = gpu_monitor.summary()
    assert result == {}

def test_gpu_monitor_stop(gpu_monitor, monkeypatch):
    # Mock the thread to prevent actual threading behavior
    gpu_monitor._thread = unittest.mock.MagicMock()

    gpu_monitor.stop()
    gpu_monitor._thread.join.assert_called_once_with(timeout=5)