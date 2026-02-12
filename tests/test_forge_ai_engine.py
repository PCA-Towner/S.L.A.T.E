# test_forge_ai_engine.py

import pytest
from slate.forge_ai_engine import get_backend, InferenceResult, PermissionGate

def test_get_backend():
    assert callable(get_backend)

def test_InferenceResult():
    result = InferenceResult("test", {"key": "value"})
    assert isinstance(result, tuple)
    assert len(result) == 2
    assert result[0] == "test"
    assert result[1]["key"] == "value"

@pytest.mark.skipif(PermissionGate is None, reason="PermissionGate not available")
def test_PermissionGate():
    gate = PermissionGate()
    assert isinstance(gate, PermissionGate)