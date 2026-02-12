# test_slate_gpu_perf_analysis.py

import pytest
from slate.slate_gpu_perf_analysis import ollama_request, get_gpu_status

def test_ollama_request_success():
    path = "/generate"
    data = {"prompt": "Hello, world!"}
    response = ollama_request(path, data)
    assert "error" not in response
    assert "choices" in response

def test_ollama_request_failure():
    path = "/nonexistent"
    response = ollama_request(path)
    assert response == {"error": "Internal server error"}

def test_get_gpu_status_success():
    gpus = get_gpu_status()
    assert isinstance(gpus, list)
    for gpu in gpus:
        assert isinstance(gpu["index"], int)
        assert isinstance(gpu["util_pct"], int)
        assert isinstance(gpu["mem_used_mb"], int)
        assert isinstance(gpu["temp_c"], int)
        assert isinstance(gpu["power_w"], float)

def test_get_gpu_status_failure():
    with pytest.raises(Exception):
        get_gpu_status(raise_exception=True)