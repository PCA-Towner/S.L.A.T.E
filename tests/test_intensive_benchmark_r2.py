# test_intensive_benchmark_r2.py

import pytest
from pathlib import Path
import sys
from slate.intensive_benchmark_r2 import MAX_TOKENS, EXTENDED_CLASSIFICATION, UnifiedAIBackend

WORKSPACE = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE))

@pytest.fixture
def backend():
    return UnifiedAIBackend()

def test_max_tokens():
    assert MAX_TOKENS == 2048

def test_extended_classification_prompt_length(backend):
    prompt = EXTENDED_CLASSIFICATION[0]
    response = backend.generate(prompt, max_tokens=MAX_TOKENS)
    assert len(response) <= MAX_TOKENS

def test_unified_ai_backend_generation(backend):
    prompt = "Translate 'Hello, World!' to French."
    response = backend.generate(prompt, max_tokens=MAX_TOKENS)
    assert "Bonjour, le monde!" in response