# test_slate_parallel_benchmark.py

import pytest
from slate.slate_parallel_benchmark import run_inference_task, monitor_gpus, run_parallel_benchmark
from typing import Dict, List
import time
import threading
from slate.gpu_manager import GPUManager

@pytest.fixture
def mock_time(monkeypatch):
    class MockTime:
        def __init__(self):
            self.value = 0

        def time(self):
            result = self.value
            self.value += 1
            return result

    monkeypatch.setattr(time, 'time', MockTime().time)

def test_run_inference_task():
    task_id = 1
    model = "slate-planner"
    prompt = "Test prompt"

    with pytest.raises(NotImplementedError):
        run_inference_task(task_id, model, prompt)

def test_monitor_gpus(caplog, mock_time):
    stop_event = threading.Event()
    gpu_mgr = GPUManager()

    # Mock GPU status
    def mock_get_gpu_status():
        return [{'utilization_pct': 50, 'memory_used_mb': 1024}, {'utilization_pct': 60, 'memory_used_mb': 2048}]

    gpu_mgr.get_gpu_status = mock_get_gpu_status

    stats = monitor_gpus(stop_event, gpu_mgr)

    assert len(stats) == 1
    assert stats[0]['gpu0_util'] == 50
    assert stats[0]['gpu1_util'] == 60
    assert stats[0]['gpu0_mem'] == 1024
    assert stats[0]['gpu1_mem'] == 2048

def test_run_parallel_benchmark(caplog):
    concurrency = 4
    model = "slate-planner"

    run_parallel_benchmark(concurrency, model)

    # Check if the info message was logged
    assert f"Starting Parallel Benchmark: {concurrency} threads, model={model}" in caplog.text