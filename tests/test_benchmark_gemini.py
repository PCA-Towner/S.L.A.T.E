# test_benchmark_gemini.py

import pytest
from pathlib import Path
import sys
import json
import time
from unittest.mock import patch
from slate.benchmark_gemini import call_ollama, call_gemini

WORKSPACE = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE))

@pytest.fixture
def mock_time():
    with patch('time.time') as mock_time:
        yield mock_time

def test_call_ollama_valid_input(mock_time):
    prompt = "Hello, how are you?"
    expected_response = {"created_at": time.time(), "response": {"choices": [{"text": "\n\nHello! I'm good, thank you."}]}}  # Replace with actual response
    mock_time.return_value = 1679528360.0

    assert call_ollama(prompt) == expected_response

def test_call_gemini_valid_input(mock_time):
    prompt = "Hello, how are you?"
    expected_response = {"created_at": time.time(), "response": {"choices": [{"text": "\n\nHello! I'm good, thank you."}]}}  # Replace with actual response
    mock_time.return_value = 1679528360.0

    assert call_gemini(prompt) == expected_response

def test_call_gemini_model_name_input(mock_time):
    prompt = "Hello, how are you?"
    model_name = "slate-fast:latest"
    expected_response = {"created_at": time.time(), "response": {"choices": [{"text": "\n\nHello! I'm good, thank you."}]}}  # Replace with actual response
    mock_time.return_value = 1679528360.0

    assert call_gemini(prompt, model_name) == expected_response