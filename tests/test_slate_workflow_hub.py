# Modified: 2026-02-11T03:30:00Z | Author: COPILOT | Change: Add Ollama availability skip markers for CI stability
# Modified: 2026-02-10T12:00:00Z | Author: COPILOT | Change: Fix model assertion to handle fallback when preferred model not available
# tests/test_slate_workflow_hub.py

import pytest
from slate.slate_workflow_hub import OllamaClient, MODEL_MAP

def _ollama_available():
    """Check if Ollama is reachable for integration tests."""
    try:
        client = OllamaClient()
        return client.available
    except Exception:
        return False

_skip_no_ollama = pytest.mark.skipif(
    not _ollama_available(),
    reason="Ollama not available — skip live integration test"
)

@_skip_no_ollama
def test_ollama_client_available():
    client = OllamaClient()
    assert client.available is True
    assert client.models != []

@_skip_no_ollama
def test_ollama_client_resolve_model():
    client = OllamaClient()
    task_type = "docs"
    model = client.resolve_model(task_type)
    # Model resolution may fall back if preferred model not loaded
    preferred = MODEL_MAP["docs"]
    if any(preferred in m for m in client.models):
        assert model == preferred
    else:
        # Falls back to another available model — just verify it resolved
        assert model is not None
        assert model in client.models or any(model in m for m in client.models)

    task_type = "unknown"
    model = client.resolve_model(task_type)
    fallback = MODEL_MAP["fallback"]
    if any(fallback in m for m in client.models):
        assert model == fallback
    else:
        assert model is not None

@_skip_no_ollama
def test_ollama_client_warmup():
    client = OllamaClient()
    result = client.warmup("fast")
    assert result is True