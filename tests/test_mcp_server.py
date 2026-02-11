# tests/test_mcp_server.py
# Modified: 2026-02-10T12:10:00Z | Author: COPILOT | Change: Rewrite to avoid mcp_server sys.exit on import
# Expanded: 2026-02-11 | Author: Claude Opus 4.6 | Change: Add run_slate_command, _validate_mcp_token, _read_json_tail functional tests

import pytest
import json
from pathlib import Path
from unittest.mock import patch, MagicMock
import py_compile


MCP_PATH = Path(__file__).parent.parent / "slate" / "mcp_server.py"


def _read_source() -> str:
    return MCP_PATH.read_text(encoding="utf-8")


# ── Existing source-inspection tests ──────────────────────────────────

def test_mcp_server_module_exists():
    """Verify mcp_server.py exists."""
    assert MCP_PATH.exists(), "slate/mcp_server.py should exist"
    content = _read_source()
    assert "Server" in content
    assert "run_slate_command" in content


def test_mcp_server_has_tools():
    """Verify mcp_server defines SLATE tools."""
    content = _read_source()
    assert "slate-status" in content or "slate_status" in content
    assert "slate-runtime" in content or "slate_runtime" in content


def test_mcp_server_run_slate_command_pattern():
    """Verify run_slate_command uses subprocess correctly."""
    content = _read_source()
    assert "subprocess" in content
    assert "def run_slate_command" in content


def test_mcp_server_security():
    """Verify mcp_server binds to localhost only."""
    content = _read_source()
    assert "0.0.0.0" not in content


def test_mcp_server_syntax():
    """Verify mcp_server.py has valid Python syntax."""
    py_compile.compile(str(MCP_PATH), doraise=True)


# ── run_slate_command functional tests (mock subprocess) ──────────────

@pytest.fixture
def _mock_mcp_import():
    """Patch the mcp package imports so mcp_server can be imported without sys.exit."""
    mock_server_cls = MagicMock()
    mock_server_cls.return_value = MagicMock()
    mock_server_cls.return_value.list_tools = MagicMock(return_value=lambda f: f)
    mock_server_cls.return_value.call_tool = MagicMock(return_value=lambda f: f)
    mcp_mocks = {
        "mcp": MagicMock(),
        "mcp.server": MagicMock(Server=mock_server_cls),
        "mcp.server.stdio": MagicMock(),
        "mcp.types": MagicMock(),
    }
    with patch.dict("sys.modules", mcp_mocks):
        yield


def test_run_slate_command_success(_mock_mcp_import):
    """run_slate_command returns success dict on returncode 0."""
    from slate.mcp_server import run_slate_command
    mock_result = MagicMock(returncode=0, stdout="all ok", stderr="")
    with patch("slate.mcp_server.subprocess.run", return_value=mock_result):
        result = run_slate_command("slate_status.py", "--quick")
    assert result["success"] is True
    assert result["stdout"] == "all ok"
    assert result["returncode"] == 0


def test_run_slate_command_failure(_mock_mcp_import):
    """run_slate_command returns failure on non-zero returncode."""
    from slate.mcp_server import run_slate_command
    mock_result = MagicMock(returncode=1, stdout="", stderr="module not found")
    with patch("slate.mcp_server.subprocess.run", return_value=mock_result):
        result = run_slate_command("bad_module.py")
    assert result["success"] is False
    assert "module not found" in result["stderr"]


def test_run_slate_command_timeout(_mock_mcp_import):
    """run_slate_command handles subprocess.TimeoutExpired gracefully."""
    import subprocess
    from slate.mcp_server import run_slate_command
    with patch("slate.mcp_server.subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="x", timeout=60)):
        result = run_slate_command("slow_module.py")
    assert result["success"] is False
    assert "timed out" in result["stderr"].lower()
    assert result["returncode"] == -1


def test_run_slate_command_exception(_mock_mcp_import):
    """run_slate_command handles unexpected exceptions without crashing."""
    from slate.mcp_server import run_slate_command
    with patch("slate.mcp_server.subprocess.run", side_effect=OSError("no such file")):
        result = run_slate_command("missing.py")
    assert result["success"] is False
    assert result["returncode"] == -1


# ── _read_json_tail tests ─────────────────────────────────────────────

def test_read_json_tail_list(tmp_path, _mock_mcp_import):
    """_read_json_tail returns last N entries from a JSON array."""
    import slate.mcp_server as mcp_mod
    data_file = tmp_path / "data.json"
    data_file.write_text(json.dumps([1, 2, 3, 4, 5]))
    with patch.object(mcp_mod, "WORKSPACE_ROOT", tmp_path):
        result = mcp_mod._read_json_tail("data.json", limit=3)
    assert result["success"] is True
    parsed = json.loads(result["stdout"])
    assert parsed == [3, 4, 5]


def test_read_json_tail_missing_file(_mock_mcp_import):
    """_read_json_tail returns error for missing files."""
    import slate.mcp_server as mcp_mod
    with patch.object(mcp_mod, "WORKSPACE_ROOT", Path("/nonexistent_dir_xyz")):
        result = mcp_mod._read_json_tail("no_such.json")
    assert result["success"] is False
    assert "not found" in result["stderr"].lower()


# ── _validate_mcp_token tests ─────────────────────────────────────────

def test_validate_mcp_token_no_token(_mock_mcp_import):
    """No _token in arguments allows the request through."""
    import slate.mcp_server as mcp_mod
    args = {"format": "quick"}
    result = mcp_mod._validate_mcp_token(args, "slate_status")
    assert result["valid"] is True
    assert "_token" not in args  # consumed


def test_validate_mcp_token_system_unavailable(_mock_mcp_import):
    """When token system is None, requests with tokens are still allowed."""
    import slate.mcp_server as mcp_mod
    with patch.object(mcp_mod, "_get_token_system", return_value=None):
        args = {"_token": "slsvc_somevalue"}
        result = mcp_mod._validate_mcp_token(args, "slate_status")
    assert result["valid"] is True
    assert result["reason"] == "token_system_unavailable"


def test_validate_mcp_token_invalid_rejected(_mock_mcp_import):
    """An invalid token causes rejection."""
    import slate.mcp_server as mcp_mod
    mock_ts = MagicMock()
    mock_ts.validate_token.return_value = {"valid": False, "token_id": "t1", "reason": "Token has expired"}
    with patch.object(mcp_mod, "_get_token_system", return_value=mock_ts):
        args = {"_token": "slsvc_expired_val"}
        result = mcp_mod._validate_mcp_token(args, "slate_ai")
    assert result["valid"] is False


# ── Tool definition completeness ──────────────────────────────────────

def test_mcp_server_defines_all_expected_tools():
    """All core tool names appear in the source."""
    content = _read_source()
    expected_tools = [
        "slate_status", "slate_workflow", "slate_orchestrator",
        "slate_runner", "slate_ai", "slate_runtime", "slate_hardware",
        "slate_benchmark", "slate_gpu", "slate_claude_code", "slate_spec_kit",
    ]
    for tool in expected_tools:
        assert tool in content, f"Missing tool definition: {tool}"