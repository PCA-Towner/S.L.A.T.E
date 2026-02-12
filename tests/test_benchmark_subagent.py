# test_benchmark_subagent.py

import pytest
from pathlib import Path
import sys
import json
sys.path.insert(0, str(Path(__file__).parent.parent))
import slate.benchmark_subagent as benchmark_subagent

def test_call_ollama_valid_input():
    prompt = "Test prompt"
    system = "Test system"
    model = "test_model"
    max_tokens = 1024
    timeout = 60

    result = benchmark_subagent.call_ollama(prompt, system, model, max_tokens, timeout)

    assert 'choices' in result
    assert len(result['choices'][0]['text']) > 0

def test_call_ollama_invalid_input():
    with pytest.raises(TypeError):
        benchmark_subagent.call_ollama(None)

def test_call_gemini_valid_input():
    prompt = "Test prompt"
    system = "Test system"
    model = "test_model"

    result = benchmark_subagent.call_gemini(prompt, system, model)

    assert 'candidates' in result
    assert len(result['candidates'][0]['content']) > 0

def test_call_gemini_invalid_input():
    with pytest.raises(TypeError):
        benchmark_subagent.call_gemini(None)