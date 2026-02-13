# Modified: 2026-02-13T12:00:00Z | Author: COPILOT | Change: Rewrite tests — mock all HTTP calls to prevent hanging on Windows
"""Tests for slate_mermaid module — detect_system_state and diagram generation."""
import unittest

from unittest.mock import patch, MagicMock
import json

from slate.slate_mermaid import detect_system_state


@patch("slate.slate_mermaid.urllib.request.urlopen")
@patch("slate.slate_mermaid.subprocess.run")
def test_detect_system_state_basic(mock_run, mock_urlopen):
    """Test that detect_system_state returns expected keys with mocked network."""
    # Mock subprocess (nvidia-smi) to return no GPUs
    mock_run.return_value = MagicMock(stdout="", returncode=1)
    # Mock urlopen to raise (all services offline)
    mock_urlopen.side_effect = ConnectionRefusedError("mocked")

    state = detect_system_state()

    assert isinstance(state, dict)
    assert "timestamp" in state
    assert "python_version" in state
    assert "gpus" in state
    assert "services" in state
    assert "ollama_models" in state
    assert "modules" in state
    assert "tasks" in state
    assert "runner" in state


@patch("slate.slate_mermaid.urllib.request.urlopen")
@patch("slate.slate_mermaid.subprocess.run")
def test_detect_services_all_offline(mock_run, mock_urlopen):
    """All services offline when urlopen raises."""
    mock_run.return_value = MagicMock(stdout="", returncode=1)
    mock_urlopen.side_effect = ConnectionRefusedError("mocked")

    state = detect_system_state()

    for svc in ["ollama", "dashboard", "foundry", "lmstudio", "chromadb"]:
        assert state["services"][svc]["status"] == "offline"


@patch("slate.slate_mermaid.urllib.request.urlopen")
@patch("slate.slate_mermaid.subprocess.run")
def test_detect_services_online(mock_run, mock_urlopen):
    """Services detected as online when urlopen succeeds."""
    mock_run.return_value = MagicMock(stdout="", returncode=1)

    # First 5 calls are service checks (succeed), 6th is ollama models
    service_resp = MagicMock()
    service_resp.read.return_value = b'{"ok": true}'
    service_resp.__enter__ = lambda s: s
    service_resp.__exit__ = MagicMock(return_value=False)

    ollama_resp = MagicMock()
    ollama_resp.read.return_value = json.dumps(
        {"models": [{"name": "test-model"}]}
    ).encode()
    ollama_resp.__enter__ = lambda s: s
    ollama_resp.__exit__ = MagicMock(return_value=False)

    mock_urlopen.side_effect = [service_resp] * 5 + [ollama_resp]

    state = detect_system_state()

    for svc in ["ollama", "dashboard", "foundry", "lmstudio", "chromadb"]:
        assert state["services"][svc]["status"] == "online"
    assert "test-model" in state["ollama_models"]


@patch("slate.slate_mermaid.urllib.request.urlopen")
@patch("slate.slate_mermaid.subprocess.run")
def test_detect_gpus(mock_run, mock_urlopen):
    """GPU detection via nvidia-smi mock."""
    mock_run.return_value = MagicMock(
        stdout="RTX 5070 Ti, 16384, 2048, 15\n",
        returncode=0,
    )
    mock_urlopen.side_effect = ConnectionRefusedError("mocked")

    state = detect_system_state()

    assert len(state["gpus"]) == 1
    assert state["gpus"][0]["name"] == "RTX 5070 Ti"
    assert state["gpus"][0]["vram_total"] == 16384


@patch("slate.slate_mermaid.urllib.request.urlopen")
@patch("slate.slate_mermaid.subprocess.run")
def test_timestamp_present(mock_run, mock_urlopen):
    """Timestamp is an ISO-format string."""
    mock_run.return_value = MagicMock(stdout="", returncode=1)
    mock_urlopen.side_effect = ConnectionRefusedError("mocked")

    state = detect_system_state()

    assert isinstance(state["timestamp"], str)
    assert "T" in state["timestamp"]  # ISO format has T separator
