# Modified: 2026-02-11T01:50:00-05:00 | Author: Gemini (Antigravity) | Change: Fix test to match actual slate_discord.py API
# Previous test imported send_webhook_message which doesn't exist — classic AI-generated test that was never run.
# Other AIs: include your own timestamp when modifying this file.

import pytest
from unittest.mock import patch, MagicMock
from slate.slate_discord import DiscordEmbed, DiscordConfig, SendResult, SlateDiscord, EMBED_COLORS


class TestDiscordEmbed:
    """Tests for DiscordEmbed dataclass."""

    def test_embed_to_dict_basic(self):
        embed = DiscordEmbed(title="Test Title", description="Test Description")
        d = embed.to_dict()
        assert d["title"] == "Test Title"
        assert d["description"] == "Test Description"
        assert d["color"] == EMBED_COLORS["primary"]

    def test_embed_to_dict_custom_color(self):
        embed = DiscordEmbed(title="Error", color=EMBED_COLORS["error"])
        d = embed.to_dict()
        assert d["color"] == 0xF44336

    def test_embed_add_field(self):
        embed = DiscordEmbed(title="Test")
        embed.add_field("key", "value", inline=True)
        assert len(embed.fields) == 1
        assert embed.fields[0] == {"name": "key", "value": "value", "inline": True}

    def test_embed_default_color_is_primary(self):
        embed = DiscordEmbed(title="X")
        assert embed.color == EMBED_COLORS["primary"]


class TestDiscordConfig:
    """Tests for DiscordConfig dataclass."""

    def test_config_defaults(self):
        config = DiscordConfig()
        assert config.webhooks == {}
        assert config.enabled is False
        assert config.port == 8086

    def test_config_to_dict(self):
        config = DiscordConfig(enabled=True, server_name="test-server")
        d = config.to_dict()
        assert d["enabled"] is True
        assert d["server_name"] == "test-server"


class TestSendResult:
    """Tests for SendResult dataclass."""

    def test_send_result_success(self):
        r = SendResult(success=True, channel="general", status_code=200)
        assert r.success is True
        assert r.channel == "general"
        assert r.status_code == 200

    def test_send_result_failure(self):
        r = SendResult(success=False, channel="general", error="Not found")
        assert r.success is False
        assert r.error == "Not found"


class TestSlateDiscord:
    """Tests for SlateDiscord class."""

    @patch("slate.slate_discord.DISCORD_CONFIG")
    def test_load_config_missing_file(self, mock_path):
        mock_path.exists.return_value = False
        discord = SlateDiscord()
        assert discord.config.enabled is False
        assert discord.config.webhooks == {}