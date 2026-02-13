# tests/test_slate_control_panel.py
# Expanded: 2026-02-11 | Author: Claude Opus 4.6 | Change: Add execute_action, sequence lifecycle, panel state, and error path tests

import pytest
from unittest.mock import patch, MagicMock
import sys
import unittest
from slate.slate_control_panel import (
    ActionState,
    ControlAction,
    ControlPanel,
    CONTROL_ACTIONS,
    GUIDED_SEQUENCES,
)


# ── Existing tests ────────────────────────────────────────────────────

def test_control_action_init():
    action = ControlAction(
        id="test_id",
        label="Test Label",
        description="Test Description",
        command="echo 'Test Command'"
    )
    assert action.id == "test_id"
    assert action.label == "Test Label"
    assert action.description == "Test Description"
    assert action.command == "echo 'Test Command'"
    assert action.state == ActionState.READY
    assert action.last_result is None
    assert action.last_run is None

def test_control_actions_dict():
    actions = CONTROL_ACTIONS["health"]
    assert len(actions) == 3
    assert actions[0].id == "quick_status"
    assert actions[1].id == "full_diagnostics"
    assert actions[2].id == "runtime_check"

def test_action_state_transitions():
    action = ControlAction(id="t", label="T", description="d", command="c")
    assert action.state == ActionState.READY
    for state in [ActionState.RUNNING, ActionState.SUCCESS, ActionState.ERROR]:
        action.state = state
        assert action.state == state

def test_action_state_values():
    assert [s.value for s in ActionState] == ["ready", "running", "success", "error"]

def test_control_action_defaults():
    action = ControlAction(id="a", label="A", description="d", command="c")
    assert action.args == ""
    assert action.category == "general"
    assert action.timeout == 120

def test_all_action_categories_present():
    expected = {"health", "testing", "ai", "workflow", "services", "github"}
    assert expected.issubset(set(CONTROL_ACTIONS.keys()))

def test_guided_sequences_have_steps():
    for seq in GUIDED_SEQUENCES.values():
        assert len(seq["steps"]) > 0


# ── ControlPanel init / state ─────────────────────────────────────────

@pytest.fixture
def panel():
    with patch("slate.slate_control_panel.subprocess.run"), \
         patch.dict("sys.modules", {"httpx": MagicMock()}):
        yield ControlPanel()

def test_panel_actions_populated(panel):
    assert "quick_status" in panel.actions and "run_tests" in panel.actions

def test_panel_initial_state(panel):
    assert panel.current_sequence is None
    assert panel.execution_log == []

def test_get_panel_state_structure(panel):
    with patch.object(panel, "_get_quick_status", return_value={}):
        state = panel.get_panel_state()
    assert "categories" in state and "sequences" in state

def test_action_to_dict(panel):
    d = panel._action_to_dict(panel.actions["quick_status"])
    assert d["id"] == "quick_status" and d["state"] == "ready"


# ── execute_action (async) ────────────────────────────────────────────

@pytest.mark.asyncio
async def test_execute_action_unknown():
    """Executing unknown action returns error."""
    with patch("slate.slate_control_panel.subprocess.run"):
        p = ControlPanel()
        result = await p.execute_action("nonexistent_action_xyz")
    assert result["success"] is False
    assert "unknown" in result["error"].lower()

@pytest.mark.asyncio
async def test_execute_action_slate_script_success():
    """Executing a SLATE script action sets state to SUCCESS on returncode 0."""
    mock_result = MagicMock(returncode=0, stdout="All systems go", stderr="")
    with patch("slate.slate_control_panel.subprocess.run", return_value=mock_result):
        p = ControlPanel()
        result = await p.execute_action("quick_status")
    assert result["success"] is True
    assert p.actions["quick_status"].state == ActionState.SUCCESS
    assert len(p.execution_log) == 1

@pytest.mark.asyncio
async def test_execute_action_script_failure():
    """Executing a failing script sets state to ERROR."""
    mock_result = MagicMock(returncode=1, stdout="", stderr="crash")
    with patch("slate.slate_control_panel.subprocess.run", return_value=mock_result):
        p = ControlPanel()
        result = await p.execute_action("quick_status")
    assert result["success"] is False
    assert p.actions["quick_status"].state == ActionState.ERROR

@pytest.mark.asyncio
async def test_execute_action_timeout():
    """Subprocess timeout is handled gracefully."""
    import subprocess
    with patch("slate.slate_control_panel.subprocess.run",
               side_effect=subprocess.TimeoutExpired(cmd="x", timeout=30)):
        p = ControlPanel()
        result = await p.execute_action("quick_status")
    assert result["success"] is False
    assert p.actions["quick_status"].state == ActionState.ERROR


# ── Sequence lifecycle ────────────────────────────────────────────────

def test_start_sequence_success(panel):
    result = panel.start_sequence("first_time_setup")
    assert result["success"] is True
    assert panel.current_sequence == "first_time_setup"
    assert panel.sequence_step == 0
    assert result["total_steps"] == len(GUIDED_SEQUENCES["first_time_setup"]["steps"])

def test_start_sequence_unknown(panel):
    result = panel.start_sequence("nonexistent_sequence")
    assert result["success"] is False
    assert "unknown" in result["error"].lower()

def test_advance_sequence(panel):
    panel.start_sequence("pre_commit_check")
    result = panel.advance_sequence()
    assert result["success"] is True
    assert panel.sequence_step == 1

def test_advance_sequence_to_completion(panel):
    panel.start_sequence("pre_commit_check")
    total = len(GUIDED_SEQUENCES["pre_commit_check"]["steps"])
    for _ in range(total):
        result = panel.advance_sequence()
    assert result["complete"] is True
    assert panel.current_sequence is None

def test_advance_sequence_no_active(panel):
    result = panel.advance_sequence()
    assert result["success"] is False
    assert "no sequence" in result["error"].lower()

def test_cancel_sequence(panel):
    panel.start_sequence("first_time_setup")
    result = panel.cancel_sequence()
    assert result["success"] is True
    assert panel.current_sequence is None
    assert panel.sequence_step == 0


# ── _get_quick_status with mocked externals ───────────────────────────

def test_get_quick_status_all_offline():
    """When all services are unreachable, status reports offline/unknown."""
    httpx_mock = MagicMock()
    httpx_mock.get.side_effect = Exception("connection refused")
    with patch.dict("sys.modules", {"httpx": httpx_mock}), \
         patch("slate.slate_control_panel.subprocess.run", side_effect=Exception("no nvidia-smi")):
        p = ControlPanel()
        status = p._get_quick_status()
    assert status["dashboard"] == "offline"
    assert status["ollama"] == "offline"
    assert status["gpu_available"] is False