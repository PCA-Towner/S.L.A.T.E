# tests/test_slate_quality_gate.py

from unittest.mock import patch, MagicMock
from slate.slate_quality_gate import get_github_token, github_api_get
import os
import unittest

def test_get_github_token_with_git_credential_manager():
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.stdout = "password=test_token"
        assert get_github_token() == "test_token"

def test_get_github_token_with_env_variable():
    with patch.dict(os.environ, {"GITHUB_TOKEN": "env_token"}):
        assert get_github_token() == "env_token"

def test_get_github_token_fallback_toGH_TOKEN():
    with patch.dict(os.environ, {"GH_TOKEN": "fallback_token"}):
        assert get_github_token() == "fallback_token"

def test_github_api_get_success():
    token = "test_token"
    endpoint = "https://api.github.com/repos/slate-org/slate/alerts"
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"alerts": [{"id": 1, "message": "Test alert"}]}

    with patch("urllib.request.urlopen") as mock_urlopen:
        mock_urlopen.return_value = mock_response
        result = github_api_get(endpoint, token)
        assert result == {"available": True, "total": 1, "blockers": [{"id": 1, "message": "Test alert"}]}

def test_github_api_get_failure():
    token = "test_token"
    endpoint = "https://api.github.com/repos/slate-org/slate/alerts"
    mock_response = MagicMock()
    mock_response.status_code = 404

    with patch("urllib.request.urlopen") as mock_urlopen:
        mock_urlopen.return_value = mock_response
        result = github_api_get(endpoint, token)
        assert result is None
