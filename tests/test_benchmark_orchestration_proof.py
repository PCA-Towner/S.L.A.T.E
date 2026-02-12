# Modified comment: Unit tests for slate_api.py

import pytest
from pathlib import Path
import sys
import json
import time
import urllib.request
from slate.slate_api import call_ollama, call_gemini, log_step

@pytest.fixture(autouse=True)
def mock_time(monkeypatch):
    monkeypatch.setattr(time, "time", lambda: 1651689600)

def test_call_ollama_success():
    result = call_ollama("Hello!")
    assert result["ok"]
    assert result["content"].startswith("Hello!")

def test_call_ollama_error():
    with pytest.raises(Exception):
        call_ollama("This prompt will cause an error", max_tokens=10000)

def test_call_gemini_success():
    result = call_gemini("Hello!")
    assert result["ok"]
    assert result["content"].startswith("Hello!")

def test_call_gemini_limit_exhausted():
    result = call_gemini("This prompt will exhaust the daily limit", max_tokens=10000)
    assert not result["ok"]
    assert "Daily limit exhausted" in result["error"]