# test_docker_watchdog.py

import pytest
from slate.docker_watchdog import is_docker_running, start_docker_desktop, get_ctr_status
from unittest.mock import patch
import subprocess
import time

def test_is_docker_running():
    # Mock the subprocess.run to simulate Docker daemon being responsive
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = MockReturnValue(returncode=0, stdout="Docker version 20.10.7")
        assert is_docker_running() == True

    # Mock the subprocess.run to simulate Docker daemon not being responsive
    with patch('subprocess.run') as mock_run:
        mock_run.side_effect = Exception("Docker daemon not found")
        assert is_docker_running() == False

def test_start_docker_desktop():
    # Mock the subprocess.Popen to simulate starting Docker Desktop successfully
    with patch('subprocess.Popen') as mock_popen:
        mock_popen.return_value = None
        assert start_docker_desktop() == True

    # Mock the subprocess.Popen to simulate failing to start Docker Desktop
    with patch('subprocess.Popen') as mock_popen:
        mock_popen.side_effect = Exception("Failed to start Docker Desktop")
        assert start_docker_desktop() == False

def test_get_ctr_status():
    # Mock the subprocess.run to simulate getting status of all SLATE ctrs
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = MockReturnValue(returncode=0, stdout="slate-ctr1\nslate-ctr2")
        assert get_ctr_status() == {"slate-ctr1": "running", "slate-ctr2": "running"}

    # Mock the subprocess.run to simulate failing to get status of SLATE ctrs
    with patch('subprocess.run') as mock_run:
        mock_run.side_effect = Exception("Failed to get ctr status")
        assert get_ctr_status() == {}

# MockReturnValue class for testing subprocess.run return value
class MockReturnValue:
    def __init__(self, returncode, stdout):
        self.returncode = returncode
        self.stdout = stdout

if __name__ == "__main__":
    pytest.main()