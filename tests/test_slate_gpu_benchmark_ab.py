# test_slate_gpu_benchmark_ab.py

import pytest
from unittest.mock import patch, MagicMock
import json
import urllib.request
import os
import subprocess
import time
import logging
from slate.slate_gpu_benchmark_ab import ollama_request, start_ollama, get_gpu_status

@pytest.fixture(autouse=True)
def mock_env(mocker):
    mocker.patch.dict(os.environ, clear=True)

def test_ollama_request_with_data():
    with patch('urllib.request.urlopen') as mock_urlopen:
        data = {"key": "value"}
        ollama_request("/api/version", data=data)
        mock_urlopen.assert_called_once_with(
            ANY,
            data=ANY,
            headers={"Content-Type": "application/json"},
            timeout=300
        )

def test_ollama_request_without_data():
    with patch('urllib.request.urlopen') as mock_urlopen:
        ollama_request("/api/version")
        mock_urlopen.assert_called_once_with(
            ANY,
            headers=None,
            timeout=300
        )

def test_start_ollama_single_gpu():
    with patch('subprocess.Popen') as mock_popen, \
         patch.dict(os.environ, {"CUDA_VISIBLE_DEVICES": "0"}):
        start_ollama(single_gpu=True)
        mock_popen.assert_called_once_with(
            ANY,
            env={"CUDA_VISIBLE_DEVICES": "0"},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

def test_start_ollama_spread():
    with patch('subprocess.Popen') as mock_popen:
        start_ollama(spread=True)
        mock_popen.assert_called_once_with(
            ANY,
            env={"CUDA_VISIBLE_DEVICES": "0,1", "OLLAMA_SCHED_SPREAD": "1"},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

def test_get_gpu_status():
    mock_output = "GPU-0\nUtilization  : 50%\nMemory Used  : 60%\nTemperature  : 70°C\n"
    with patch('subprocess.run') as mock_run:
        mock_run.return_value.stdout.strip.return_value.split.return_value.__iter__.return_value = iter([mock_output])
        result = get_gpu_status()
        assert result == [
            {"index": 0, "util": "50%", "mem": "60%", "temp": "70°C"}
        ]