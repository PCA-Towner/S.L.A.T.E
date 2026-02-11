# tests/test_slate_discord.py

import pytest
from unittest.mock import patch, MagicMock
from slate.slate_discord import DiscordEmbed, DiscordConfig, send_webhook_message

@pytest.fixture
def discord_config():
    return DiscordConfig(
        webhooks={"channel1": "https://discord.com/api/webhooks/123"},
        notification_channels={"event_type1": "channel1"}
    )

def test_discord_embed_to_dict():
    embed = DiscordEmbed(title="Test Title", description="Test Description")
    assert embed.to_dict() == {
        "title": "Test Title",
        "color": 0xB85A3C,
        "description": "Test Description",
        "timestamp": embed.timestamp
    }

def test_send_webhook_message_success(discord_config):
    with patch('urllib.request.urlopen') as mock_urlopen:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_urlopen.return_value = mock_response

        result = send_webhook_message(discord_config, "channel1", DiscordEmbed(title="Test Title"))
        assert result.success is True
        assert result.channel == "channel1"
        assert result.status_code == 200

def test_send_webhook_message_failure(discord_config):
    with patch('urllib.request.urlopen') as mock_urlopen:
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_urlopen.return_value = mock_response

        result = send_webhook_message(discord_config, "channel1", DiscordEmbed(title="Test Title"))
        assert result.success is False
        assert result.channel == "channel1"
        assert result.status_code == 404