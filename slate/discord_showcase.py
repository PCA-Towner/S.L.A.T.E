#!/usr/bin/env python3
"""
SLATE Discord Showcase Scheduler — Automated System Presence
=============================================================
Modified: 2026-02-09T23:00:00Z | Author: Claude Opus 4.6 | Change: Initial creation

Posts periodic automated messages to demonstrate SLATE is alive and working.
Designed to impress new users who join the Discord and see an active, intelligent system.

Showcase types:
  1. System Pulse    — Hourly health check (no GPU needed)
  2. Tech Progress   — Every 4h tech tree update
  3. Daily Insight   — AI-generated insight (needs GPU)
  4. Feature Spotlight — Daily feature highlight (needs GPU)
"""

import asyncio
import json
import logging
import os
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).parent.parent
logger = logging.getLogger("slate.showcase")

# Brand constants
SLATE_COLOR = 0xB85A3C
SLATE_ACCENT = 0x1B3A4B
SLATE_FOOTER = "slate.ai — It's always better with a blank SLATE"

# Configuration
SHOWCASE_ENABLED = os.environ.get("SHOWCASE_ENABLED", "true").lower() == "true"
SHOWCASE_CHANNEL = os.environ.get("SHOWCASE_CHANNEL", "slate-status")

# Fun facts / tips for rotation
SLATE_TIPS = [
    "SLATE runs entirely on local hardware — zero cloud API costs.",
    "The Watchmaker design philosophy means every UI element serves a purpose.",
    "SLATE uses dual RTX 5070 Ti GPUs for parallel local inference.",
    "All 26+ specifications follow a lifecycle: draft → specified → complete.",
    "The tech tree tracks every feature from concept to deployment.",
    "Community feedback from Discord flows directly into the development pipeline.",
    "ActionGuard validates every command before execution — security first.",
    "SLATE's AI backend routes tasks across Ollama, Claude Code, and Foundry Local.",
    "Fork-based engagement: link your GitHub, fork SLATE, and unlock higher tiers.",
    "Use /slate-support to ask questions — powered by local Ollama AI inference.",
    "The SLATE VS Code extension provides an evolving schematic background.",
    "SLATE was created by Daniel Perry — systems that evolve with progress.",
    "The bot you're talking to runs 100% locally on SLATE's hardware.",
    "SLATE's autonomous loop can self-heal stale tasks and maintain the codebase.",
    "Kubernetes deployment provides a containerized local cloud infrastructure.",
]

class ShowcaseScheduler:
    """
    Posts periodic automated messages to demonstrate system activity.
    Hardware-aware: skips GPU-intensive showcases when system is busy.
    """

    # (interval_seconds, showcase_type, requires_gpu)
    SCHEDULES = [
        (3600,  "system_pulse",     False),  # Every hour
        (14400, "tech_progress",    False),  # Every 4 hours
        (28800, "daily_insight",    True),   # Every 8 hours
        (86400, "feature_spotlight", True),  # Every 24 hours
    ]

    def __init__(self, bot, security_gate):
        self.bot = bot
        self.security = security_gate
        self._last_run: dict[str, float] = {}
        self._tip_index = 0
        self._running = False

    def _get_showcase_channel(self):
        """Find the showcase channel in the guild."""
        for guild in self.bot.guilds:
            for channel in guild.text_channels:
                if channel.name == SHOWCASE_CHANNEL:
                    return channel
        # Fallback: try "general"
        for guild in self.bot.guilds:
            for channel in guild.text_channels:
                if channel.name == "general":
                    return channel
        return None

    async def run_loop(self):
        """Main showcase loop — checks schedules and posts when due."""
        if not SHOWCASE_ENABLED:
            logger.info("Showcase scheduler disabled")
            return

        self._running = True
        logger.info("Showcase scheduler started")

        # Wait for bot to be fully ready
        await asyncio.sleep(30)

        while self._running:
            try:
                now = time.time()

                for interval, showcase_type, requires_gpu in self.SCHEDULES:
                    last = self._last_run.get(showcase_type, 0)
                    if (now - last) >= interval:
                        # Check GPU availability for GPU-requiring showcases
                        if requires_gpu:
                            from slate.slate_discord_bot import _check_system_busy
                            is_busy, _ = _check_system_busy()
                            if is_busy:
                                # Reschedule: try again in 15 minutes
                                self._last_run[showcase_type] = now - interval + 900
                                continue

                        # Run the showcase
                        channel = self._get_showcase_channel()
                        if channel:
                            try:
                                await self._post_showcase(channel, showcase_type)
                                self._last_run[showcase_type] = now
                            except Exception as e:
                                logger.error(f"Showcase {showcase_type} failed: {e}")
                                self._last_run[showcase_type] = now  # Don't retry immediately

            except Exception as e:
                logger.error(f"Showcase loop error: {e}")

            await asyncio.sleep(60)  # Check every minute

    def stop(self):
        """Stop the showcase loop."""
        self._running = False

    async def _post_showcase(self, channel, showcase_type: str):
        """Post a showcase message to the channel."""

        if showcase_type == "system_pulse":
            embed = await self._build_system_pulse()
        elif showcase_type == "tech_progress":
            embed = await self._build_tech_progress()
        elif showcase_type == "daily_insight":
            embed = await self._build_daily_insight()
        elif showcase_type == "feature_spotlight":
            embed = await self._build_feature_spotlight()
        else:
            return

        if embed:
            await channel.send(embed=embed)
            logger.info(f"Showcase posted: {showcase_type}")

    # ── System Pulse (hourly, no GPU) ────────────────────────────

    async def _build_system_pulse(self):
        """Build a system pulse embed showing current health."""
        import discord

        now = datetime.now(timezone.utc)
        time_str = now.strftime("%I:%M %p UTC")

        # Check Ollama
        ollama_status = "● Offline"
        models_loaded = 0
        try:
            req = urllib.request.Request("http://127.0.0.1:11434/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=3) as resp:
                result = json.loads(resp.read().decode())
                models = result.get("models", [])
                models_loaded = len(models)
                ollama_status = "● Online"
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        # Check GPUs
        gpu_info = "N/A"
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=3
            )
            if result.returncode == 0:
                gpus = []
                for i, line in enumerate(result.stdout.strip().split("\n")):
                    parts = [p.strip() for p in line.split(",")]
                    if len(parts) >= 2:
                        gpus.append(f"GPU {i}  ● {parts[0]}% ({parts[1]}°C)")
                gpu_info = "\n".join(gpus) if gpus else "N/A"
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        # Check tasks
        task_info = "No queue"
        try:
            tasks_path = WORKSPACE_ROOT / "current_tasks.json"
            if tasks_path.exists():
                tasks = json.loads(tasks_path.read_text(encoding="utf-8"))
                task_list = tasks.get("tasks", [])
                active = sum(1 for t in task_list if t.get("status") in ("pending", "in-progress"))
                task_info = f"{active} active"
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        # Get rotating tip
        tip = SLATE_TIPS[self._tip_index % len(SLATE_TIPS)]
        self._tip_index += 1

        description = (
            f"```\n"
            f"  Ollama      {ollama_status:16s}│  {gpu_info.split(chr(10))[0] if gpu_info != 'N/A' else 'GPU  N/A'}\n"
            f"  Models      {models_loaded} loaded{' ' * (10 - len(str(models_loaded)))}"
        )

        if gpu_info != "N/A" and "\n" in gpu_info:
            description += f"│  {gpu_info.split(chr(10))[1]}\n"
        else:
            description += "│\n"

        description += (
            f"  Tasks       {task_info:16s}│\n"
            f"```\n"
            f"💡 *{tip}*"
        )

        embed = discord.Embed(
            title=f"🔧 SLATE System Pulse — {time_str}",
            description=description,
            color=SLATE_COLOR,
            timestamp=now,
        )
        embed.set_footer(text=SLATE_FOOTER)
        return embed

    # ── Tech Tree Progress (every 4h) ────────────────────────────

    async def _build_tech_progress(self):
        """Build a tech tree progress embed."""
        import discord

        tree_path = WORKSPACE_ROOT / ".slate_tech_tree" / "tech_tree.json"
        if not tree_path.exists():
            return None

        try:
            tree = json.loads(tree_path.read_text(encoding="utf-8"))
        except Exception:
            return None

        nodes = tree.get("nodes", [])
        if not nodes:
            return None

        # Count by phase
        phases: dict[str, dict] = {}
        for node in nodes:
            phase = node.get("phase", "unknown")
            if phase not in phases:
                phases[phase] = {"total": 0, "complete": 0}
            phases[phase]["total"] += 1
            if node.get("status") == "complete":
                phases[phase]["complete"] += 1

        total = len(nodes)
        completed = sum(1 for n in nodes if n.get("status") == "complete")
        overall_pct = int((completed / total) * 100) if total else 0

        # Build progress bars
        lines = []
        for phase_name, counts in sorted(phases.items()):
            pct = int((counts["complete"] / counts["total"]) * 100) if counts["total"] else 0
            filled = pct // 5
            bar = "█" * filled + "░" * (20 - filled)
            lines.append(f"**{phase_name}:** `{bar}` {pct}% ({counts['complete']}/{counts['total']})")

        # Find recently completed nodes
        recent = [n.get("name", "Unknown") for n in nodes if n.get("status") == "complete"][-3:]

        description = "\n".join(lines)
        description += f"\n\n📈 **Overall: {overall_pct}% complete** ({completed}/{total} nodes)"
        if recent:
            description += f"\n🆕 Recent: {', '.join(recent)}"

        embed = discord.Embed(
            title="🌳 Tech Tree Update",
            description=description,
            color=SLATE_ACCENT,
            timestamp=datetime.now(timezone.utc),
        )
        embed.set_footer(text="slate.bot • Use /slate-tree for details")
        return embed

    # ── Daily Insight (AI-generated, needs GPU) ──────────────────

    async def _build_daily_insight(self):
        """Build an AI-generated insight about SLATE."""
        import discord

        # Try to get an AI-generated insight
        insight = None
        try:
            from slate.discord_onboarding import get_onboarding_manager
            onboarding = get_onboarding_manager()
            insight = await onboarding.get_ai_support_response(
                "Generate a single interesting technical insight about the SLATE platform. "
                "Focus on one of: dual-GPU architecture, local-first AI, spec-driven development, "
                "or Watchmaker design philosophy. Keep it to 2-3 sentences. Be specific and technical."
            )
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        if not insight:
            insight = SLATE_TIPS[self._tip_index % len(SLATE_TIPS)]
            self._tip_index += 1

        # Sanitize
        safe = self.security.sanitize_output(insight)
        if safe.allowed:
            insight = safe.filtered_content
        else:
            insight = "SLATE continues to evolve with progress."

        embed = discord.Embed(
            title="🧠 SLATE Daily Insight",
            description=f"*\"{insight}\"*",
            color=SLATE_COLOR,
            timestamp=datetime.now(timezone.utc),
        )

        # Add stats if available
        stats_line = ""
        try:
            from slate.slate_community import get_community_manager
            cm = get_community_manager()
            stats = cm.get_community_stats()
            stats_line = f"📊 Community: {stats.get('total_members', 0)} members | {stats.get('total_questions', 0)} questions answered"
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        if stats_line:
            embed.add_field(name="", value=stats_line, inline=False)

        embed.set_footer(text=SLATE_FOOTER)
        return embed

    # ── Feature Spotlight (daily, needs GPU) ─────────────────────

    async def _build_feature_spotlight(self):
        """Build a feature spotlight embed highlighting a SLATE capability."""
        import discord

        # Rotate through features
        features = [
            {
                "title": "Agentic Workflow System",
                "desc": "SLATE's autonomous workflow system processes tasks through a multi-GPU pipeline. Tasks flow from GitHub Issues → task queue → AI execution → PR completion — all locally.",
                "commands": "/slate-status, /slate-workflow",
            },
            {
                "title": "Dual-GPU AI Inference",
                "desc": "Two RTX 5070 Ti GPUs run parallel local inference. Ollama, Foundry Local, and Claude Code provide zero-cost AI across code generation, review, and analysis.",
                "commands": "/slate-health, @slate.bot",
            },
            {
                "title": "Community Tier System",
                "desc": "Fork-based engagement: Link your GitHub → Fork SLATE → Make commits → Unlock higher tiers with more daily questions and exclusive channels.",
                "commands": "/slate-register, /slate-profile",
            },
            {
                "title": "Spec-Driven Development",
                "desc": "All features follow a specification lifecycle: draft → specified → planned → implementing → complete. 26+ specs drive SLATE's evolution.",
                "commands": "/slate-specs, /slate-tree",
            },
            {
                "title": "Watchmaker Design Philosophy",
                "desc": "Every UI element serves a purpose — like a precision timepiece. Gear icons rotate when processing, status jewels show health, flow lines animate data paths.",
                "commands": "/slate-about, /slate-docs",
            },
            {
                "title": "Discord Community Bot",
                "desc": "slate.bot runs entirely on local Ollama inference. It detects SLATE questions, auto-responds, maintains conversations, and executes agentic workflows.",
                "commands": "@slate.bot, /slate-help",
            },
        ]

        feature = features[self._tip_index % len(features)]
        self._tip_index += 1

        embed = discord.Embed(
            title=f"✨ Feature Spotlight: {feature['title']}",
            description=feature["desc"],
            color=SLATE_COLOR,
            timestamp=datetime.now(timezone.utc),
        )
        embed.add_field(
            name="Try It",
            value=f"`{feature['commands']}`",
            inline=False,
        )
        embed.add_field(
            name="Learn More",
            value=f"[GitHub](https://github.com/SynchronizedLivingArchitecture/S.L.A.T.E) • "
                  f"[Docs](https://synchronizedlivingarchitecture.github.io/S.L.A.T.E/) • "
                  f"[Discussions](https://github.com/SynchronizedLivingArchitecture/S.L.A.T.E/discussions)",
            inline=False,
        )
        embed.set_footer(text=SLATE_FOOTER)
        return embed

    # ── Manual Trigger ───────────────────────────────────────────

    async def post_now(self, channel, showcase_type: str):
        """Manually trigger a specific showcase. Used by /slate-workflow digest."""
        await self._post_showcase(channel, showcase_type)
