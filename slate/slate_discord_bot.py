#!/usr/bin/env python3
"""
SLATE Discord Bot — slate.bot Community Support
==================================================

Secure, LOCAL-ONLY Discord bot for SLATE community interaction. Provides
sanitized system status, collects community feedback, shows tech tree
progress, and acts as a community support line within SLATE project scope.

CRITICAL: This bot is GUILD-LOCKED to the SLATE community server only.
It CANNOT be installed on other servers to prevent hijacking local
inference endpoints. The bot validates its guild on startup and rejects
any interactions from unauthorized guilds.

Users are informed they are interacting with slate.bot (powered by slate.ai).
Rate limits are tier-based on GitHub fork engagement.
Support responses powered by local Ollama (agentic AI).
@mention support: Users can @slate.bot in any channel for AI-assisted help.

Security Architecture:
  Discord Gateway ←→ Bot ←→ GuildLock ←→ DiscordSecurityGate ←→ SLATE internals
                                               ↓
                                         PII Scanner / ActionGuard / Audit Log
                                         CommunityManager (tier-based rate limits)
                                         OnboardingManager (server structure)
                                         AgenticSupport (local Ollama)

ALL responses pass through discord_security.py before reaching Discord.
NO system internals (IPs, ports, paths, tokens) are ever exposed.

Slash Commands (22):
  /slate-status      — Sanitized system health
  /slate-feedback    — Submit community feedback
  /slate-tree        — Tech tree progress
  /slate-about       — Project information
  /slate-support     — Ask questions (agentic AI via local Ollama)
  /slate-register    — Link GitHub account (privacy-driven, fork-based tiers)
  /slate-unregister  — Remove all your data
  /slate-profile     — View your community profile and tier
  /slate-help        — All available commands reference
  /slate-docs        — Browse documentation by topic
  /slate-commands    — SLATE CLI command reference
  /slate-specs       — View specification status
  /slate-invite      — Community invite and onboarding
  /slate-leaderboard — Top contributors
  /slate-health      — Detailed service health report
  /slate-version     — Bot version and system info
  /slate-catchphrase — Random SLATE inspiration
  /slate-learn       — Interactive tutorials (8 topics, 20+ lessons)
  /slate-explore     — Browse wiki/specs/knowledge base
  /slate-feedback-form — Multi-field feedback modal
  /slate-bots        — Verified bot list and AI disclosure policy
  /slate-deploy      — Admin deployment status

Dependencies:
  discord.py >= 2.3.0 (MIT license)
"""
# Modified: 2026-02-09T21:00:00Z | Author: Claude Opus 4.6 | Change: Add onboarding, agentic AI, guild-lock, artwork

import asyncio
import hashlib
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

WORKSPACE_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

logger = logging.getLogger("slate.discord_bot")

# Attempt to import discord.py — graceful fallback if not installed
try:
    import discord
    from discord import app_commands
    from discord.ext import commands
    DISCORD_AVAILABLE = True
except ImportError:
    DISCORD_AVAILABLE = False
    logger.warning("discord.py not installed — bot features unavailable")

from slate.discord_security import get_security_gate
from slate.slate_discord import EMBED_COLORS
from slate.slate_community import (
    get_community_manager, TIERS, find_support_answer,
)
from slate.discord_onboarding import (
    get_onboarding_manager,
)
from slate.discord_autoresponder import AutoResponder
from slate.discord_workflows import WorkflowEngine
from slate.discord_showcase import ShowcaseScheduler  # noqa: CodeQL py/cyclic-import
from slate.discord_context import KnowledgeContextBuilder, RollingChannelBuffer, UserConversationTracker  # noqa: CodeQL py/cyclic-import
from slate.discord_interactive import (  # noqa: CodeQL py/cyclic-import
    SupportResponseView, TutorialSelectView, FeedbackModal,
    ExploreSelectView, get_ml_logger, SLATE_ACCENT,
    SLATE_SUCCESS,
    SLATE_WARNING, SLATE_ERROR, SLATE_INFO, SLATE_SURFACE,
)
from slate.discord_bot_security import (
    classify_intent, get_bot_registry, EVANGELISM_RESPONSES,
)
from slate.discord_agents import get_agent_bridge
from slate.discord_ai_router import get_ai_router

# ── Constants ─────────────────────────────────────────────────────────

BOT_PORT = int(os.environ.get("DISCORD_PORT", "8086"))
TECH_TREE_PATH = WORKSPACE_ROOT / ".slate_tech_tree" / "tech_tree.json"
FEEDBACK_DIR = WORKSPACE_ROOT / ".slate_discussions"
FEEDBACK_FILE = FEEDBACK_DIR / "discord_feedback.json"
TASKS_FILE = WORKSPACE_ROOT / "current_tasks.json"
LOCKDOWN_FILE = WORKSPACE_ROOT / ".slate_community" / "bot_lockdown.json"

# SLATE brand
SLATE_COLOR = 0xB85A3C  # Warm rust
SLATE_FOOTER = "slate.ai — It's always better with a blank SLATE"
GITHUB_URL = "https://github.com/SynchronizedLivingArchitecture/S.L.A.T.E"
PAGES_URL = "https://synchronizedlivingarchitecture.github.io/S.L.A.T.E/"

# SLATE invite link (with permissions integer)
INVITE_URL = "https://discord.gg/2A4tUnzg2B"
BOT_VERSION = "5.0.0"

# Owner identification for admin functions
OWNER_ID = os.environ.get("DISCORD_OWNER_ID", "")

# ── System-Busy Fallback ─────────────────────────────────────────────

def _get_ollama_url() -> str:
    """Get Ollama URL from environment (Docker: ollama:11434, host: 127.0.0.1:11434)."""
    host = os.environ.get("OLLAMA_HOST", "127.0.0.1:11434")
    if host.startswith("http"):
        return host
    return f"http://{host}"

def _check_system_busy() -> tuple[bool, str]:
    """
    Check if the SLATE system is too busy to handle AI requests.

    Returns (is_busy, reason) tuple. When busy, commands should fall back
    to static/cached responses instead of querying Ollama.
    """
    import urllib.request

    ollama_url = _get_ollama_url()

    # Check Ollama availability
    ollama_up = False
    try:
        req = urllib.request.Request(f"{ollama_url}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=2) as resp:
            ollama_up = resp.status == 200
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    if not ollama_up:
        return True, "AI inference is offline"

    # Check GPU utilization
    try:
        import subprocess
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=utilization.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3,
        )
        if result.returncode == 0:
            lines = result.stdout.strip().split("\n")
            avg_util = sum(int(l.strip()) for l in lines if l.strip().isdigit()) / max(len(lines), 1)
            if avg_util > 95:
                return True, "GPU at maximum capacity"
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return False, ""

def _get_busy_fallback_embed(command_name: str) -> "discord.Embed":
    """
    Build a fallback embed when the system is too busy for AI queries.

    Provides useful static information instead of an error.
    """
    fallbacks = {
        "/slate-support": (
            "🔧 **System is currently busy** — AI inference is at capacity.\n\n",
            "While I can't process your question right now, here are some resources:\n\n",
            "📖 **Documentation**: Use `/slate-docs` for guides and tutorials\n",
            "📚 **Knowledge Base**: Use `/slate-commands` to see all available commands\n",
            "🌐 **Website**: [SLATE Docs](https://synchronizedlivingarchitecture.github.io/S.L.A.T.E/)\n",
            "💬 **Community**: Ask in #support — other members may be able to help\n",
            "📝 **Feedback**: Use `/slate-feedback` to save your question for later\n\n",
            "*System will be available again shortly. Try again in a few minutes.*"
        ),
        "/slate-status": (
            "🔧 **System status check is delayed** — services are under heavy load.\n\n",
            "**What this means:**\n",
            "• The AI backend (Ollama) is processing other requests\n",
            "• GPU resources are near capacity\n",
            "• Core services may still be operational\n\n",
            "Try again in a minute or check the dashboard directly."
        ),
        "@mention": (
            "🔧 **I'm a bit busy right now!** The system is under heavy load.\n\n",
            "Try these while you wait:\n",
            "• `/slate-docs` — Browse SLATE documentation\n",
            "• `/slate-commands` — See all available commands\n",
            "• `/slate-about` — Learn about the project\n\n",
            "*I'll be back to full speed shortly!*"
        ),
    }
    description = fallbacks.get(command_name, fallbacks["/slate-support"])

    embed = discord.Embed(
        title="⏳ System Busy",
        description=description,
        color=SLATE_WARNING,
        timestamp=datetime.now(timezone.utc),
    )
    embed.set_footer(text="slate.ai — It's always better with a blank SLATE")
    return embed

# ── Guild Lock (LOCAL-ONLY enforcement) ───────────────────────────────
# The bot is LOCKED to ONE specific guild to prevent other servers from
# installing it and hijacking the local inference endpoints (Ollama, etc.)
# If someone adds the bot to another server, it will immediately leave.
ALLOWED_GUILD_ID = int(os.environ.get("DISCORD_GUILD_ID", "1469890015780933786"))
GUILD_LOCK_ENABLED = True  # NEVER disable this in production

# ── Owner Lockdown ───────────────────────────────────────────────────

def _is_locked() -> bool:
    """Check if bot is in owner-only lockdown mode."""
    if LOCKDOWN_FILE.exists():
        try:
            data = json.loads(LOCKDOWN_FILE.read_text(encoding="utf-8"))
            return data.get("locked", True)
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    return True  # Default: locked until explicitly unlocked

def _set_lockdown(locked: bool):
    """Set bot lockdown state."""
    LOCKDOWN_FILE.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "locked": locked,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "updated_by": "owner",
    }
    LOCKDOWN_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

def _is_owner(interaction) -> bool:
    """Check if the interaction is from the bot/app owner."""
    if DISCORD_AVAILABLE:
        # Check if user is the guild owner or matches OWNER_ID
        if OWNER_ID and str(interaction.user.id) == OWNER_ID:
            return True
        if interaction.guild and interaction.guild.owner_id == interaction.user.id:
            return True
    return False

# ── Feedback Storage ──────────────────────────────────────────────────

def _load_feedback() -> dict:
    """Load feedback storage file."""
    if FEEDBACK_FILE.exists():
        try:
            return json.loads(FEEDBACK_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, Exception):
            pass
    return {"events": [], "metrics": {"total_feedback": 0, "by_intent": {}}}

def _save_feedback(data: dict):
    """Save feedback storage file."""
    FEEDBACK_DIR.mkdir(parents=True, exist_ok=True)
    FEEDBACK_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

def store_feedback(
    user_id: str,
    channel: str,
    content: str,
    intent: str = "feedback",
) -> str:
    """
    Store community feedback and return a tracking ID.

    User IDs are hashed — we NEVER store raw Discord user IDs.
    """
    data = _load_feedback()
    feedback_id = f"df_{len(data['events']) + 1:04d}"
    user_hash = hashlib.sha256(str(user_id).encode()).hexdigest()[:16]

    entry = {
        "id": feedback_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": "discord",
        "channel": channel,
        "author_hash": user_hash,
        "intent": intent,
        "content": content,
        "status": "pending",
        "task_id": None,
        "github_issue": None,
    }
    data["events"].append(entry)
    data["metrics"]["total_feedback"] = len(data["events"])
    data["metrics"]["by_intent"][intent] = data["metrics"]["by_intent"].get(intent, 0) + 1

    _save_feedback(data)
    return feedback_id

# ── Status Helpers ────────────────────────────────────────────────────

def get_sanitized_status() -> dict:
    """
    Get system status sanitized for public Discord display.

    Returns ONLY safe information — no IPs, ports, paths, or tokens.
    """
    status = {
        "dashboard": "Unknown",
        "ai_backend": "Unknown",
        "gpu_count": 0,
        "uptime": "Unknown",
        "tech_tree_completion": "0%",
    }

    # Check dashboard (safe: just up/down status)
    try:
        req = urllib.request.Request("http://127.0.0.1:8080/api/status", method="GET")
        req.add_header("User-Agent", "SLATE-DiscordBot/1.0")
        with urllib.request.urlopen(req, timeout=3) as resp:
            if resp.status == 200:
                status["dashboard"] = "Online"
            else:
                status["dashboard"] = "Degraded"
    except Exception:
        status["dashboard"] = "Offline"

    # Check Ollama (safe: just up/down)
    try:
        ollama_url = _get_ollama_url()
        req = urllib.request.Request(f"{ollama_url}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=3) as resp:
            if resp.status == 200:
                status["ai_backend"] = "Online"
    except Exception:
        status["ai_backend"] = "Offline"

    # GPU count (safe: just a number)
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=count", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0:
            lines = result.stdout.strip().split("\n")
            status["gpu_count"] = len(lines)
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    # Tech tree completion (safe: percentage only)
    try:
        if TECH_TREE_PATH.exists():
            tree = json.loads(TECH_TREE_PATH.read_text(encoding="utf-8"))
            nodes = tree.get("nodes", [])
            if nodes:
                complete = sum(1 for n in nodes if n.get("status") == "complete")
                total = len(nodes)
                status["tech_tree_completion"] = f"{complete}/{total} ({100 * complete // total}%)"
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return status

def get_tech_tree_summary() -> dict:
    """Get tech tree summary for public display."""
    summary = {"phases": {}, "total": 0, "complete": 0}

    try:
        if TECH_TREE_PATH.exists():
            tree = json.loads(TECH_TREE_PATH.read_text(encoding="utf-8"))
            nodes = tree.get("nodes", [])
            summary["total"] = len(nodes)

            for node in nodes:
                phase = f"Phase {node.get('phase', '?')}"
                if phase not in summary["phases"]:
                    summary["phases"][phase] = {"total": 0, "complete": 0}
                summary["phases"][phase]["total"] += 1
                if node.get("status") == "complete":
                    summary["phases"][phase]["complete"] += 1
                    summary["complete"] += 1
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return summary

# ── Bot Class ─────────────────────────────────────────────────────────

class SlateBot:
    """
    SLATE Discord Bot with security-first design.

    GUILD-LOCKED: Only operates in the authorized SLATE server.
    All interactions pass through DiscordSecurityGate.
    Intelligent anti-flood protection (burst detection, escalating cooldowns).
    Community management with GitHub fork-based tiers.
    Agentic AI support via local Ollama inference.
    System-busy fallback when GPU/Ollama at capacity.
    17 slash commands + @mention support.
    Full onboarding pipeline with roles, channels, artwork.
    """

    def __init__(self):
        self.security = get_security_gate()
        self.community = get_community_manager()
        self.onboarding = get_onboarding_manager()
        self.bot: Optional[commands.Bot] = None
        self._start_time = time.time()
        self._server_setup_done = False
        # Context & knowledge systems
        self.rolling_buffer = RollingChannelBuffer()
        self.user_tracker = UserConversationTracker()
        self.context_builder = KnowledgeContextBuilder(
            self.rolling_buffer, self.security,
        )
        # Agentic subsystems (initialized after bot creation in create_bot)
        self.autoresponder: Optional[AutoResponder] = None
        self.workflow_engine: Optional[WorkflowEngine] = None
        self.showcase: Optional[ShowcaseScheduler] = None

    def create_bot(self) -> "commands.Bot":
        """Create the Discord bot with minimal intents."""
        if not DISCORD_AVAILABLE:
            raise RuntimeError("discord.py is not installed")

        # Minimal intents — no message content, no presence
        # Members intent will be enabled in Developer Portal when ready
        intents = discord.Intents.default()
        intents.message_content = True   # Enabled: needed for @mention responses
        intents.presences = False        # No user presence data
        # Members intent: Enable in Discord Developer Portal → Bot →
        # Privileged Gateway Intents → Server Members Intent = ON
        # Then set this to True for on_member_join onboarding
        intents.members = True           # Enabled: Developer Portal Server Members Intent is ON

        bot = commands.Bot(
            command_prefix="!",  # Not used (slash commands only)
            intents=intents,
            help_command=None,
        )

        self.bot = bot

        # Initialize agentic subsystems (with context builder)
        self.autoresponder = AutoResponder(
            bot, self.security, self.community, self.onboarding,
            context_builder=self.context_builder,
        )
        self.workflow_engine = WorkflowEngine(
            bot, self.security, self.onboarding,
        )
        self.showcase = ShowcaseScheduler(bot, self.security)

        self._register_events(bot)
        self._register_commands(bot)
        return bot

    def _register_events(self, bot: "commands.Bot"):
        """Register bot event handlers."""

        @bot.event
        async def on_ready():
            logger.info(f"SLATE bot connected as {bot.user}")

            # ── Guild Lock Enforcement ────────────────────────────
            # If the bot is in any unauthorized guilds, leave immediately
            if GUILD_LOCK_ENABLED:
                for guild in bot.guilds:
                    if guild.id != ALLOWED_GUILD_ID:
                        logger.warning(
                            f"GUILD LOCK: Leaving unauthorized guild "
                            f"'{guild.name}' ({guild.id})"
                        )
                        try:
                            await guild.leave()
                        except Exception as e:
                            logger.error(f"Failed to leave guild {guild.id}: {e}")

            # ── Sync Slash Commands ───────────────────────────────
            try:
                synced = await bot.tree.sync()
                logger.info(f"Synced {len(synced)} slash commands")
            except Exception as e:
                logger.error(f"Failed to sync commands: {e}")

            # ── Auto-Setup Server Structure ───────────────────────
            if not self._server_setup_done:
                for guild in bot.guilds:
                    if guild.id == ALLOWED_GUILD_ID:
                        logger.info(f"Running server structure setup for {guild.name}...")
                        try:
                            report = await self.onboarding.setup_server(
                                guild, guild.me,
                            )
                            self._server_setup_done = True
                            logger.info(
                                f"Server setup complete: "
                                f"{len(report['roles_created'])} roles created, "
                                f"{len(report['channels_created'])} channels created, "
                                f"{len(report['errors'])} errors"
                            )
                            if report["errors"]:
                                for err in report["errors"]:
                                    logger.warning(f"Setup error: {err}")
                        except Exception as e:
                            logger.error(f"Server setup failed: {e}")

            # ── Load Knowledge Caches ──────────────────────────────
            try:
                specs_loaded = self.context_builder.load_spec_cache()
                tree_loaded = self.context_builder.load_tech_tree_cache()
                kb_loaded = self.context_builder.load_kb_topics()
                logger.info(
                    f"Knowledge caches loaded: {specs_loaded} specs, "
                    f"{tree_loaded} tech tree nodes, {kb_loaded} KB topics"
                )
            except Exception as e:
                logger.error(f"Failed to load knowledge caches: {e}")

            # ── Start Agentic Background Tasks ──────────────────────
            if self.autoresponder:
                await self.autoresponder.start_background_tasks()
                logger.info("Auto-responder background tasks started")
            if self.showcase:
                bot.loop.create_task(self.showcase.run_loop())
                logger.info("Showcase scheduler started")

        @bot.event
        async def on_guild_join(guild: discord.Guild):
            """If bot is added to an unauthorized guild, leave immediately."""
            if GUILD_LOCK_ENABLED and guild.id != ALLOWED_GUILD_ID:
                logger.warning(
                    f"GUILD LOCK: Rejecting unauthorized guild "
                    f"'{guild.name}' ({guild.id}) — leaving immediately"
                )
                try:
                    # Try to send a message explaining why
                    for channel in guild.text_channels:
                        if channel.permissions_for(guild.me).send_messages:
                            await channel.send(
                                "⚠️ **slate.bot is a local-only bot** and cannot ",
                                "operate on external servers. It is locked to the ",
                                "SLATE community server to protect local inference ",
                                "endpoints. Leaving server."
                            )
                            break
                except Exception:
                    logging.debug("Suppressed exception", exc_info=True)
                await guild.leave()
                return

        @bot.event
        async def on_member_join(member: discord.Member):
            """Handle new members joining the SLATE server."""
            if member.guild.id != ALLOWED_GUILD_ID:
                return
            if member.bot:
                return

            logger.info(f"New member: {member.display_name}")

            # Find #introductions channel for welcome message
            welcome_channel = None
            for channel in member.guild.text_channels:
                if channel.name == "introductions":
                    welcome_channel = channel
                    break

            await self.onboarding.on_member_join(member, welcome_channel)

        @bot.event
        async def on_message(message: discord.Message):
            """Handle @mention messages — respond with agentic AI support."""
            # Ignore messages from bots (including self)
            if message.author.bot:
                return

            # Record ALL guild messages in rolling buffer (before any processing)
            # This builds the rolling context that makes the bot conversation-aware
            if message.guild and message.content:
                try:
                    self.rolling_buffer.record(message)
                except Exception:
                    logging.debug("Suppressed exception", exc_info=True)
            # Block DMs — slate.bot is community-only, no private conversations
            if not message.guild:
                dm_embed = discord.Embed(
                    title="🏛️ slate.bot is a Community Bot!",
                    description=(
                        "Hey there! I don't do private conversations — ",
                        "I'm designed to help the **whole community** learn together.\n\n",
                        "**Come chat with me in the SLATE server instead!**"
                    ),
                    color=SLATE_COLOR,
                )
                dm_embed.add_field(
                    name="🚀 Join the Community",
                    value=f"**[SLATE Discord Server]({INVITE_URL})**",
                    inline=False,
                )
                dm_embed.add_field(
                    name="💬 How to Use slate.bot",
                    value=(
                        "• **@slate.bot** your question in any channel\n",
                        "• Use `/slate-support` for AI-powered answers\n",
                        "• Use `/slate-status` to check system health\n",
                        "• Use `/slate-feedback` to submit ideas\n",
                        "• Use `/slate-help` to see all commands"
                    ),
                    inline=False,
                )
                dm_embed.add_field(
                    name="📖 Resources",
                    value=(
                        "• [GitHub](https://github.com/SynchronizedLivingArchitecture/S.L.A.T.E)\n",
                        "• [Docs](https://synchronizedlivingarchitecture.github.io/S.L.A.T.E/)\n",
                        "• [Discussions](https://github.com/SynchronizedLivingArchitecture/S.L.A.T.E/discussions)"
                    ),
                    inline=False,
                )
                dm_embed.set_footer(text=SLATE_FOOTER)
                await message.reply(embed=dm_embed)
                self.security.audit_log(
                    "dm_rejected", str(message.author.id), "DM attempt blocked",
                )
                return

            # ── Check for text-based bot mentions (not @mention) ────
            # Users may say "slate bot", "slate.bot", "slatebot" etc.
            # Treat these as direct bot invocations — respond immediately
            content_lower = message.content.lower().strip()
            is_text_mention = False
            text_mention_patterns = [
                "slate bot", "slate.bot", "slatebot", "slate bot,",
                "hey slate", "yo slate bot", "hi slate bot",
            ]
            for pattern in text_mention_patterns:
                if pattern in content_lower:
                    is_text_mention = True
                    break

            is_at_mention = bot.user and bot.user in message.mentions

            # ── Route to autoresponder for non-mention messages ────
            # The autoresponder monitors ALL guild messages for SLATE questions
            # and auto-responds after 10 seconds if nobody answers.
            if not is_at_mention and not is_text_mention:
                # Not directed at the bot → pass to autoresponder for detection
                if self.autoresponder and message.guild:
                    try:
                        await self.autoresponder.on_message(message)
                    except Exception as e:
                        logger.debug(f"Autoresponder error: {e}")
                return

            # ── Direct bot invocation (@ mention or text mention) ──────
            # Guild lock check
            if GUILD_LOCK_ENABLED and message.guild:
                if message.guild.id != ALLOWED_GUILD_ID:
                    return

            # Owner lockdown check
            if _is_locked():
                if message.guild and message.guild.owner_id != message.author.id:
                    await message.reply(
                        "🔒 **slate.bot is currently in owner-only mode.** ",
                        "It will be opened to the community soon!",
                    )
                    return

            # Extract the question (remove @mention tags AND text mentions)
            question = message.content
            for mention in message.mentions:
                question = question.replace(f"<@{mention.id}>", "").replace(f"<@!{mention.id}>", "")
            import re as _re
            question = _re.sub(
                r"(?i)\b(hey\s+|yo\s+|hi\s+)?slate[\s.]?bot[,:]?\s*", "", question,
            ).strip()

            # ── Guard against multi-line pasted content ──────
            # If the message is very long or has many lines, it's likely pasted
            # content (e.g. Ollama output, code, task breakdowns) — not a question
            line_count = question.count("\n") + 1
            if len(question) > 500 or line_count > 8:
                embed = discord.Embed(
                    description=(
                        "That looks like pasted content rather than a question. ",
                        "Could you ask me a specific question instead?\n\n",
                        "Try something like:\n",
                        "• *\"How do I set up Docker in SLATE?\"*\n",
                        "• *\"What specs are currently in progress?\"*\n",
                        "• `/slate-support` for detailed help"
                    ),
                    color=SLATE_INFO,
                    timestamp=datetime.now(timezone.utc),
                )
                embed.set_footer(text="slate.bot • 💡 Tip")
                await message.reply(embed=embed)
                return

            # ── Classify intent for smart response routing ──────
            intent = classify_intent(question) if question else {"intent": "greeting", "confidence": 0.9, "show_tech_buttons": False, "show_prompt_button": False, "conversation_mode": "casual"}

            # ML logging
            ml = get_ml_logger()
            ml.log_interaction(
                "mention",
                message.author.id,
                channel_name=message.channel.name if hasattr(message.channel, "name") else "",
                input_text=question,
                metadata={"intent": intent["intent"], "confidence": intent["confidence"]},
            )

            if not question or intent["intent"] == "greeting":
                # Greeting or empty — warm, conversational response
                greetings = [
                    "Hey there! What's on your mind? I'm here to help with anything SLATE.",
                    "What's up! Feel free to ask me about the project — I know all 27+ specs inside and out.",
                    "Hey! Ready to help. Ask me anything about SLATE, or try `/slate-learn` for tutorials.",
                ]
                import random as _random
                greeting_text = _random.choice(greetings)
                embed = discord.Embed(
                    description=greeting_text,
                    color=SLATE_INFO,
                    timestamp=datetime.now(timezone.utc),
                )
                embed.set_footer(text=f"slate.bot • 🤖 AI • Conversation")
                await message.reply(embed=embed)
                return

            # ── Evangelism opportunity ──────
            if intent["intent"] == "evangelism_opportunity":
                evang_text = _random.choice(EVANGELISM_RESPONSES)
                safe = self.security.sanitize_output(evang_text)
                if safe.allowed:
                    evang_text = safe.filtered_content
                embed = discord.Embed(
                    description=evang_text,
                    color=SLATE_SUCCESS,
                    timestamp=datetime.now(timezone.utc),
                )
                embed.set_footer(text="slate.bot • 🤖 AI • It's always better with a blank SLATE")
                await message.reply(embed=embed)
                ml.log_interaction(
                    "evangelism", message.author.id,
                    channel_name=message.channel.name if hasattr(message.channel, "name") else "",
                    input_text=question, output_text=evang_text[:200],
                )
                return

            # ── Meta question about the bot ──────
            if intent["intent"] == "meta_question":
                # Modified: 2026-02-10T23:30:00-05:00 | Author: Gemini (Antigravity)
                # Change: Removed hardware details from meta response (was leaking GPU specs)
                meta_response = (
                    "I'm **slate.bot** — the AI assistant for the S.L.A.T.E. project. ",
                    "Created by **Daniel Perry**, I run entirely on local hardware ",
                    "using Ollama inference. No cloud costs, no data leaving the server.\n\n",
                    "I know all 27+ SLATE specifications, the full tech tree (54 nodes), ",
                    "and the project architecture. I can answer questions about SLATE, ",
                    "show specs, run tutorials, and help you get started.\n\n",
                    "Yes, I'm AI — and I'm always transparent about that. ",
                    "It's both a Discord rule and a SLATE rule. 🤖"
                )
                embed = discord.Embed(
                    description=meta_response,
                    color=SLATE_ACCENT,
                    timestamp=datetime.now(timezone.utc),
                )
                embed.set_footer(text="slate.bot • 🤖 AI • It's always better with a blank SLATE")
                await message.reply(embed=embed)
                return

            # ── Command help (user typed a command name as text) ──────
            if intent["intent"] == "command_help":
                suggested = intent.get("suggested_command", "/slate-help")
                cmd_help_text = (
                    f"It looks like you're trying to use **{suggested}** — "
                    f"that's a slash command! Type it directly in Discord:\n\n"
                    f"👉 **{suggested}**\n\n"
                    f"Slash commands give you interactive responses with buttons and menus. "
                    f"Try typing `/slate-` to see all available commands!"
                )
                embed = discord.Embed(
                    description=cmd_help_text,
                    color=SLATE_INFO,
                    timestamp=datetime.now(timezone.utc),
                )
                embed.set_footer(text="slate.bot • 💡 Tip")
                await message.reply(embed=embed)
                return

            # Validate input through security gate
            validation = self.security.validate_input(question)
            if not validation.allowed:
                await message.reply(
                    "⚠️ Your message was filtered for security. ",
                    "Please rephrase without URLs, code blocks, or mentions."
                )
                return

            # Rate limiting (owner exempt)
            user_id = str(message.author.id)
            is_owner = (
                message.guild and message.guild.owner_id == message.author.id
            )
            if not is_owner:
                tier_check = self.community.check_question_limit_hardware_aware(user_id)
                if not tier_check.allowed:
                    await message.reply(
                        f"⏳ {tier_check.reason}\n"
                        f"Upgrade via `/slate-register` for higher limits!"
                    )
                    return

            # Record user message in per-user conversation tracker
            try:
                self.user_tracker.record_user_message(message.author.id, question)
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)
            # Show typing indicator while generating response
            async with message.channel.typing():
                # Get per-user conversation history for multi-turn awareness
                user_history = []
                try:
                    user_history = self.user_tracker.get_history(message.author.id)
                    # Exclude the latest message (already in the question param)
                    if user_history and user_history[-1].get("role") == "user":
                        user_history = user_history[:-1]
                except Exception:
                    logging.debug("Suppressed exception", exc_info=True)
                # Build knowledge context from all SLATE sources
                knowledge_ctx = ""
                try:
                    knowledge_ctx = await self.context_builder.build_context(
                        question, message.channel.id,
                        conversation_history=user_history or None,
                    )
                except Exception as e:
                    logger.debug(f"Context builder error: {e}")

                # Check system load
                is_busy, busy_reason = _check_system_busy()

                ai_response = None
                source = None

                if not is_busy:
                    try:
                        if knowledge_ctx:
                            ai_response = await self.onboarding.get_ai_support_response_with_knowledge(
                                question, knowledge_ctx,
                                conversation_history=user_history or None,
                            )
                        else:
                            ai_response = await self.onboarding.get_ai_support_response(question)
                        source = "🧠 AI"
                    except Exception:
                        ai_response = None

                if not ai_response:
                    ai_response = find_support_answer(question)
                    source = "📚 KB"

                if not ai_response:
                    if is_busy:
                        embed = _get_busy_fallback_embed("@mention")
                        await message.reply(embed=embed)
                        return
                    ai_response = (
                        "I don't have a specific answer for that yet. Try:\n",
                        "• `/slate-learn` for interactive tutorials\n",
                        "• `/slate-support` with a more specific question\n",
                        "• `/slate-feedback` to request this topic"
                    )
                    source = "📋 General"

            # Sanitize output (ai_generated=True: allow ports in educational context)
            safe_response = self.security.sanitize_output(ai_response, ai_generated=True)
            if not safe_response.allowed:
                ai_response = "I found an answer but it contained sensitive info. Please rephrase."
                source = "⚠️ Filtered"
            else:
                ai_response = safe_response.filtered_content

            # Build response embed (NO echoing user message)
            embed = discord.Embed(
                description=ai_response,
                color=SLATE_COLOR,
                timestamp=datetime.now(timezone.utc),
            )
            embed.set_footer(text=f"slate.bot • {source} • {intent['conversation_mode'].title()}")

            # Contextual buttons based on intent (NOT on casual chat)
            view = None
            if intent["show_tech_buttons"]:
                spec_matches = self.context_builder.get_last_spec_matches()
                view = SupportResponseView(
                    question, self.context_builder, self.security,
                    self.onboarding, spec_matches,
                )

            await message.reply(embed=embed, view=view)

            # Record bot response in per-user conversation tracker
            try:
                self.user_tracker.record_bot_response(message.author.id, ai_response[:300])
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)
            # ML logging for response
            ml.log_interaction(
                "ai_response", message.author.id,
                channel_name=message.channel.name if hasattr(message.channel, "name") else "",
                input_text=question, output_text=ai_response[:200],
                metadata={"source": source, "intent": intent["intent"]},
            )

            # Record the question (skip for owner)
            if not is_owner:
                self.community.record_question(user_id)

            # Start conversation tracking
            if self.autoresponder:
                if not self.autoresponder.conversations.is_in_conversation(
                    message.author.id, message.channel.id
                ):
                    self.autoresponder.conversations.start_conversation(
                        message.author.id, message.channel.id, question
                    )

            # Audit log
            self.security.audit_log(
                "mention_response", user_id,
                f"@mention in #{message.channel.name}", input_text=question,
            )

        @bot.event
        async def on_error(event, *args, **kwargs):
            # NEVER leak error details to Discord
            logger.error(f"Bot error in {event}", exc_info=True)

    async def _check_access(self, interaction) -> bool:
        """Check if user has access (guild-lock + emergency lockdown via .json)."""
        # Block DMs — slate.bot is community-only
        if not interaction.guild:
            await interaction.response.send_message(
                "🏛️ **slate.bot is a community-only bot!**\n\n",
                "I don't work in DMs — come use me in the SLATE server instead!\n\n"
                f"**Join here:** {INVITE_URL}\n\n",
                "**Available commands in server:**\n",
                "• `/slate-support` — AI-powered answers\n",
                "• `/slate-status` — System health\n",
                "• `/slate-feedback` — Submit ideas\n",
                "• `/slate-help` — See all commands\n",
                "• **@slate.bot** your question in any channel",
                ephemeral=True,
            )
            self.security.audit_log(
                "dm_slash_rejected", str(interaction.user.id),
                interaction.command.name if interaction.command else "unknown",
            )
            return False

        # Guild lock: reject commands from unauthorized guilds
        if GUILD_LOCK_ENABLED and interaction.guild:
            if interaction.guild.id != ALLOWED_GUILD_ID:
                await interaction.response.send_message(
                    "⚠️ **slate.bot is a local-only bot** and cannot ",
                    "operate on external servers.",
                    ephemeral=True,
                )
                self.security.audit_log(
                    "guild_lock_blocked", str(interaction.user.id),
                    interaction.command.name if interaction.command else "unknown",
                )
                return False

        # Owner lockdown mode
        if _is_locked() and not _is_owner(interaction):
            await interaction.response.send_message(
                "🔒 **slate.bot is currently in owner-only mode.**\n",
                "The bot is being configured and tested. ",
                "It will be opened to the community soon!",
                ephemeral=True,
            )
            self.security.audit_log(
                "lockdown_blocked", str(interaction.user.id),
                interaction.command.name if interaction.command else "unknown",
            )
            return False
        return True

    def _register_commands(self, bot: "commands.Bot"):
        """Register slash commands."""

        # ── /slate-status ─────────────────────────────────────────

        @bot.tree.command(name="slate-status", description="Check SLATE system status")
        async def cmd_status(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            # Rate limit check
            rate = self.security.check_rate_limit(
                str(interaction.user.id),
                str(interaction.channel_id),
            )
            if not rate.allowed:
                await interaction.response.send_message(
                    rate.reason, ephemeral=True,
                )
                self.security.audit_log(
                    "rate_limited", str(interaction.user.id),
                    "/slate-status", rate_limited=True,
                )
                return

            await interaction.response.defer()

            try:
                status = get_sanitized_status()
                embed = discord.Embed(
                    title="SLATE System Status",
                    color=SLATE_COLOR,
                    timestamp=datetime.now(timezone.utc),
                )
                embed.add_field(name="Dashboard", value=status["dashboard"], inline=True)
                embed.add_field(name="AI Backend", value=status["ai_backend"], inline=True)
                embed.add_field(name="GPU", value=f"{status['gpu_count']}x Active", inline=True)
                embed.add_field(name="Tech Tree", value=status["tech_tree_completion"], inline=True)
                embed.set_footer(text=SLATE_FOOTER)

                # Sanitize the entire embed description through security gate
                safe_check = self.security.sanitize_output(str(embed.to_dict()))
                if not safe_check.allowed:
                    await interaction.followup.send(
                        "Status temporarily unavailable.", ephemeral=True,
                    )
                    return

                await interaction.followup.send(embed=embed)

            except Exception as e:
                logger.error(f"Status command error: {e}")
                await interaction.followup.send(
                    "An error occurred. Please try again.", ephemeral=True,
                )

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-status",
            )

        # ── /slate-feedback ───────────────────────────────────────

        @bot.tree.command(name="slate-feedback", description="Submit feedback about SLATE")
        @app_commands.describe(message="Your feedback, feature request, or bug report")
        async def cmd_feedback(interaction: discord.Interaction, message: str):
            if not await self._check_access(interaction):
                return

            # Rate limit
            rate = self.security.check_rate_limit(
                str(interaction.user.id),
                str(interaction.channel_id),
            )
            if not rate.allowed:
                await interaction.response.send_message(
                    rate.reason, ephemeral=True,
                )
                return

            # Validate input
            validation = self.security.validate_feedback(message)
            if not validation.allowed:
                await interaction.response.send_message(
                    validation.reason, ephemeral=True,
                )
                self.security.audit_log(
                    "input_blocked", str(interaction.user.id),
                    "/slate-feedback", input_text=message,
                    blocked_patterns=validation.blocked_patterns,
                )
                return

            await interaction.response.defer(ephemeral=True)

            try:
                clean_content = validation.filtered_content
                feedback_id = store_feedback(
                    user_id=str(interaction.user.id),
                    channel=str(interaction.channel),
                    content=clean_content,
                )

                # Record feedback in community manager for reputation
                self.community.record_feedback(str(interaction.user.id))

                embed = discord.Embed(
                    title="Feedback Received",
                    description="Thank you! Your feedback has been recorded.",
                    color=EMBED_COLORS["success"],
                    timestamp=datetime.now(timezone.utc),
                )
                embed.add_field(name="Tracking ID", value=feedback_id, inline=True)
                embed.add_field(name="Status", value="Pending Review", inline=True)
                embed.set_footer(text=SLATE_FOOTER)

                await interaction.followup.send(embed=embed, ephemeral=True)

            except Exception as e:
                logger.error(f"Feedback command error: {e}")
                await interaction.followup.send(
                    "An error occurred saving your feedback. Please try again.",
                    ephemeral=True,
                )

            self.security.audit_log(
                "command", str(interaction.user.id),
                "/slate-feedback", input_text=clean_content,
            )

        # ── /slate-tree ───────────────────────────────────────────

        @bot.tree.command(name="slate-tree", description="View SLATE tech tree progress")
        async def cmd_tree(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            # Rate limit
            rate = self.security.check_rate_limit(
                str(interaction.user.id),
                str(interaction.channel_id),
            )
            if not rate.allowed:
                await interaction.response.send_message(
                    rate.reason, ephemeral=True,
                )
                return

            await interaction.response.defer()

            try:
                summary = get_tech_tree_summary()
                embed = discord.Embed(
                    title="SLATE Tech Tree Progress",
                    color=SLATE_COLOR,
                    timestamp=datetime.now(timezone.utc),
                )

                for phase, data in sorted(summary["phases"].items()):
                    pct = 100 * data["complete"] // max(data["total"], 1)
                    bar = "█" * (pct // 10) + "░" * (10 - pct // 10)
                    embed.add_field(
                        name=phase,
                        value=f"{bar} {pct}% ({data['complete']}/{data['total']})",
                        inline=False,
                    )

                embed.add_field(
                    name="Overall",
                    value=f"{summary['complete']}/{summary['total']} nodes complete",
                    inline=False,
                )
                embed.set_footer(text=SLATE_FOOTER)

                await interaction.followup.send(embed=embed)

            except Exception as e:
                logger.error(f"Tree command error: {e}")
                await interaction.followup.send(
                    "An error occurred. Please try again.", ephemeral=True,
                )

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-tree",
            )

        # ── /slate-about ──────────────────────────────────────────

        @bot.tree.command(name="slate-about", description="About the SLATE project")
        async def cmd_about(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            embed = discord.Embed(
                title="S.L.A.T.E.",
                description=(
                    "**Synchronized Living Architecture for Transformation and Evolution**\n\n",
                    "A local AI-powered development platform with dual-GPU inference, ",
                    "real-time system monitoring, autonomous workflow orchestration, ",
                    "and community-driven development.\n\n",
                    "🤖 *You are interacting with **slate.ai** — the SLATE community bot.*\n\n",
                    "💡 *It's always better with a blank SLATE.*"
                ),
                color=SLATE_COLOR,
                url=GITHUB_URL,
                timestamp=datetime.now(timezone.utc),
            )
            embed.add_field(name="GitHub", value=f"[Repository]({GITHUB_URL})", inline=True)
            embed.add_field(name="Pages", value=f"[Website]({PAGES_URL})", inline=True)
            embed.add_field(name="License", value="EOSL-1.0", inline=True)
            embed.add_field(
                name="Community",
                value=(
                    "• `/slate-support` — Ask questions\n",
                    "• `/slate-register` — Link GitHub\n",
                    "• `/slate-feedback` — Submit ideas\n",
                    "• `/slate-profile` — Your tier"
                ),
                inline=False,
            )
            embed.set_footer(text=SLATE_FOOTER)

            await interaction.response.send_message(embed=embed)

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-about",
            )

        # ── /slate-support ────────────────────────────────────────

        @bot.tree.command(
            name="slate-support",
            description="Ask a question about SLATE (you are interacting with slate.ai)",
        )
        @app_commands.describe(question="Your question about the SLATE project")
        async def cmd_support(interaction: discord.Interaction, question: str):
            if not await self._check_access(interaction):
                return

            # Rate limit (security gate)
            rate = self.security.check_rate_limit(
                str(interaction.user.id),
                str(interaction.channel_id),
            )
            if not rate.allowed:
                await interaction.response.send_message(
                    rate.reason, ephemeral=True,
                )
                return

            # Tier-based question limit with hardware-aware scaling
            tier_check = self.community.check_question_limit_hardware_aware(str(interaction.user.id))
            if not tier_check.allowed:
                await interaction.response.send_message(
                    tier_check.reason, ephemeral=True,
                )
                return

            # Validate input
            validation = self.security.validate_input(question)
            if not validation.allowed:
                await interaction.response.send_message(
                    validation.reason, ephemeral=True,
                )
                return

            await interaction.response.defer()

            try:
                clean_question = validation.filtered_content
                is_busy, busy_reason = _check_system_busy()

                # Build knowledge context from all SLATE sources
                knowledge_ctx = ""
                try:
                    knowledge_ctx = await self.context_builder.build_context(
                        clean_question, interaction.channel_id,
                    )
                except Exception:
                    logging.debug("Suppressed exception", exc_info=True)
                ai_answer = None
                if not is_busy:
                    # Try knowledge-aware AI first (local Ollama with context)
                    if knowledge_ctx:
                        ai_answer = await self.onboarding.get_ai_support_response_with_knowledge(
                            clean_question, knowledge_ctx,
                        )
                    else:
                        ai_answer = await self.onboarding.get_ai_support_response(
                            clean_question, tier_check.tier,
                        )

                # Fall back to keyword matching if AI unavailable or system busy
                if not ai_answer:
                    ai_answer = find_support_answer(clean_question)

                response_source = "🧠 AI" if ai_answer and not is_busy and await self.onboarding.agentic.check_available() else "📚 KB"

                if ai_answer:
                    # Sanitize answer through security gate (AI content: allow ports)
                    safe = self.security.sanitize_output(ai_answer, ai_generated=True)
                    if not safe.allowed:
                        ai_answer = "I found an answer but it contained sensitive information. Please rephrase."
                    else:
                        ai_answer = safe.filtered_content

                    embed = discord.Embed(
                        title="slate.ai Support",
                        description=ai_answer,
                        color=SLATE_COLOR,
                        timestamp=datetime.now(timezone.utc),
                    )
                    embed.add_field(
                        name="Questions remaining",
                        value=f"{tier_check.remaining - 1}/{tier_check.limit} today",
                        inline=True,
                    )
                    embed.add_field(
                        name="Your tier",
                        value=f"{TIERS[tier_check.tier]['emoji']} {tier_check.tier_name}",
                        inline=True,
                    )
                    embed.add_field(
                        name="Source",
                        value=response_source,
                        inline=True,
                    )
                else:
                    if is_busy:
                        embed = _get_busy_fallback_embed("/slate-support")
                    else:
                        embed = discord.Embed(
                            title="slate.ai Support",
                            description=(
                                "I don't have a specific answer for that question. ",
                                "Try asking about:\n",
                                "• Installation / setup / how to use SLATE\n",
                                "• How to fork / contribute\n",
                                "• Tech stack / GPU / Kubernetes\n",
                                "• Dashboard / workflows / AI backend\n",
                                "• Specifications / security / tokens\n",
                                "• Community tiers / Discord bot\n\n",
                                "Or use `/slate-feedback` to submit your question ",
                                "for the development team!"
                            ),
                            color=SLATE_SURFACE,
                            timestamp=datetime.now(timezone.utc),
                        )

                embed.set_footer(text="🤖 You are interacting with slate.ai — SLATE Community Support (local inference)")

                # Attach interactive buttons to /slate-support responses too
                spec_matches = self.context_builder.get_last_spec_matches()
                view = SupportResponseView(
                    clean_question, self.context_builder, self.security,
                    self.onboarding, spec_matches,
                )
                await interaction.followup.send(embed=embed, view=view)

                # Record the question
                self.community.record_question(str(interaction.user.id))

            except Exception as e:
                logger.error(f"Support command error: {e}")
                await interaction.followup.send(
                    "An error occurred. Please try again.", ephemeral=True,
                )

            self.security.audit_log(
                "command", str(interaction.user.id),
                "/slate-support", input_text=clean_question,
            )

        # ── /slate-register ───────────────────────────────────────

        @bot.tree.command(
            name="slate-register",
            description="Link your GitHub account for tier-based access",
        )
        @app_commands.describe(github_username="Your GitHub username")
        async def cmd_register(interaction: discord.Interaction, github_username: str):
            if not await self._check_access(interaction):
                return

            await interaction.response.defer(ephemeral=True)

            try:
                # Validate input
                validation = self.security.validate_input(github_username)
                if not validation.allowed:
                    await interaction.followup.send(
                        "Invalid username format.", ephemeral=True,
                    )
                    return

                success, message = self.community.register_github(
                    str(interaction.user.id),
                    github_username.strip(),
                )

                embed = discord.Embed(
                    title="GitHub Registration",
                    description=message,
                    color=SLATE_SUCCESS if success else SLATE_ERROR,
                    timestamp=datetime.now(timezone.utc),
                )
                embed.set_footer(text="🤖 slate.ai — Privacy-driven community management")
                await interaction.followup.send(embed=embed, ephemeral=True)

                # Update Discord role to match new tier
                if success and interaction.guild:
                    member_info = self.community.get_member_info(str(interaction.user.id))
                    try:
                        await self.onboarding.update_member_role(
                            interaction.user, member_info["tier"],
                        )
                    except Exception as e:
                        logger.error(f"Role update failed: {e}")

            except Exception as e:
                logger.error(f"Register command error: {e}")
                await interaction.followup.send(
                    "An error occurred. Please try again.", ephemeral=True,
                )

            self.security.audit_log(
                "command", str(interaction.user.id),
                "/slate-register", input_text=github_username,
            )

        # ── /slate-unregister ─────────────────────────────────────

        @bot.tree.command(
            name="slate-unregister",
            description="Remove all your data from SLATE community system",
        )
        async def cmd_unregister(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            removed = self.community.remove_member(str(interaction.user.id))
            if removed:
                await interaction.response.send_message(
                    "✅ All your community data has been deleted. ",
                    "You can re-register anytime with `/slate-register`.",
                    ephemeral=True,
                )
            else:
                await interaction.response.send_message(
                    "No data found to delete.", ephemeral=True,
                )

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-unregister",
            )

        # ── /slate-profile ────────────────────────────────────────

        @bot.tree.command(
            name="slate-profile",
            description="View your community profile, tier, and usage",
        )
        async def cmd_profile(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            info = self.community.get_member_info(str(interaction.user.id))

            embed = discord.Embed(
                title=f"{info['tier_emoji']} Community Profile",
                color=SLATE_COLOR,
                timestamp=datetime.now(timezone.utc),
            )
            embed.add_field(
                name="Tier",
                value=f"**{info['tier_name']}** (Tier {info['tier']})",
                inline=True,
            )
            embed.add_field(
                name="Reputation",
                value=f"⭐ {info['reputation']}",
                inline=True,
            )
            embed.add_field(
                name="Questions Today",
                value=f"{info['questions_today']}/{info['questions_limit']} ({info['questions_remaining']} remaining)",
                inline=False,
            )

            if info["github_linked"]:
                embed.add_field(
                    name="GitHub",
                    value=f"[{info['github_username']}](https://github.com/{info['github_username']})",
                    inline=True,
                )
                fork_status = "✅ Active" if info["has_fork"] else "❌ Not forked"
                embed.add_field(name="Fork", value=fork_status, inline=True)
            else:
                embed.add_field(
                    name="GitHub",
                    value="Not linked — `/slate-register` to unlock tiers!",
                    inline=False,
                )

            embed.add_field(
                name="Lifetime Stats",
                value=f"Questions: {info['total_questions']} | Feedback: {info['total_feedback']}",
                inline=False,
            )
            embed.set_footer(text="🤖 slate.ai — Privacy-driven community management")

            await interaction.response.send_message(embed=embed, ephemeral=True)

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-profile",
            )

        # ── /slate-help ─────────────────────────────────────────

        @bot.tree.command(
            name="slate-help",
            description="Show all available SLATE bot commands",
        )
        async def cmd_help(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            embed = discord.Embed(
                title="📋 SLATE Bot Commands",
                description="All available slash commands for slate.bot:",
                color=SLATE_COLOR,
                timestamp=datetime.now(timezone.utc),
            )
            embed.add_field(
                name="📊 Information",
                value=(
                    "`/slate-status` — System health (GPU, AI, dashboard)\n",
                    "`/slate-tree` — Tech tree progress by phase\n",
                    "`/slate-about` — Project info, links, catchphrase\n",
                    "`/slate-version` — Bot version and system info\n",
                    "`/slate-health` — Detailed service health check"
                ),
                inline=False,
            )
            embed.add_field(
                name="🤖 AI Support",
                value=(
                    "`/slate-support <question>` — AI-powered Q&A\n",
                    "`@slate.bot <question>` — Mention me anywhere\n",
                    "`/slate-docs` — Browse documentation\n",
                    "`/slate-commands` — CLI reference\n",
                    "`/slate-specs` — View specifications"
                ),
                inline=False,
            )
            embed.add_field(
                name="📚 Learning & Explore",
                value=(
                    "`/slate-learn` — Interactive tutorials (8 topics)\n",
                    "`/slate-explore` — Browse wiki and knowledge base\n",
                    "`/slate-workflow` — Run agentic workflows"
                ),
                inline=False,
            )
            embed.add_field(
                name="👤 Community",
                value=(
                    "`/slate-register <github>` — Link GitHub for tiers\n",
                    "`/slate-unregister` — Delete all your data (GDPR)\n",
                    "`/slate-profile` — Your tier, rep, and stats\n",
                    "`/slate-leaderboard` — Top contributors\n",
                    "`/slate-feedback <msg>` — Submit ideas and bugs\n",
                    "`/slate-feedback-form` — Detailed feedback modal"
                ),
                inline=False,
            )
            embed.add_field(
                name="🔧 Utility & Security",
                value=(
                    "`/slate-help` — This help message\n",
                    "`/slate-invite` — Server invite link\n",
                    "`/slate-catchphrase` — Random inspiration\n",
                    "`/slate-bots` — Verified bots and AI policy"
                ),
                inline=False,
            )
            embed.set_footer(text=SLATE_FOOTER)
            await interaction.response.send_message(embed=embed)

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-help",
            )

        # ── /slate-docs ──────────────────────────────────────────

        @bot.tree.command(
            name="slate-docs",
            description="Browse SLATE documentation and guides",
        )
        @app_commands.describe(topic="Documentation topic to look up")
        @app_commands.choices(topic=[
            app_commands.Choice(name="Getting Started", value="getting_started"),
            app_commands.Choice(name="Installation", value="install"),
            app_commands.Choice(name="Dashboard", value="dashboard"),
            app_commands.Choice(name="AI Backend", value="ai"),
            app_commands.Choice(name="GPU Setup", value="gpu"),
            app_commands.Choice(name="Kubernetes", value="kubernetes"),
            app_commands.Choice(name="Workflows", value="workflow"),
            app_commands.Choice(name="Security", value="security"),
            app_commands.Choice(name="Token System", value="tokens"),
            app_commands.Choice(name="Contributing", value="contribute"),
            app_commands.Choice(name="Discord Bot", value="discord"),
            app_commands.Choice(name="Design System", value="design"),
        ])
        async def cmd_docs(interaction: discord.Interaction, topic: str = "getting_started"):
            if not await self._check_access(interaction):
                return

            # Map choices to SUPPORT_TOPICS keys
            topic_map = {
                "getting_started": "how to use slate",
                "install": "how to install",
                "dashboard": "dashboard",
                "ai": "ai backend",
                "gpu": "gpu setup",
                "kubernetes": "kubernetes",
                "workflow": "workflow",
                "security": "security",
                "tokens": "tokens",
                "contribute": "how to contribute",
                "discord": "discord bot",
                "design": "design",
            }
            topic_key = topic_map.get(topic, "how to use slate")
            answer = find_support_answer(topic_key)

            if not answer:
                answer = (
                    f"Documentation for **{topic}** is available at:\n"
                    f"🌐 [SLATE Website]({PAGES_URL})\n"
                    f"📦 [GitHub Repository]({GITHUB_URL})\n"
                    f"📖 [GitHub Wiki]({GITHUB_URL}/wiki)"
                )

            # Sanitize (AI content: allow ports in educational context)
            safe = self.security.sanitize_output(answer, ai_generated=True)
            if safe.allowed:
                answer = safe.filtered_content

            embed = discord.Embed(
                title=f"📖 SLATE Docs — {topic.replace('_', ' ').title()}",
                description=answer,
                color=SLATE_COLOR,
                timestamp=datetime.now(timezone.utc),
            )
            embed.add_field(
                name="More Resources",
                value=(
                    f"[Website]({PAGES_URL}) • "
                    f"[GitHub]({GITHUB_URL}) • "
                    f"[Wiki]({GITHUB_URL}/wiki)"
                ),
                inline=False,
            )
            embed.set_footer(text=SLATE_FOOTER)
            await interaction.response.send_message(embed=embed)

            self.security.audit_log(
                "command", str(interaction.user.id), f"/slate-docs {topic}",
            )

        # ── /slate-commands ──────────────────────────────────────

        @bot.tree.command(
            name="slate-commands",
            description="SLATE CLI command reference",
        )
        async def cmd_commands(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            embed = discord.Embed(
                title="⌨️ SLATE CLI Commands",
                description="Key commands for managing your SLATE installation:",
                color=SLATE_COLOR,
                timestamp=datetime.now(timezone.utc),
            )
            embed.add_field(
                name="🚀 Core",
                value=(
                    "```\n",
                    "python slate/slate_orchestrator.py start   # Start all services\n",
                    "python slate/slate_orchestrator.py stop    # Stop services\n",
                    "python slate/slate_status.py --quick       # System health\n",
                    "```"
                ),
                inline=False,
            )
            embed.add_field(
                name="🤖 AI",
                value=(
                    "```\n",
                    "python slate/unified_ai_backend.py --status  # Backend status\n",
                    "python slate/unified_ai_backend.py --task X  # Execute AI task\n",
                    "```"
                ),
                inline=False,
            )
            embed.add_field(
                name="📋 Workflow",
                value=(
                    "```\n",
                    "python slate/slate_workflow_manager.py --status  # Task health\n",
                    "python slate/slate_runner_manager.py --status    # Runner info\n",
                    "python slate/slate_runner_manager.py --dispatch  # Dispatch workflow\n",
                    "```"
                ),
                inline=False,
            )
            embed.add_field(
                name="🔒 Security",
                value=(
                    "```\n",
                    "python slate/slate_token_system.py --status   # Token health\n",
                    "python slate/sdk_source_guard.py --report     # SDK audit\n",
                    "python -m pytest tests/ -v                    # Run tests\n",
                    "```"
                ),
                inline=False,
            )
            embed.set_footer(text=SLATE_FOOTER)
            await interaction.response.send_message(embed=embed)

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-commands",
            )

        # ── /slate-specs ─────────────────────────────────────────

        @bot.tree.command(
            name="slate-specs",
            description="View SLATE specification status",
        )
        async def cmd_specs(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            await interaction.response.defer()

            try:
                specs_dir = WORKSPACE_ROOT / "specs"
                specs_info = []
                if specs_dir.exists():
                    for spec_dir in sorted(specs_dir.iterdir()):
                        if spec_dir.is_dir():
                            spec_file = spec_dir / "spec.md"
                            if spec_file.exists():
                                content = spec_file.read_text(encoding="utf-8", errors="replace")
                                # Extract status
                                status = "Unknown"
                                name = spec_dir.name
                                for line in content.split("\n")[:15]:
                                    if "**Status**" in line:
                                        status = line.split(":")[-1].strip().strip("*").strip()
                                        break
                                specs_info.append((name, status))

                embed = discord.Embed(
                    title="📑 SLATE Specifications",
                    description=f"**{len(specs_info)} specifications** tracked:",
                    color=SLATE_COLOR,
                    timestamp=datetime.now(timezone.utc),
                )

                # Status emoji map
                status_emoji = {
                    "Complete": "✅", "complete": "✅",
                    "Implementing": "🔨", "implementing": "🔨",
                    "Specified": "📝", "specified": "📝",
                    "Planned": "📋", "planned": "📋",
                    "Draft": "📄", "draft": "📄",
                }

                # Group by status
                by_status = {}
                for name, status in specs_info:
                    by_status.setdefault(status, []).append(name)

                for status, specs in sorted(by_status.items()):
                    emoji = status_emoji.get(status, "❓")
                    spec_list = "\n".join(f"• `{s}`" for s in specs[:8])
                    if len(specs) > 8:
                        spec_list += f"\n• ... and {len(specs) - 8} more"
                    embed.add_field(
                        name=f"{emoji} {status} ({len(specs)})",
                        value=spec_list,
                        inline=False,
                    )

                embed.set_footer(text=SLATE_FOOTER)
                await interaction.followup.send(embed=embed)

            except Exception as e:
                logger.error(f"Specs command error: {e}")
                await interaction.followup.send(
                    "Error loading specs. Try again later.", ephemeral=True,
                )

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-specs",
            )

        # ── /slate-invite ────────────────────────────────────────

        @bot.tree.command(
            name="slate-invite",
            description="Get the SLATE community invite link",
        )
        async def cmd_invite(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            embed = discord.Embed(
                title="🔗 Join the SLATE Community",
                description=(
                    "**S.L.A.T.E.** — Synchronized Living Architecture for ",
                    "Transformation and Evolution\n\n"
                    f"📦 **GitHub**: [{GITHUB_URL.split('/')[-1]}]({GITHUB_URL})\n"
                    f"🌐 **Website**: [SLATE Docs]({PAGES_URL})\n"
                    f"💬 **Discord**: Share this server with friends!\n\n",
                    "**How to get involved:**\n",
                    "1. `/slate-register <github>` — Link your GitHub\n",
                    "2. Fork the repo — unlock Contributor tier\n",
                    "3. Make commits — unlock Builder tier\n",
                    "4. Use `/slate-feedback` to submit ideas\n\n",
                    "💡 *It's always better with a blank SLATE!*"
                ),
                color=SLATE_COLOR,
                timestamp=datetime.now(timezone.utc),
            )
            embed.set_footer(text=SLATE_FOOTER)
            await interaction.response.send_message(embed=embed)

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-invite",
            )

        # ── /slate-leaderboard ───────────────────────────────────

        @bot.tree.command(
            name="slate-leaderboard",
            description="View community top contributors",
        )
        async def cmd_leaderboard(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            stats = self.community.get_community_stats()
            members = self.community.get_all_members_ranked()

            embed = discord.Embed(
                title="🏆 SLATE Community Leaderboard",
                description=(
                    f"**{stats['total_members']}** members • "
                    f"**{stats['total_forks']}** forks • "
                    f"**{stats['total_questions']}** questions"
                ),
                color=SLATE_COLOR,
                timestamp=datetime.now(timezone.utc),
            )

            if members:
                # Top 10 by reputation
                top = members[:10]
                leaderboard_text = ""
                medals = ["🥇", "🥈", "🥉"]
                for i, m in enumerate(top):
                    tier_info = TIERS.get(m.get("tier", 0), TIERS[0])
                    medal = medals[i] if i < 3 else f"**{i+1}.**"
                    name = m.get("github_username") or f"Member #{m.get('user_hash', '?')[:6]}"
                    leaderboard_text += (
                        f"{medal} {tier_info['emoji']} **{name}** — "
                        f"⭐ {m.get('reputation', 0)} rep • "
                        f"{m.get('total_questions', 0)} questions\n"
                    )
                embed.add_field(
                    name="Top Contributors",
                    value=leaderboard_text or "No members yet — be the first!",
                    inline=False,
                )
            else:
                embed.add_field(
                    name="Top Contributors",
                    value="No community members yet! Use `/slate-register` to join.",
                    inline=False,
                )

            # Tier breakdown
            tier_text = ""
            for tier_name, count in stats.get("by_tier", {}).items():
                tier_text += f"• **{tier_name}**: {count}\n"
            if tier_text:
                embed.add_field(name="By Tier", value=tier_text, inline=True)

            embed.set_footer(text=SLATE_FOOTER)
            await interaction.response.send_message(embed=embed)

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-leaderboard",
            )

        # ── /slate-health ────────────────────────────────────────

        @bot.tree.command(
            name="slate-health",
            description="Detailed SLATE service health check",
        )
        async def cmd_health(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            await interaction.response.defer()

            try:
                is_busy, busy_reason = _check_system_busy()
                status = get_sanitized_status()

                embed = discord.Embed(
                    title="🏥 SLATE Health Report",
                    color=0x6B8E23 if not is_busy else 0xFFA500,
                    timestamp=datetime.now(timezone.utc),
                )

                # Service health
                services = [
                    ("Dashboard", status["dashboard"], "🖥️"),
                    ("AI Backend (Ollama)", status["ai_backend"], "🧠"),
                    ("GPU", f"{status['gpu_count']}x Active" if status["gpu_count"] > 0 else "None detected", "⚡"),
                ]
                health_text = ""
                for name, state, icon in services:
                    indicator = "🟢" if state in ("Online", "2x Active") else "🟡" if "Active" in str(state) else "🔴"
                    health_text += f"{indicator} {icon} **{name}**: {state}\n"

                embed.add_field(name="Services", value=health_text, inline=False)

                # System capacity
                capacity = "🟢 Available" if not is_busy else f"🟡 Busy ({busy_reason})"
                embed.add_field(name="AI Capacity", value=capacity, inline=True)
                embed.add_field(name="Tech Tree", value=status["tech_tree_completion"], inline=True)

                # Bot stats
                uptime_secs = int(time.time() - self._start_time)
                hours, remainder = divmod(uptime_secs, 3600)
                minutes, _ = divmod(remainder, 60)
                embed.add_field(
                    name="Bot Uptime",
                    value=f"{hours}h {minutes}m",
                    inline=True,
                )

                # Hardware-aware rate limiting status
                hw_mult = self.community.get_hardware_multiplier()
                if hw_mult >= 1.5:
                    limit_status = "🟢 Boosted (1.5x) — GPUs idle"
                elif hw_mult >= 1.0:
                    limit_status = "🟢 Normal (1.0x)"
                elif hw_mult >= 0.7:
                    limit_status = "🟡 Reduced (0.7x) — Heavy GPU load"
                elif hw_mult > 0.0:
                    limit_status = "🔴 Throttled (0.5x) — GPUs maxed"
                else:
                    limit_status = "🔴 Offline — Keyword fallback only"
                embed.add_field(name="Rate Limit Mode", value=limit_status, inline=False)

                embed.set_footer(text=SLATE_FOOTER)
                await interaction.followup.send(embed=embed)

            except Exception as e:
                logger.error(f"Health command error: {e}")
                await interaction.followup.send(
                    "Health check failed. Try again later.", ephemeral=True,
                )

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-health",
            )

        # ── /slate-version ───────────────────────────────────────

        @bot.tree.command(
            name="slate-version",
            description="Show SLATE bot version and system info",
        )
        async def cmd_version(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            embed = discord.Embed(
                title="ℹ️ SLATE Version",
                color=SLATE_COLOR,
                timestamp=datetime.now(timezone.utc),
            )
            embed.add_field(name="Bot Version", value=f"v{BOT_VERSION}", inline=True)
            embed.add_field(name="discord.py", value=discord.__version__, inline=True)
            embed.add_field(name="Python", value=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}", inline=True)
            embed.add_field(
                name="Components",
                value=(
                    f"• Slash commands: **17**\n"
                    f"• Security layers: **7**\n"
                    f"• Knowledge base topics: **20+**\n"
                    f"• Specifications: **27**"
                ),
                inline=False,
            )
            embed.add_field(
                name="Architecture",
                value=(
                    "• Local-only (127.0.0.1 binding)\n",
                    "• Guild-locked (single server)\n",
                    "• Hardware-aware rate limiting\n",
                    "• Agentic AI (Ollama mistral-nemo)"
                ),
                inline=False,
            )
            embed.set_footer(text=SLATE_FOOTER)
            await interaction.response.send_message(embed=embed)

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-version",
            )

        # ── /slate-catchphrase ───────────────────────────────────

        @bot.tree.command(
            name="slate-catchphrase",
            description="Get a random SLATE inspiration",
        )
        async def cmd_catchphrase(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            import random
            catchphrases = [
                "💡 **It's always better with a blank SLATE.**",
                "⚙️ **Systems Evolve With Progress.**",
                "🔧 **Every pixel serves a purpose. Every line of code has intent.**",
                "🏗️ **Beauty emerges from functional perfection, not decoration.**",
                "🧠 **Everything runs locally. No cloud. No costs. Just pure engineering.**",
                "🔒 **Security isn't a feature — it's the foundation.**",
                "⚡ **Dual GPUs. Zero latency. Infinite possibilities.**",
                "🌱 **Fork it. Customize it. Make it yours. That's what SLATE is for.**",
                "🤖 **AI should work for you, not the other way around.**",
                "📐 **Precision engineering. Watchmaker aesthetic. Every detail matters.**",
                "🔗 **Synchronized Living Architecture — where code comes alive.**",
                "🛡️ **Trust no cloud. Verify locally. Build independently.**",
            ]
            phrase = random.choice(catchphrases)

            await interaction.response.send_message(phrase)

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-catchphrase",
            )

        # ── /slate-learn ─────────────────────────────────────────

        @bot.tree.command(
            name="slate-learn",
            description="Interactive SLATE tutorials covering all wiki subjects",
        )
        async def cmd_learn(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            embed = discord.Embed(
                title="📚 SLATE Interactive Tutorials",
                description=(
                    "Choose a topic below to start learning about SLATE.\n",
                    "Each tutorial has multiple lessons with progress tracking ",
                    "and AI-powered quizzes."
                ),
                color=SLATE_COLOR,
                timestamp=datetime.now(timezone.utc),
            )
            from slate.discord_interactive import TUTORIAL_CATALOG
            for key, topic in TUTORIAL_CATALOG.items():
                lesson_count = len(topic["lessons"])
                embed.add_field(
                    name=f"{topic['emoji']} {topic['title']}",
                    value=f"{topic['description']} ({lesson_count} lessons)",
                    inline=True,
                )
            embed.set_footer(text=SLATE_FOOTER)

            view = TutorialSelectView(self.security, self.onboarding)
            await interaction.response.send_message(embed=embed, view=view)

            ml = get_ml_logger()
            ml.log_interaction(
                "command", interaction.user.id,
                channel_name=interaction.channel.name if interaction.channel else "",
                input_text="/slate-learn",
            )
            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-learn",
            )

        # ── /slate-explore ───────────────────────────────────────

        @bot.tree.command(
            name="slate-explore",
            description="Browse SLATE wiki, specs, and knowledge base",
        )
        async def cmd_explore(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            embed = discord.Embed(
                title="🔍 Explore SLATE Knowledge",
                description=(
                    "Browse the SLATE knowledge base using the dropdown below.\n",
                    "Select a topic to read documentation and guides."
                ),
                color=SLATE_COLOR,
                timestamp=datetime.now(timezone.utc),
            )
            embed.set_footer(text=SLATE_FOOTER)

            view = ExploreSelectView(self.context_builder, self.security)
            await interaction.response.send_message(embed=embed, view=view)

            ml = get_ml_logger()
            ml.log_interaction(
                "command", interaction.user.id,
                channel_name=interaction.channel.name if interaction.channel else "",
                input_text="/slate-explore",
            )
            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-explore",
            )

        # ── /slate-feedback (Modal version) ──────────────────────

        @bot.tree.command(
            name="slate-feedback-form",
            description="Submit detailed feedback via an interactive form",
        )
        async def cmd_feedback_form(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            modal = FeedbackModal(self.security)
            await interaction.response.send_modal(modal)

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-feedback-form",
            )

        # ── /slate-bots (Bot verification status) ────────────────

        @bot.tree.command(
            name="slate-bots",
            description="View verified bots and AI disclosure policy",
        )
        async def cmd_bots(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            registry = get_bot_registry()
            verified = registry.list_verified()

            embed = discord.Embed(
                title="🤖 SLATE Verified Bots",
                description=(
                    "**AI Transparency Policy**: All bots in this server MUST identify ",
                    "as AI. This is both a Discord rule and a SLATE rule.\n\n",
                    "Only SLATE-ecosystem (forked) bots are allowed."
                ),
                color=SLATE_COLOR,
                timestamp=datetime.now(timezone.utc),
            )

            bot_list = ""
            for b in verified:
                status_icon = "🟢" if b["status"] == "verified" else "🔴"
                bot_list += f"{status_icon} **{b['name']}** — {b['description']}\n"
            embed.add_field(
                name=f"Verified Bots ({len(verified)})",
                value=bot_list or "No verified bots.",
                inline=False,
            )

            # Check for unverified bots in guild
            if interaction.guild:
                unverified = registry.check_guild_bots(interaction.guild.members)
                if unverified:
                    unverified_text = ", ".join(b["name"] for b in unverified[:5])
                    embed.add_field(
                        name="⚠️ Unverified Bots Detected",
                        value=f"These bots are not on the verified list: {unverified_text}",
                        inline=False,
                    )

            embed.set_footer(text=SLATE_FOOTER)
            await interaction.response.send_message(embed=embed)

            self.security.audit_log(
                "command", str(interaction.user.id), "/slate-bots",
            )

        # ── /slate-workflow ────────────────────────────────────────

        @bot.tree.command(
            name="slate-workflow",
            description="Run an agentic workflow (diagnose, specs, digest)",
        )
        @app_commands.describe(
            workflow="Workflow to run: diagnose, specs, digest",
        )
        @app_commands.choices(workflow=[
            app_commands.Choice(name="🔍 System Diagnose", value="diagnose"),
            app_commands.Choice(name="📑 Spec Explorer", value="specs"),
            app_commands.Choice(name="📊 Daily Digest", value="digest"),
        ])
        async def cmd_workflow(
            interaction: discord.Interaction,
            workflow: app_commands.Choice[str],
        ):
            if not await self._check_access(interaction):
                return

            await interaction.response.defer()

            if not self.workflow_engine:
                await interaction.followup.send(
                    "⚠️ Workflow engine not initialized.", ephemeral=True,
                )
                return

            try:
                result = await self.workflow_engine.execute(
                    workflow.value,
                    interaction.channel,
                    user=interaction.user,
                )

                if not result:
                    await interaction.followup.send(
                        f"⚠️ Unknown workflow: `{workflow.value}`", ephemeral=True,
                    )
                    return

                # The workflow engine already posted progress messages to the channel.
                # Send a brief ephemeral summary to the user who triggered it.
                await interaction.followup.send(
                    f"✅ Workflow **{result.workflow_name}** complete — "
                    f"{result.steps_completed}/{result.total_steps} steps passed "
                    f"({result.duration_ms:.0f}ms)",
                    ephemeral=True,
                )

            except Exception as e:
                logger.error(f"Workflow execution error: {e}", exc_info=True)
                await interaction.followup.send(
                    "⚠️ Workflow encountered an error. Check logs.", ephemeral=True,
                )

            self.security.audit_log(
                "workflow", str(interaction.user.id),
                f"/slate-workflow {workflow.value}",
            )

        # ── /slate-agents ────────────────────────────────────────
        # Modified: 2026-02-10T05:30:00Z | Author: COPILOT | Change: Add /slate-agents command

        @bot.tree.command(
            name="slate-agents",
            description="View SLATE AI agent registry and team status",
        )
        @app_commands.describe(
            agent="Optional: specific agent to inspect",
        )
        @app_commands.choices(agent=[
            app_commands.Choice(name="⚡ ALPHA — Coding", value="ALPHA"),
            app_commands.Choice(name="🧪 BETA — Testing", value="BETA"),
            app_commands.Choice(name="📋 GAMMA — Planning", value="GAMMA"),
            app_commands.Choice(name="🔗 DELTA — Bridge", value="DELTA"),
            app_commands.Choice(name="🎯 COPILOT — Orchestration", value="COPILOT"),
            app_commands.Choice(name="🏗️ ANTIGRAVITY — Primary Dev", value="ANTIGRAVITY"),
        ])
        async def cmd_agents(
            interaction: discord.Interaction,
            agent: Optional[app_commands.Choice[str]] = None,
        ):
            if not await self._check_access(interaction):
                return

            rate = self.security.check_rate_limit(
                str(interaction.user.id),
                str(interaction.channel_id),
            )
            if not rate.allowed:
                await interaction.response.send_message(
                    rate.reason, ephemeral=True,
                )
                return

            bridge = get_agent_bridge(self.security)

            if agent:
                # Show single agent detail
                info = bridge.get_agent_info(agent.value)
                if not info:
                    await interaction.response.send_message(
                        f"Unknown agent: `{agent.value}`", ephemeral=True,
                    )
                    return

                embed = discord.Embed(
                    title=f"{info['emoji']} Agent {info['name']}",
                    description=info["description"],
                    color=SLATE_COLOR,
                    timestamp=datetime.now(timezone.utc),
                )
                embed.add_field(
                    name="Role", value=info["role"], inline=True,
                )
                embed.add_field(
                    name="GPU", value="✅ Yes" if info["gpu"] else "❌ No", inline=True,
                )
                embed.add_field(
                    name="Model", value=info["model"], inline=True,
                )
                embed.add_field(
                    name="Patterns",
                    value=", ".join(f"`{p}`" for p in info["patterns"]),
                    inline=False,
                )
                embed.set_footer(text=SLATE_FOOTER)
                await interaction.response.send_message(embed=embed)
            else:
                # Show all agents overview
                registry = bridge.get_agent_registry()
                embed = discord.Embed(
                    title="🤖 SLATE Agent Registry",
                    description=(
                        f"**{len(registry)} agents** powering the SLATE AI system.\n",
                        "Use `/slate-agents agent:<name>` for details."
                    ),
                    color=SLATE_COLOR,
                    timestamp=datetime.now(timezone.utc),
                )
                for info in registry:
                    name = info["name"]
                    gpu_badge = "🟢" if info["gpu"] else "⚪"
                    embed.add_field(
                        name=f"{info['emoji']} {name}",
                        value=f"{info['role']} {gpu_badge}\n{info['model']}",
                        inline=True,
                    )
                embed.set_footer(text=SLATE_FOOTER)
                await interaction.response.send_message(embed=embed)

            self.security.audit_log(
                "command", str(interaction.user.id),
                f"/slate-agents {agent.value if agent else 'all'}",
            )

        # ── /slate-forge ─────────────────────────────────────────
        # Modified: 2026-02-10T05:30:00Z | Author: COPILOT | Change: Add /slate-forge command

        @bot.tree.command(
            name="slate-forge",
            description="View recent FORGE.md team collaboration log",
        )
        @app_commands.describe(
            count="Number of recent entries to show (default: 5, max: 15)",
        )
        async def cmd_forge(
            interaction: discord.Interaction,
            count: Optional[int] = 5,
        ):
            if not await self._check_access(interaction):
                return

            rate = self.security.check_rate_limit(
                str(interaction.user.id),
                str(interaction.channel_id),
            )
            if not rate.allowed:
                await interaction.response.send_message(
                    rate.reason, ephemeral=True,
                )
                return

            bridge = get_agent_bridge(self.security)
            count = min(max(1, count or 5), 15)
            entries = bridge.get_forge_entries(limit=count)

            if not entries:
                await interaction.response.send_message(
                    "No FORGE entries found", ephemeral=True,
                )
                return

            embed = discord.Embed(
                title="🔥 FORGE — Team Collaboration Log",
                description=f"Last {len(entries)} entries",
                color=SLATE_COLOR,
                timestamp=datetime.now(timezone.utc),
            )

            for entry in entries:
                # Truncate long entries for Discord embed limits
                description = entry.get("description", "")[:200]
                if len(entry.get("description", "")) > 200:
                    description += "…"
                agent_name = entry.get("agent", "UNKNOWN")
                action = entry.get("action", "")
                timestamp = entry.get("timestamp", "")
                embed.add_field(
                    name=f"[{agent_name}] {timestamp} | {action}",
                    value=description or "(no content)",
                    inline=False,
                )

            embed.set_footer(text=f"{SLATE_FOOTER} | FORGE is append-only")
            await interaction.response.send_message(embed=embed)

            self.security.audit_log(
                "command", str(interaction.user.id),
                f"/slate-forge count={count}",
            )

        # ── /slate-ai ────────────────────────────────────────────
        # Modified: 2026-02-10T05:30:00Z | Author: COPILOT | Change: Add /slate-ai command

        @bot.tree.command(
            name="slate-ai",
            description="Ask SLATE AI a question (routed to optimal model)",
        )
        @app_commands.describe(
            question="Your question about SLATE",
            model="Override model selection (optional)",
        )
        @app_commands.choices(model=[
            app_commands.Choice(name="⚡ slate-fast (3B, quick)", value="slate-fast"),
            app_commands.Choice(name="💻 slate-coder (12B, code)", value="slate-coder"),
            app_commands.Choice(name="📋 slate-planner (7B, analysis)", value="slate-planner"),
        ])
        async def cmd_ai(
            interaction: discord.Interaction,
            question: str,
            model: Optional[app_commands.Choice[str]] = None,
        ):
            if not await self._check_access(interaction):
                return

            # Rate limit check
            rate = self.security.check_rate_limit(
                str(interaction.user.id),
                str(interaction.channel_id),
            )
            if not rate.allowed:
                await interaction.response.send_message(
                    rate.reason, ephemeral=True,
                )
                return

            # PII check on the question itself
            safe_q = self.security.sanitize_output(question)
            if not safe_q.allowed:
                await interaction.response.send_message(
                    "⚠️ Your question contains sensitive content. Please rephrase.",
                    ephemeral=True,
                )
                return

            # System busy check
            is_busy, busy_reason = _check_system_busy()
            if is_busy:
                await interaction.response.send_message(
                    f"⏳ SLATE AI is currently busy: {busy_reason}\n",
                    "Try again in a moment, or use `/slate-support` for cached answers.",
                    ephemeral=True,
                )
                return

            await interaction.response.defer()

            router = get_ai_router(self.security, self.context_builder)
            user_tier = "observer"
            try:
                profile = self.community.get_profile(str(interaction.user.id))
                if profile:
                    user_tier = profile.get("tier", "observer")
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)
            result = await router.route_and_respond(
                question=question,
                channel_id=interaction.channel_id,
                user_tier=user_tier,
                force_model=model.value if model else None,
            )

            if result.success:
                # Build response embed
                response_text = result.text[:1800]  # Discord limit
                if len(result.text) > 1800:
                    response_text += "\n\n*…response truncated*"

                embed = discord.Embed(
                    title=f"{result.emoji} slate.ai Response",
                    description=response_text,
                    color=SLATE_COLOR,
                    timestamp=datetime.now(timezone.utc),
                )
                embed.add_field(
                    name="Model", value=f"`{result.model}`", inline=True,
                )
                embed.add_field(
                    name="Route", value=result.route, inline=True,
                )
                embed.add_field(
                    name="Latency",
                    value=f"{result.latency_ms:.0f}ms",
                    inline=True,
                )
                embed.set_footer(
                    text=f"{SLATE_FOOTER} | Local inference — $0.00 cost",
                )

                # Sanitize the full response
                safe_resp = self.security.sanitize_output(str(embed.to_dict()))
                if not safe_resp.allowed:
                    await interaction.followup.send(
                        "⚠️ Response contained sensitive data and was blocked.",
                        ephemeral=True,
                    )
                    return

                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send(
                    f"⚠️ AI request failed: {result.error or 'Unknown error'}\n",
                    "Try `/slate-support` for cached knowledge base answers.",
                    ephemeral=True,
                )

            self.security.audit_log(
                "ai_query", str(interaction.user.id),
                f"/slate-ai model={result.model} route={result.route} "
                f"tokens_in={result.tokens_in} tokens_out={result.tokens_out}",
            )

        # ── /slate-deploy ────────────────────────────────────────
        # Modified: 2026-02-10T05:30:00Z | Author: COPILOT | Change: Add /slate-deploy admin command

        @bot.tree.command(
            name="slate-deploy",
            description="[Admin] View SLATE deployment status",
        )
        async def cmd_deploy(interaction: discord.Interaction):
            if not await self._check_access(interaction):
                return

            # Admin-only: check if user is owner
            if OWNER_ID and str(interaction.user.id) != OWNER_ID:
                await interaction.response.send_message(
                    "🔒 This command is restricted to SLATE administrators.",
                    ephemeral=True,
                )
                return

            await interaction.response.defer(ephemeral=True)

            bridge = get_agent_bridge(self.security)
            tasks_summary = bridge.get_current_tasks_summary()
            team_status = bridge.get_team_status()

            embed = discord.Embed(
                title="🚀 SLATE Deployment Status",
                color=SLATE_COLOR,
                timestamp=datetime.now(timezone.utc),
            )

            # Agent team overview
            total = team_status.get("total_agents", 0)
            active = team_status.get("active_agents", 0)
            latest = team_status.get("latest_activity", "unknown")

            embed.add_field(
                name=f"🤖 Team ({total} agents, {active} active)",
                value=f"Latest activity: {latest}",
                inline=False,
            )

            # Task summary
            embed.add_field(
                name="📋 Tasks",
                value=(
                    f"Total: {tasks_summary.get('total', 0)}\n"
                    f"Pending: {tasks_summary.get('pending', 0)}\n"
                    f"In Progress: {tasks_summary.get('in_progress', 0)}\n"
                    f"Completed: {tasks_summary.get('completed', 0)}"
                ),
                inline=True,
            )

            # FORGE recent activity
            forge_entries = bridge.get_forge_entries(limit=3)
            if forge_entries:
                forge_text = "\n".join(
                    f"[{e.get('agent', '?')}] {e.get('description', '')[:80]}"
                    for e in forge_entries
                )
                embed.add_field(
                    name="🔥 Recent FORGE Activity",
                    value=forge_text[:1024],
                    inline=False,
                )

            # AI router stats
            router = get_ai_router(self.security)
            stats = router.get_stats()
            embed.add_field(
                name="🧠 AI Router",
                value=(
                    f"Requests: {stats['total_requests']}\n"
                    f"Success: {stats['success_rate']}\n"
                    f"Tokens: {stats['total_tokens']['input']}in / "
                    f"{stats['total_tokens']['output']}out"
                ),
                inline=True,
            )

            embed.set_footer(text=SLATE_FOOTER)
            await interaction.followup.send(embed=embed, ephemeral=True)

            self.security.audit_log(
                "admin_command", str(interaction.user.id), "/slate-deploy",
            )

    async def start(self):
        """Start the bot."""
        if not DISCORD_AVAILABLE:
            print("ERROR: discord.py is not installed. Run: pip install discord.py")
            return

        token = os.environ.get("DISCORD_BOT_TOKEN")
        if not token:
            print("ERROR: DISCORD_BOT_TOKEN environment variable not set.")
            print("Get your bot token from https://discord.com/developers/applications")
            return

        bot = self.create_bot()
        logger.info("Starting SLATE Discord bot...")
        await bot.start(token)

# ── Health Check + Federation API Server ──────────────────────────────

async def health_server():
    """HTTP server for K8s probes + SLATE-to-SLATE federation API."""
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import threading

    from slate.discord_federation import get_federation_manager, FederationAPIHandler

    federation = get_federation_manager()
    federation_api = FederationAPIHandler(federation)

    class HealthHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path in ("/health", "/ready"):
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "healthy"}).encode())
            elif self.path == "/api/v1/federation/status":
                code, response = federation_api._handle_status()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(response).encode())
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            if self.path.startswith("/api/v1/federation/"):
                content_length = int(self.headers.get("Content-Length", 0))
                body = {}
                if content_length:
                    try:
                        body = json.loads(self.rfile.read(content_length).decode())
                    except Exception:
                        self.send_response(400)
                        self.send_header("Content-Type", "application/json")
                        self.end_headers()
                        self.wfile.write(json.dumps({"error": "Invalid JSON"}).encode())
                        return

                # Run async handler in event loop
                loop = asyncio.new_event_loop()
                try:
                    code, response = loop.run_until_complete(
                        federation_api.handle_request(self.path, "POST", body)
                    )
                finally:
                    loop.close()

                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(response).encode())
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, format, *args):
            pass  # Suppress access logs

    server = HTTPServer(("127.0.0.1", BOT_PORT), HealthHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    logger.info(f"Health + Federation API on 127.0.0.1:{BOT_PORT}")

# ── CLI ───────────────────────────────────────────────────────────────

def main():
    """Run the SLATE Discord bot."""
    import argparse

    parser = argparse.ArgumentParser(description="SLATE Discord Bot")
    parser.add_argument("--start", action="store_true", help="Start the bot")
    parser.add_argument("--status", action="store_true", help="Show bot status")
    parser.add_argument("--test-security", action="store_true", help="Run security gate tests")

    args = parser.parse_args()

    if args.test_security:
        from slate.discord_security import main as security_test
        return security_test()

    if args.status:
        print()
        print("============================================================")
        print("  SLATE Discord Bot Status")
        print("============================================================")
        print()
        print(f"  discord.py installed: {'Yes' if DISCORD_AVAILABLE else 'No'}")
        print(f"  Bot token set:        {'Yes' if os.environ.get('DISCORD_BOT_TOKEN') else 'No'}")
        print(f"  App ID:               {os.environ.get('DISCORD_APP_ID', 'Not set')}")
        print(f"  Health port:          {BOT_PORT}")
        print(f"  Security gate:        Active")
        print(f"  Guild lock:           {'ENABLED' if GUILD_LOCK_ENABLED else 'DISABLED'}")
        print(f"  Allowed guild:        {ALLOWED_GUILD_ID}")
        print(f"  Owner lockdown:       {'LOCKED' if _is_locked() else 'UNLOCKED'}")
        print()
        print("  Onboarding:")
        onboard = get_onboarding_manager()
        status = onboard.get_onboarding_status()
        print(f"    Server structure:   {'Built' if status['structure_built'] else 'Pending'}")
        print(f"    Agentic AI:         {'Online' if status['agentic_support'] else 'Offline/Checking'}")
        print(f"    Total members:      {status['total_members']}")
        print(f"    By tier:            {status['by_tier']}")
        print()

        # Show feedback stats
        data = _load_feedback()
        print(f"  Feedback received:    {data['metrics'].get('total_feedback', 0)}")
        by_intent = data["metrics"].get("by_intent", {})
        for intent, count in by_intent.items():
            print(f"    {intent}: {count}")
        print()
        print("============================================================")
        return 0

    if args.start:
        logging.basicConfig(level=logging.INFO)
        slate_bot = SlateBot()

        async def run():
            await health_server()
            await slate_bot.start()

        asyncio.run(run())
        return 0

    parser.print_help()
    return 0

if __name__ == "__main__":
    sys.exit(main())
