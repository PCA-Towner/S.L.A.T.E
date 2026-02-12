# test_slate_continuous_service.py

import pytest
from pathlib import Path
from slate.slate_continuous_service import SlateContinuousService, WORKSPACE, STATE_FILE, LOG_DIR, PID_FILE

@pytest.fixture
def service():
    return SlateContinuousService()

def test_init(service):
    assert service.workspace == WORKSPACE
    assert not service.running
    assert isinstance(service.state, dict)
    assert LOG_DIR.is_dir()

def test_load_state_empty_file(service):
    STATE_FILE.write_text("{}")
    service._load_state()
    assert "started_at" in service.state
    assert "last_health_check" in service.state

def test_load_state_non_existent_file(service):
    service._load_state()
    assert service.state == {"started_at": None, "last_health_check": None}

def test_init_with_pid_file(service, mocker):
    mocker.patch("os.path.exists", return_value=True)
    mocker.patch("os.kill")
    service.__init__()
    assert os.kill.called