# Modified: 2026-02-10T12:00:00Z | Author: COPILOT | Change: Add ollama skip marker for tests requiring live inference
# test_slate_control_intelligence.py

import pytest
import urllib.request
import json
from slate.slate_control_intelligence import SlateControlIntelligence


def _ollama_has_models() -> bool:
    """Check if Ollama has the slate-fast model loaded."""
    try:
        req = urllib.request.Request("http://127.0.0.1:11434/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read())
            models = [m.get("name", "") for m in data.get("models", [])]
            return any("slate-fast" in m for m in models)
    except Exception:
        return False


requires_ollama_models = pytest.mark.skipif(
    not _ollama_has_models(),
    reason="Ollama not running or no models loaded"
)


@pytest.fixture
def sci():
    return SlateControlIntelligence()

@requires_ollama_models
def test_pre_flight(sci):
    state = {"system_state": "Nominal"}
    prompt = sci.PROMPTS["pre-flight"].format(state=state)
    response = sci._ollama_generate(prompt)
    assert response is not None
    assert len(response) > 0

@requires_ollama_models
def test_post_action(sci):
    action = "Launch"
    output = "Success"
    prompt = sci.PROMPTS["post-action"].format(action=action, output=output)
    response = sci._ollama_generate(prompt)
    assert response is not None
    assert len(response) > 0

@requires_ollama_models
def test_error_recovery(sci):
    action = "Launch"
    error = "Insufficient fuel"
    prompt = sci.PROMPTS["error-recovery"].format(action=action, error=error)
    response = sci._ollama_generate(prompt)
    assert response is not None
    assert len(response) > 0

@requires_ollama_models
def test_smart_order(sci):
    controls = ["Launch", "Abort", "Retarget"]
    history = [{"action": "Launch"}, {"action": "Abort"}]
    prompt = sci.PROMPTS["smart-order"].format(controls=controls, history=history)
    response = sci._ollama_generate(prompt)
    assert response is not None
    assert len(response) > 0
    # Strip markdown code fences if present (LLMs often wrap JSON in ```)
    cleaned = response.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]  # Remove first ``` line
    if cleaned.endswith("```"):
        cleaned = cleaned.rsplit("```", 1)[0]
    cleaned = cleaned.strip()
    assert cleaned.startswith("[")
    assert cleaned.endswith("]")