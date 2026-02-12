#!/usr/bin/env python3
"""
SLATE Discord Webhook Notification Engine
============================================

Spec-027 §1 — Webhook Notification Engine

logger = logging.getLogger(__name__)

Lightweight module that posts branded Discord embeds via webhook URLs.
No discord.py required — uses aiohttp for async delivery with fallback
to urllib for sync contexts.

Channel Architecture (from spec-027):
  #slate-status   → Auto-updating system pulse (edited message)
  #slate-alerts   → Critical alerts (GPU down, task failures, docker issues)
  #git-feed       → GitHub push/PR/workflow notifications
  #bot-activity   → Agent actions, task completions

Dependencies: aiohttp (already installed), no discord.py needed.
"""
# Modified: 2026-02-10T12:00:00Z | Author: COPILOT | Change: Create webhook notification engine (spec-027 §1)

import logging
import json
import os
import sys
import time
import urllib.request
import urllib.error
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

WORKSPACE_ROOT = Path(__file__).parent.parent
logger = logging.getLogger(__name__)

# Import SLATE brand colors from existing module
try:
    from slate.slate_discord import EMBED_COLORS, DiscordEmbed
except ImportError:
    # Fallback brand colors if slate_discord not available
    EMBED_COLORS = {
        "primary": 0xB85A3C,
        "success": 0x4CAF50,
        "warning": 0xFF9800,
        "error":   0xF44336,
        "info":    0x2196F3,
        "neutral": 0x5D5D74,
    }

    @dataclass
    class DiscordEmbed:  # type: ignore[no-redef]
        """Fallback Discord webhook embed."""
        title: str
        description: str = ""
        color: int = 0xB85A3C
        fields: list = field(default_factory=list)
        footer: str = ""
        timestamp: str = ""
        url: str = ""
        thumbnail_url: str = ""

        def to_dict(self) -> dict:
            embed = {"title": self.title, "color": self.color}
            if self.description:
                embed["description"] = self.description
            if self.fields:
                embed["fields"] = self.fields
            if self.footer:
                embed["footer"] = {"text": self.footer}
            embed["timestamp"] = self.timestamp or datetime.now(timezone.utc).isoformat()
            if self.url:
                embed["url"] = self.url
            if self.thumbnail_url:
                embed["thumbnail"] = {"url": self.thumbnail_url}
            return embed

        def add_field(self, name: str, value: str, inline: bool = True):
            self.fields.append({"name": name, "value": value, "inline": inline})


# ── Constants ──────────────────────────────────────────────────────────

SLATE_FOOTER = "slate.ai — It's always better with a blank SLATE"
SLATE_ICON_URL = "https://raw.githubusercontent.com/SynchronizedLivingArchitecture/S.L.A.T.E/main/docs/assets/slate-icon.png"

# Spec-027 channel mapping
# Modified: 2026-02-11T22:33:00-05:00 | Author: Gemini (Antigravity) | Change: Add dashboard webhook key
# NOTE: All AIs modifying this file must add a dated comment.
CHANNEL_KEYS = {
    "status": "DISCORD_STATUS_WEBHOOK",
    "alerts": "DISCORD_ALERTS_WEBHOOK",
    "git_feed": "DISCORD_GIT_WEBHOOK",
    "bot_activity": "DISCORD_ACTIVITY_WEBHOOK",
    "dashboard": "DISCORD_DASHBOARD_WEBHOOK",
}

# Rate limits per channel (seconds)
DEFAULT_RATE_LIMIT = 5
ALERT_COOLDOWN = 600  # 10 minutes between duplicate alerts


# ── Webhook Channel ───────────────────────────────────────────────────

@dataclass
class WebhookChannel:
    """Represents a Discord webhook channel with rate limiting."""
    name: str
    env_key: str
    url: Optional[str] = None
    last_send_time: float = 0.0
    rate_limit_seconds: float = DEFAULT_RATE_LIMIT
    last_alert_hashes: Dict[str, float] = field(default_factory=dict)

    @property
    def configured(self) -> bool:
        return bool(self.url)

    def is_rate_limited(self) -> bool:
        """Check if this channel is rate-limited."""
        if not self.last_send_time:
            return False
        return (time.time() - self.last_send_time) < self.rate_limit_seconds

    def is_alert_duplicate(self, alert_key: str) -> bool:
        """Check if an alert with this key was sent recently (cooldown)."""
        last = self.last_alert_hashes.get(alert_key, 0)
        return (time.time() - last) < ALERT_COOLDOWN

    def mark_sent(self):
        self.last_send_time = time.time()

    def mark_alert(self, alert_key: str):
        self.last_alert_hashes[alert_key] = time.time()


# ── Send Result ────────────────────────────────────────────────────────

@dataclass
class WebhookResult:
    """Result of a webhook send operation."""
    success: bool
    channel: str
    status_code: int = 0
    message_id: Optional[str] = None
    error: str = ""
    rate_limited: bool = False
    skipped_duplicate: bool = False


# ── Webhook Engine ─────────────────────────────────────────────────────

class DiscordWebhookEngine:
    """
    Spec-027 §1 — Discord Webhook Notification Engine.

    Manages webhook channels, rate limiting, and embed delivery.
    Supports both async (aiohttp) and sync (urllib) sending.
    """

    def __init__(self):
        self.channels: Dict[str, WebhookChannel] = {}
        self._load_channels()
        self._message_cache: Dict[str, str] = {}  # channel -> last message_id (for editing)

    def _load_channels(self):
        """Load webhook channels from environment variables."""
        for name, env_key in CHANNEL_KEYS.items():
            url = os.environ.get(env_key, "")
            self.channels[name] = WebhookChannel(
                name=name,
                env_key=env_key,
                url=url if url else None,
                rate_limit_seconds=ALERT_COOLDOWN if name == "alerts" else DEFAULT_RATE_LIMIT,
            )

    @property
    def enabled(self) -> bool:
        """True if at least one channel is configured."""
        return any(ch.configured for ch in self.channels.values())

    @property
    def configured_channels(self) -> List[str]:
        """List of configured channel names."""
        return [name for name, ch in self.channels.items() if ch.configured]

    # ── Sync Send (urllib) ──────────────────────────────────────────

    def send(
        self,
        channel: str,
        embed: DiscordEmbed,
        username: str = "SLATE",
        *,
        alert_key: Optional[str] = None,
        wait: bool = False,
    ) -> WebhookResult:
        """
        Send an embed to a Discord channel synchronously via urllib.

        Args:
            channel: Channel key (status, alerts, git_feed, bot_activity)
            embed: The DiscordEmbed to send
            username: Webhook display name
            alert_key: If provided, dedup alerts with this key (cooldown)
            wait: If True, Discord returns the message object (for editing)
        """
        ch = self.channels.get(channel)
        if not ch:
            return WebhookResult(success=False, channel=channel, error=f"Unknown channel: {channel}")
        if not ch.configured:
            return WebhookResult(success=False, channel=channel, error=f"No webhook URL for #{channel}")
        if ch.is_rate_limited():
            return WebhookResult(success=False, channel=channel, rate_limited=True, error="Rate limited")
        if alert_key and ch.is_alert_duplicate(alert_key):
            return WebhookResult(success=False, channel=channel, skipped_duplicate=True,
                                 error=f"Duplicate alert suppressed: {alert_key}")

        # Add SLATE footer if not set
        if not embed.footer:
            embed.footer = SLATE_FOOTER

        payload = json.dumps({
            "username": username or "SLATE",
            "embeds": [embed.to_dict()],
        }).encode("utf-8")

        webhook_url: str = ch.url or ""
        if wait:
            webhook_url += "?wait=true"

        try:
            req = urllib.request.Request(
                webhook_url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                ch.mark_sent()
                if alert_key:
                    ch.mark_alert(alert_key)

                message_id = None
                if wait:
                    try:
                        body = json.loads(resp.read().decode("utf-8"))
                        message_id = body.get("id")
                        self._message_cache[channel] = message_id
                    except Exception:
                        logging.debug("Suppressed exception", exc_info=True)
                return WebhookResult(
                    success=True,
                    channel=channel,
                    status_code=resp.status,
                    message_id=message_id,
                )
        except urllib.error.HTTPError as e:
            logger.exception("Unhandled error")
            return WebhookResult(success=False, channel=channel, status_code=e.code, error="Internal server error")
        except Exception as e:
            logger.exception("Unhandled error")
            return WebhookResult(success=False, channel=channel, error="Internal server error")

    def edit_message(
        self,
        channel: str,
        message_id: str,
        embed: DiscordEmbed,
    ) -> WebhookResult:
        """
        Edit an existing webhook message (for live status updates).

        Uses PATCH {webhook_url}/messages/{message_id}
        """
        ch = self.channels.get(channel)
        if not ch or not ch.configured:
            return WebhookResult(success=False, channel=channel, error="Channel not configured")

        if not embed.footer:
            embed.footer = SLATE_FOOTER

        payload = json.dumps({
            "embeds": [embed.to_dict()],
        }).encode("utf-8")

        url = f"{ch.url}/messages/{message_id}"

        try:
            req = urllib.request.Request(
                url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="PATCH",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                ch.mark_sent()
                return WebhookResult(success=True, channel=channel, status_code=resp.status,
                                     message_id=message_id)
        except urllib.error.HTTPError as e:
            logger.exception("Unhandled error")
            return WebhookResult(success=False, channel=channel, status_code=e.code, error="Internal server error")
        except Exception as e:
            logger.exception("Unhandled error")
            return WebhookResult(success=False, channel=channel, error="Internal server error")

    # ── Async Send (aiohttp) ────────────────────────────────────────

    async def async_send(
        self,
        channel: str,
        embed: DiscordEmbed,
        username: str = "SLATE",
        *,
        alert_key: Optional[str] = None,
        wait: bool = False,
    ) -> WebhookResult:
        """Send an embed asynchronously via aiohttp."""
        ch = self.channels.get(channel)
        if not ch:
            return WebhookResult(success=False, channel=channel, error=f"Unknown channel: {channel}")
        if not ch.configured:
            return WebhookResult(success=False, channel=channel, error=f"No webhook URL for #{channel}")
        if ch.is_rate_limited():
            return WebhookResult(success=False, channel=channel, rate_limited=True, error="Rate limited")
        if alert_key and ch.is_alert_duplicate(alert_key):
            return WebhookResult(success=False, channel=channel, skipped_duplicate=True,
                                 error=f"Duplicate alert suppressed: {alert_key}")

        if not embed.footer:
            embed.footer = SLATE_FOOTER

        payload = {
            "username": username or "SLATE",
            "embeds": [embed.to_dict()],
        }

        webhook_url: str = ch.url or ""
        if wait:
            webhook_url += "?wait=true"

        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    webhook_url,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    ch.mark_sent()
                    if alert_key:
                        ch.mark_alert(alert_key)

                    message_id = None
                    if wait and resp.status in (200, 201):
                        try:
                            body = await resp.json()
                            message_id = body.get("id")
                            self._message_cache[channel] = message_id
                        except Exception:
                            logging.debug("Suppressed exception", exc_info=True)
                    return WebhookResult(
                        success=resp.status in (200, 201, 204),
                        channel=channel,
                        status_code=resp.status,
                        message_id=message_id,
                    )
        except Exception as e:
            logger.exception("Unhandled error")
            return WebhookResult(success=False, channel=channel, error="Internal server error")

    async def async_edit_message(
        self,
        channel: str,
        message_id: str,
        embed: DiscordEmbed,
    ) -> WebhookResult:
        """Edit a webhook message asynchronously."""
        ch = self.channels.get(channel)
        if not ch or not ch.configured:
            return WebhookResult(success=False, channel=channel, error="Channel not configured")

        if not embed.footer:
            embed.footer = SLATE_FOOTER

        payload = {"embeds": [embed.to_dict()]}
        url = f"{ch.url}/messages/{message_id}"

        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.patch(
                    url,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    ch.mark_sent()
                    return WebhookResult(
                        success=resp.status in (200, 201, 204),
                        channel=channel,
                        status_code=resp.status,
                        message_id=message_id,
                    )
        except Exception as e:
            logger.exception("Unhandled error")
            return WebhookResult(success=False, channel=channel, error="Internal server error")

    # ── Event Notification Helpers (§3) ─────────────────────────────

    def notify_task_event(
        self,
        task_name: str,
        event: str,
        *,
        agent: str = "",
        details: str = "",
    ) -> WebhookResult:
        """Send task started/completed/failed notification to #bot-activity."""
        icons = {"started": "▶️", "completed": "✅", "failed": "❌", "queued": "📋"}
        colors = {
            "started": EMBED_COLORS["info"],
            "completed": EMBED_COLORS["success"],
            "failed": EMBED_COLORS["error"],
            "queued": EMBED_COLORS["neutral"],
        }
        embed = DiscordEmbed(
            title=f"{icons.get(event, '📌')} Task {event.title()}: {task_name}",
            description=details[:2000] if details else "",
            color=colors.get(event, EMBED_COLORS["primary"]),
        )
        if agent:
            embed.add_field("Agent", agent)
        embed.add_field("Time", datetime.now(timezone.utc).strftime("%H:%M:%S UTC"))
        embed.footer = "SLATE Task Manager"
        return self.send("bot_activity", embed)

    def notify_gpu_alert(
        self,
        gpu_id: int,
        metric: str,
        value: float,
        threshold: float,
    ) -> WebhookResult:
        """Send GPU threshold alert to #slate-alerts."""
        embed = DiscordEmbed(
            title=f"⚠️ GPU {gpu_id} Alert: {metric}",
            description=f"**{metric}** is at **{value:.1f}** (threshold: {threshold:.1f})",
            color=EMBED_COLORS["warning"],
        )
        embed.add_field("GPU", f"GPU {gpu_id}")
        embed.add_field("Metric", metric)
        embed.add_field("Value", f"{value:.1f}")
        embed.footer = "SLATE GPU Monitor"
        return self.send("alerts", embed, alert_key=f"gpu_{gpu_id}_{metric}")

    def notify_git_push(
        self,
        branch: str,
        commits: List[Dict[str, str]],
        *,
        author: str = "",
        repo: str = "S.L.A.T.E",
    ) -> WebhookResult:
        """Send git push notification to #git-feed."""
        commit_lines = []
        for c in commits[:10]:
            sha = c.get("sha", "")[:7]
            msg = c.get("message", "").split("\n")[0][:80]
            commit_lines.append(f"`{sha}` {msg}")

        embed = DiscordEmbed(
            title=f"📤 Push to {repo}/{branch}",
            description="\n".join(commit_lines) or "No commits",
            color=EMBED_COLORS["info"],
        )
        if author:
            embed.add_field("Author", author)
        embed.add_field("Commits", str(len(commits)))
        embed.add_field("Branch", branch)
        embed.footer = "SLATE Git Feed"
        return self.send("git_feed", embed)

    def notify_docker_event(
        self,
        container: str,
        event: str,
        *,
        details: str = "",
    ) -> WebhookResult:
        """Send Docker container event to #slate-alerts."""
        icons = {"restart": "🔄", "stopped": "🛑", "started": "🟢", "error": "💥"}
        colors = {
            "restart": EMBED_COLORS["warning"],
            "stopped": EMBED_COLORS["error"],
            "started": EMBED_COLORS["success"],
            "error": EMBED_COLORS["error"],
        }
        embed = DiscordEmbed(
            title=f"{icons.get(event, '🐳')} Docker: {container} {event}",
            description=details[:2000] if details else "",
            color=colors.get(event, EMBED_COLORS["neutral"]),
        )
        embed.footer = "SLATE Docker Monitor"
        return self.send("alerts", embed, alert_key=f"docker_{container}_{event}")

    def notify_alignment_scan(
        self,
        score: float,
        grade: str,
        *,
        details: str = "",
    ) -> WebhookResult:
        """Send alignment scan result to #slate-status."""
        color = EMBED_COLORS["success"] if score >= 90 else (
            EMBED_COLORS["warning"] if score >= 70 else EMBED_COLORS["error"]
        )
        embed = DiscordEmbed(
            title=f"📊 Alignment Scan: {grade} ({score:.1f}%)",
            description=details[:2000] if details else "",
            color=color,
        )
        embed.footer = "SLATE Alignment Monitor"
        return self.send("status", embed)

    def notify_workflow_run(
        self,
        workflow: str,
        status: str,
        *,
        duration_s: float = 0,
        url: str = "",
        run_number: int = 0,
    ) -> WebhookResult:
        """Send CI/CD workflow result to #git-feed."""
        icons = {"success": "✅", "failure": "❌", "cancelled": "⏹️", "in_progress": "🔄"}
        colors = {
            "success": EMBED_COLORS["success"],
            "failure": EMBED_COLORS["error"],
            "cancelled": EMBED_COLORS["neutral"],
            "in_progress": EMBED_COLORS["info"],
        }
        embed = DiscordEmbed(
            title=f"{icons.get(status, '⚙️')} Workflow: {workflow}",
            description=f"Status: **{status.upper()}**",
            color=colors.get(status, EMBED_COLORS["primary"]),
            url=url,
        )
        if run_number:
            embed.add_field("Run", f"#{run_number}")
        if duration_s:
            mins = int(duration_s // 60)
            secs = int(duration_s % 60)
            embed.add_field("Duration", f"{mins}m {secs}s" if mins else f"{secs}s")
        embed.footer = "SLATE CI/CD"
        return self.send("git_feed", embed)

    def notify_pr_event(
        self,
        title: str,
        action: str,
        *,
        author: str = "",
        url: str = "",
        labels: Optional[List[str]] = None,
        reviewers: Optional[List[str]] = None,
    ) -> WebhookResult:
        """Send PR event to #git-feed."""
        icons = {"opened": "🆕", "closed": "🔒", "merged": "🔀", "review_requested": "👀"}
        embed = DiscordEmbed(
            title=f"{icons.get(action, '📋')} PR {action.title()}: {title}",
            color=EMBED_COLORS["info"],
            url=url,
        )
        if author:
            embed.add_field("Author", author)
        if labels:
            embed.add_field("Labels", ", ".join(labels[:5]))
        if reviewers:
            embed.add_field("Reviewers", ", ".join(reviewers[:5]))
        embed.footer = "SLATE Git Feed"
        return self.send("git_feed", embed)

    # ── Status & Diagnostics ────────────────────────────────────────

    def get_status(self) -> Dict[str, Any]:
        """Get webhook engine status."""
        return {
            "enabled": self.enabled,
            "channels": {
                name: {
                    "configured": ch.configured,
                    "env_key": ch.env_key,
                    "rate_limit_seconds": ch.rate_limit_seconds,
                }
                for name, ch in self.channels.items()
            },
            "configured_count": len(self.configured_channels),
            "cached_messages": len(self._message_cache),
        }

    def print_status(self):
        """Print webhook engine status."""
        status = self.get_status()
        print()
        print("=" * 60)
        print("  SLATE Discord Webhook Engine (Spec-027)")
        print("=" * 60)
        print()
        print(f"  Enabled:    {'Yes' if status['enabled'] else 'No'}")
        print(f"  Channels:   {status['configured_count']}/4 configured")
        print()
        for name, info in status["channels"].items():
            icon = "✅" if info["configured"] else "❌"
            print(f"  {icon} #{name:15s} env: {info['env_key']}")
        print()
        if not status["enabled"]:
            print("  To enable, set webhook URLs in environment:")
            for name, ch in self.channels.items():
                print(f"    {ch.env_key}=https://discord.com/api/webhooks/...")
        print()
        print("=" * 60)
        print()


# ── Module Singleton ───────────────────────────────────────────────────

_engine: Optional[DiscordWebhookEngine] = None


def get_webhook_engine() -> DiscordWebhookEngine:
    """Get or create the webhook engine singleton."""
    global _engine
    if _engine is None:
        _engine = DiscordWebhookEngine()
    return _engine


# ── CLI ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="SLATE Discord Webhook Engine (Spec-027)")
    parser.add_argument("--status", action="store_true", help="Show webhook engine status")
    parser.add_argument("--test", type=str, metavar="CHANNEL",
                        help="Send test notification (status|alerts|git_feed|bot_activity)")
    parser.add_argument("--json", action="store_true", help="Output as JSON")

    args = parser.parse_args()
    engine = get_webhook_engine()

    if args.test:
        if args.test not in engine.channels:
            print(f"Unknown channel: {args.test}")
            print(f"Available: {', '.join(engine.channels.keys())}")
            sys.exit(1)

        embed = DiscordEmbed(
            title="🧪 SLATE Webhook Test",
            description="Test notification from the SLATE Webhook Engine (Spec-027).",
            color=EMBED_COLORS["info"],
        )
        embed.add_field("Channel", f"#{args.test}")
        embed.add_field("System", "SLATE v3.0.0")
        embed.add_field("Engine", "Spec-027 Webhook")
        embed.footer = SLATE_FOOTER

        result = engine.send(args.test, embed)
        if result.success:
            print(f"✅ Test sent to #{args.test} (HTTP {result.status_code})")
        else:
            print(f"❌ Failed: {result.error}")

    elif args.json:
        print(json.dumps(engine.get_status(), indent=2))

    else:
        engine.print_status()
