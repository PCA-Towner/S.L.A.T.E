# test_slate_project_manager.py

import pytest
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from slate.slate_project_manager import SlateProjectManager, ProjectState, ProjectConfig

@pytest.fixture
def mock_state_file(tmp_path):
    state_file = tmp_path / "state.json"
    yield state_file
    state_file.write_text('{"projects": {}, "last_updated": "2022-01-01T00:00:00"}')

@pytest.fixture
def slate_project_manager(mock_state_file):
    with patch("pathlib.Path.mkdir") as mock_mkdir:
        mock_mkdir.return_value = None
        manager = SlateProjectManager()
        yield manager

def test_load_state_with_valid_data(slate_project_manager, mock_state_file):
    mock_state_file.write_text('{"projects": {"test": {"name": "test"}}, "last_updated": "2022-01-01T00:00:00"}')
    state = slate_project_manager._load_state()
    assert isinstance(state.projects, dict)
    assert "test" in state.projects
    assert state.last_updated == "2022-01-01T00:00:00"

def test_load_state_with_invalid_data(slate_project_manager, mock_state_file):
    mock_state_file.write_text('{"invalid": "data"}')
    state = slate_project_manager._load_state()
    assert isinstance(state.projects, dict)
    assert len(state.projects) == 0
    assert state.last_updated == datetime.now().isoformat()

def test_create_project(slate_project_manager):
    config = slate_project_manager.create_project("test-project")
    assert config.name == "test-project"
    assert config.created > datetime.now() - timedelta(seconds=1)
    assert Path(slate_project_manager.projects_dir / "test-project").exists()