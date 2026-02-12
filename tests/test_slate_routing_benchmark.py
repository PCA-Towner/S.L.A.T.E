# test_slate_routing_benchmark.py

import pytest
from slate.slate_routing_benchmark import OllamaClient

def test_is_running_true():
    client = OllamaClient(base_url="http://127.0.0.1:11434")
    assert client.is_running() == True

def test_is_running_false():
    class MockOllamaClient(OllamaClient):
        def _request(self, path, timeout=5):
            raise Exception()
    client = MockOllamaClient(base_url="http://mock:11434")
    assert client.is_running() == False

def test_invalid_base_url():
    with pytest.raises(Exception):
        OllamaClient(base_url="invalid_url")