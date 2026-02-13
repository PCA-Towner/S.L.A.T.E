# test_slate_discord_launcher.py

from unittest.mock import patch, Mock
from slate.slate_discord_launcher import main, signal_handler, _running
import unittest

def test_signal_handler():
    # Test that _running is set to False when signal_handler is called
    assert _running is True
    signal_handler(None, None)
    assert _running is False

@patch('os.environ.get')
@patch('builtins.print')
def test_main_no_token(mock_print, mock_env):
    # Test that main exits with code 1 and prints error message when DISCORD_BOT_TOKEN is not found
    mock_env.return_value = None
    assert main() == 1
    mock_print.assert_called_with("ERROR: DISCORD_BOT_TOKEN not found in env or .env file")

@patch('time.sleep')
@patch('subprocess.run')
def test_main_normal_flow(mock_subproc, mock_sleep):
    # Test that main starts the bot and handles backoff correctly when it fails
    _running = True
    mock_subproc.return_value.returncode = 1
    mock_subproc.side_effect = [
        Mock(returncode=1),
        Mock(returncode=0)
    ]
    assert main() == 0
    assert mock_sleep.call_count == 2
