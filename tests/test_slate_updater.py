# test_slate_updater.py

import pytest
from pathlib import Path
from slate.slate_updater import _run, _cmd_exists, _get_python, _get_pip

@pytest.fixture
def mock_path(tmp_path):
    yield tmp_path / "mock_file.txt"

@pytest.mark.parametrize("cmd, expected_returncode", [
    ([], 1),
    (["ls"], 0 if Path("ls").exists() else 1),
])
def test_run(cmd, expected_returncode, capsys):
    result = _run(cmd)
    assert result.returncode == expected_returncode
    if expected_returncode != 0:
        assert "Internal server error" in result.stderr

@pytest.mark.parametrize("cmd", [
    "ls",
    "false_command",
])
def test_cmd_exists(cmd):
    assert _cmd_exists(cmd) == (Path(cmd).exists() or Path(cmd + ".exe").exists())

@pytest.fixture
def mock_venv(tmp_path):
    venv = tmp_path / ".venv"
    venv.mkdir()
    return venv

def test_get_python(mock_venv, monkeypatch):
    monkeypatch.setenv("WORKSPACE_ROOT", str(mock_venv))
    assert _get_python() == mock_venv / "Scripts" / "python.exe"

def test_get_pip(mock_venv, monkeypatch):
    monkeypatch.setenv("WORKSPACE_ROOT", str(mock_venv))
    assert _get_pip() == mock_venv / "Scripts" / "pip.exe"