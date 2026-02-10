#!/usr/bin/env python3
"""
Tests for SLATE Discord Webhook Engine & Live Dashboard.

Spec-027 — Tests validate webhook sending, channel routing, rate limiting,
embed building, and live dashboard data collection WITHOUT requiring a
live Discord connection (all HTTP calls are mocked).
"""
# Modified: 2026-02-10T12:00:00Z | Author: COPILOT | Change: Create spec-027 webhook & live dashboard tests

import json
import sys
import time
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

WORKSPACE_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from slate.discord_webhooks import (
    DiscordWebhookEngine,
    WebhookChannel,
    WebhookResult,
    DiscordEmbed,
    EMBED_COLORS,
    CHANNEL_KEYS,
    SLATE_FOOTER,
)


# ── DiscordEmbed Tests ────────────────────────────────────────────────

class TestDiscordEmbed:
    """Test embed construction and serialization."""

    def test_embed_creation(self):
        embed = DiscordEmbed(title="Test", description="Hello", color=0xFF0000)
        assert embed.title == "Test"
        assert embed.description == "Hello"
        assert embed.color == 0xFF0000

    def test_embed_to_dict(self):
        embed = DiscordEmbed(title="T", description="D", color=0x00FF00)
        d = embed.to_dict()
        assert d["title"] == "T"
        assert d["description"] == "D"
        assert d["color"] == 0x00FF00

    def test_embed_add_field(self):
        embed = DiscordEmbed(title="T", description="D", color=0)
        embed.add_field("Name", "Value", inline=True)
        assert len(embed.fields) == 1
        assert embed.fields[0] == {"name": "Name", "value": "Value", "inline": True}

    def test_embed_fields_in_dict(self):
        embed = DiscordEmbed(title="T", description="D", color=0)
        embed.add_field("F1", "V1")
        embed.add_field("F2", "V2", inline=True)
        d = embed.to_dict()
        assert len(d["fields"]) == 2
        assert d["fields"][0]["name"] == "F1"
        assert d["fields"][1]["inline"] is True

    def test_embed_footer_in_dict(self):
        embed = DiscordEmbed(title="T", description="D", color=0)
        embed.footer = "Test Footer"
        d = embed.to_dict()
        assert d["footer"]["text"] == "Test Footer"

    def test_embed_empty_fields_excluded(self):
        embed = DiscordEmbed(title="T", description="D", color=0)
        d = embed.to_dict()
        assert "fields" not in d or d.get("fields") == []


# ── Constants Tests ───────────────────────────────────────────────────

class TestConstants:
    """Test module-level constants."""

    def test_embed_colors_has_required_keys(self):
        for key in ["primary", "success", "warning", "error", "info"]:
            assert key in EMBED_COLORS

    def test_channel_keys_has_required_channels(self):
        for ch in ["status", "alerts", "git_feed", "bot_activity"]:
            assert ch in CHANNEL_KEYS

    def test_slate_footer_is_string(self):
        assert isinstance(SLATE_FOOTER, str)
        assert "SLATE" in SLATE_FOOTER


# ── WebhookChannel Tests ─────────────────────────────────────────────

class TestWebhookChannel:
    """Test channel configuration and rate limiting."""

    def test_channel_creation(self):
        ch = WebhookChannel(name="test", env_key="TEST_WEBHOOK", url="https://example.com/webhook")
        assert ch.name == "test"
        assert ch.rate_limit_seconds == 5.0  # DEFAULT_RATE_LIMIT

    def test_channel_rate_limit_check(self):
        ch = WebhookChannel(name="test", env_key="TEST_WEBHOOK", url="https://example.com/webhook")
        # First call should not be rate limited (last_send_time is 0)
        assert not ch.is_rate_limited()

    def test_channel_rate_limited_after_send(self):
        ch = WebhookChannel(name="test", env_key="TEST_WEBHOOK", url="https://example.com/webhook")
        ch.mark_sent()
        assert ch.is_rate_limited()

    def test_channel_configured(self):
        ch_yes = WebhookChannel(name="a", env_key="A", url="https://example.com")
        ch_no = WebhookChannel(name="b", env_key="B", url=None)
        assert ch_yes.configured
        assert not ch_no.configured

    def test_channel_alert_dedup(self):
        ch = WebhookChannel(name="test", env_key="TEST_WEBHOOK", url="https://example.com/webhook")
        assert not ch.is_alert_duplicate("key1")
        ch.mark_alert("key1")
        assert ch.is_alert_duplicate("key1")


# ── DiscordWebhookEngine Tests ───────────────────────────────────────

class TestDiscordWebhookEngine:
    """Test the webhook engine with mocked HTTP calls."""

    def setup_method(self):
        """Create engine with test webhooks."""
        self.engine = DiscordWebhookEngine()
        # Manually add test channels with URLs to make them configured
        self.engine.channels["status"] = WebhookChannel(
            name="status", env_key="DISCORD_STATUS_WEBHOOK",
            url="https://discord.com/api/webhooks/123/abc")
        self.engine.channels["alerts"] = WebhookChannel(
            name="alerts", env_key="DISCORD_ALERTS_WEBHOOK",
            url="https://discord.com/api/webhooks/456/def")

    def test_engine_creation(self):
        engine = DiscordWebhookEngine()
        assert isinstance(engine, DiscordWebhookEngine)

    def test_configured_channels(self):
        assert "status" in self.engine.configured_channels
        assert "alerts" in self.engine.configured_channels

    def test_send_unconfigured_channel(self):
        embed = DiscordEmbed(title="T", description="D", color=0)
        result = self.engine.send("nonexistent", embed)
        assert not result.success

    @patch("urllib.request.urlopen")
    def test_send_success(self, mock_urlopen):
        """Test successful webhook send."""
        mock_resp = MagicMock()
        mock_resp.status = 204
        mock_resp.read.return_value = b""
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        embed = DiscordEmbed(title="Test", description="Hello", color=0x00FF00)
        result = self.engine.send("status", embed)
        assert result.success
        assert result.channel == "status"
        mock_urlopen.assert_called_once()

    @patch("urllib.request.urlopen")
    def test_send_with_wait(self, mock_urlopen):
        """Test send with ?wait=true returns message_id."""
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.read.return_value = json.dumps({"id": "999888777"}).encode()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        embed = DiscordEmbed(title="Test", description="Hello", color=0)
        result = self.engine.send("status", embed, wait=True)
        assert result.success
        assert result.message_id == "999888777"

    def test_rate_limiting(self):
        """Test that rapid sends are rate-limited."""
        # Set last_send_time to now
        self.engine.channels["status"].mark_sent()
        self.engine.channels["status"].rate_limit_seconds = 10.0

        embed = DiscordEmbed(title="T", description="D", color=0)
        result = self.engine.send("status", embed)
        assert result.rate_limited

    def test_get_status(self):
        stats = self.engine.get_status()
        assert "enabled" in stats
        assert "channels" in stats
        assert isinstance(stats["channels"], dict)
        assert "configured_count" in stats


# ── Event Notification Tests ─────────────────────────────────────────

class TestEventNotifications:
    """Test event notification helpers."""

    def setup_method(self):
        self.engine = DiscordWebhookEngine()
        self.engine.channels["alerts"] = WebhookChannel(
            name="alerts", env_key="DISCORD_ALERTS_WEBHOOK",
            url="https://discord.com/api/webhooks/456/def")
        self.engine.channels["git_feed"] = WebhookChannel(
            name="git_feed", env_key="DISCORD_GIT_WEBHOOK",
            url="https://discord.com/api/webhooks/789/ghi")
        self.engine.channels["bot_activity"] = WebhookChannel(
            name="bot_activity", env_key="DISCORD_ACTIVITY_WEBHOOK",
            url="https://discord.com/api/webhooks/012/jkl")

    @patch("urllib.request.urlopen")
    def test_notify_task_event(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.status = 204
        mock_resp.read.return_value = b""
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        result = self.engine.notify_task_event("Fix bug", "completed", agent="ALPHA")
        assert result.success

    @patch("urllib.request.urlopen")
    def test_notify_gpu_alert(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.status = 204
        mock_resp.read.return_value = b""
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        result = self.engine.notify_gpu_alert(0, "temperature", 95, 90)
        assert result.success

    @patch("urllib.request.urlopen")
    def test_notify_git_push(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.status = 204
        mock_resp.read.return_value = b""
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        result = self.engine.notify_git_push("main", [{"sha": "abc1234", "message": "fix: something"}], author="user")
        assert result.success


# ── Live Dashboard Tests ─────────────────────────────────────────────

class TestLiveDashboard:
    """Test live dashboard data collection and embed building."""

    def test_progress_bar(self):
        from slate.discord_live_dashboard import _progress_bar
        bar = _progress_bar(50)
        assert "█" in bar
        assert "░" in bar
        assert len(bar) == 10

    def test_progress_bar_full(self):
        from slate.discord_live_dashboard import _progress_bar
        bar = _progress_bar(100)
        assert bar == "█" * 10

    def test_progress_bar_empty(self):
        from slate.discord_live_dashboard import _progress_bar
        bar = _progress_bar(0)
        assert bar == "░" * 10

    def test_format_uptime_minutes(self):
        from slate.discord_live_dashboard import _format_uptime
        result = _format_uptime(time.time() - 300)  # 5 minutes ago
        assert "m" in result

    def test_format_uptime_hours(self):
        from slate.discord_live_dashboard import _format_uptime
        result = _format_uptime(time.time() - 7200)  # 2 hours ago
        assert "h" in result

    def test_collect_task_data(self):
        from slate.discord_live_dashboard import collect_task_data
        data = collect_task_data()
        assert "total" in data
        assert "pending" in data
        assert "completed" in data

    def test_collect_last_commit(self):
        from slate.discord_live_dashboard import collect_last_commit
        commit = collect_last_commit()
        assert "sha" in commit
        assert "message" in commit

    def test_build_status_embed(self):
        from slate.discord_live_dashboard import build_status_embed
        embed = build_status_embed(time.time() - 3600)
        assert embed.title is not None
        assert "SLATE" in embed.title
        assert embed.color is not None
        d = embed.to_dict()
        assert "fields" in d

    def test_live_dashboard_creation(self):
        from slate.discord_live_dashboard import LiveDashboard
        engine = DiscordWebhookEngine()
        dashboard = LiveDashboard(engine=engine)
        assert dashboard.update_count == 0
        assert not dashboard.has_message

    def test_live_dashboard_status(self):
        from slate.discord_live_dashboard import LiveDashboard
        engine = DiscordWebhookEngine()
        dashboard = LiveDashboard(engine=engine)
        status = dashboard.get_status()
        assert "message_id" in status
        assert "update_count" in status
        assert "running" in status
        assert status["running"] is False

    def test_message_persistence_path(self):
        from slate.discord_live_dashboard import STATUS_MESSAGE_FILE
        assert "discord_status_message.json" in str(STATUS_MESSAGE_FILE)


# ── WebhookResult Tests ──────────────────────────────────────────────

class TestWebhookResult:
    """Test WebhookResult dataclass."""

    def test_success_result(self):
        r = WebhookResult(success=True, channel="status", status_code=204)
        assert r.success
        assert r.channel == "status"

    def test_failure_result(self):
        r = WebhookResult(success=False, channel="alerts", error="timeout")
        assert not r.success
        assert r.error == "timeout"

    def test_rate_limited_result(self):
        r = WebhookResult(success=False, channel="status", rate_limited=True)
        assert r.rate_limited

    def test_message_id_result(self):
        r = WebhookResult(success=True, channel="status", message_id="123456")
        assert r.message_id == "123456"
