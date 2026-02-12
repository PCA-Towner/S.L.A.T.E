# test_mcp_http_bridge.py

import pytest
from slate.mcp_http_bridge import run_tool
from pathlib import Path
import subprocess
import logging

@pytest.fixture
def mock_tools():
    # Mock TOOLS dictionary for testing
    return {
        'tool1': {'script': 'script1.py'},
        'tool2': {'script': 'script2.py'}
    }

def test_run_tool_unknown(mocker, mock_tools):
    mocker.patch('slate.mcp_http_bridge.TOOLS', mock_tools)
    result = run_tool('unknown')
    assert result == {'error': 'Unknown tool: unknown', 'available': ['tool1', 'tool2']}

def test_run_tool_success(mocker, mock_tools):
    mocker.patch('slate.mcp_http_bridge.TOOLS', mock_tools)
    mocker.patch('subprocess.run', return_value=MockSubprocessResult())
    result = run_tool('tool1')
    assert 'output' in result

def test_run_tool_failure(mocker, mock_tools):
    mocker.patch('slate.mcp_http_bridge.TOOLS', mock_tools)
    mocker.patch('subprocess.run', side_effect=OSError())
    result = run_tool('tool1')
    assert 'error' in result

class MockSubprocessResult:
    def __init__(self):
        self.returncode = 0
        self.stdout = b'output'