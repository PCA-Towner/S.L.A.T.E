# test_slate_gemini.py

import pytest
from pathlib import Path
from slate.slate_gemini import GeminiClient, WORKSPACE_ROOT

@pytest.fixture
def gemini_client():
    return GeminiClient()

def test_available_without_api_key(gemini_client):
    assert not gemini_client.available

def test_available_with_api_key(gemini_client):
    gemini_client._api_key = "fake_api_key"
    assert gemini_client.available

def test_ok_property(gemini_client):
    # Set error and content for testing
    gemini_client.error = None
    gemini_client.content = "Test Content"

    assert gemini_client.ok is True

    gemini_client.error = "Error Message"
    assert gemini_client.ok is False

    gemini_client.content = None
    assert gemini_client.ok is False