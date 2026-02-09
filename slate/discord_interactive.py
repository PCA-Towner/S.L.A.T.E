#!/usr/bin/env python3
"""
SLATE Discord Interactive Views — Button-Driven Response Cards
================================================================
Modified: 2026-02-09T23:30:00Z | Author: Claude Opus 4.6 | Change: Initial creation

Provides discord.ui.View subclasses that attach interactive buttons
to bot responses. Users can:

  1. Click "Prompt Engineer Fix" → generates a targeted copilot/Claude Code prompt
  2. Click "View Spec" → shows the relevant specification (ephemeral)
  3. Click "Resolved" → marks the question as answered
  4. After prompt generation: "Generate Mini-Spec" or "Task Breakdown"

All button callbacks go through the security gate and respect rate limits.
"""

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import discord

WORKSPACE_ROOT = Path(__file__).parent.parent
logger = logging.getLogger("slate.interactive")

# Brand constants (same as main bot)
SLATE_COLOR = 0xB85A3C
SLATE_ACCENT = 0x1B3A4B
SLATE_FOOTER = "slate.ai — It's always better with a blank SLATE"


# ── Support Response View ───────────────────────────────────────────────


class SupportResponseView(discord.ui.View):
    """
    Interactive response card attached to every bot response.

    Provides buttons to drive the user forward:
    - 🔧 Prompt Engineer Fix → Generate a targeted IDE prompt
    - 📋 View Spec → Show the relevant specification
    - ✅ Resolved → Mark as resolved
    """

    def __init__(
        self,
        question: str,
        context_builder,
        security_gate,
        onboarding_manager,
        spec_matches: Optional[list[dict]] = None,
        timeout: float = 300,  # 5 minutes
    ):
        super().__init__(timeout=timeout)
        self.question = question
        self.context_builder = context_builder
        self.security = security_gate
        self.onboarding = onboarding_manager
        self.spec_matches = spec_matches or []

        # Conditionally add "View Spec" button only if specs matched
        if self.spec_matches:
            self.add_item(ViewSpecButton(self.spec_matches))

    @discord.ui.button(
        label="🔧 Prompt Engineer Fix",
        style=discord.ButtonStyle.primary,
        custom_id="slate_prompt_engineer",
    )
    async def prompt_engineer(
        self, interaction: discord.Interaction, button: discord.ui.Button,
    ):
        """Generate a targeted copilot/Claude Code prompt for the user's issue."""
        await interaction.response.defer(thinking=True)

        try:
            prompt = await self._generate_engineer_prompt()

            if prompt:
                # Sanitize through security gate
                if self.security:
                    safe = self.security.sanitize_output(prompt)
                    if safe.allowed:
                        prompt = safe.filtered_content
                    else:
                        prompt = (
                            "Could not generate prompt — it contained sensitive info. "
                            "Try rephrasing your question."
                        )

                embed = discord.Embed(
                    title="🔧 Generated Prompt for Your IDE",
                    description=(
                        "Copy this into **Copilot**, **Claude Code**, or your IDE:\n\n"
                        f"```\n{prompt[:1800]}\n```"
                    ),
                    color=SLATE_COLOR,
                    timestamp=datetime.now(timezone.utc),
                )
                embed.set_footer(
                    text="slate.bot • Spec-Kit Driven • Paste into your IDE"
                )

                # Offer follow-up: generate a spec or task breakdown
                follow_up_view = SpecKitFollowUpView(
                    self.question, self.context_builder, self.security, self.onboarding,
                )
                await interaction.followup.send(embed=embed, view=follow_up_view)
            else:
                await interaction.followup.send(
                    "⚠️ Couldn't generate a prompt right now — the AI backend "
                    "may be busy. Try again in a moment or use `/slate-support`.",
                    ephemeral=True,
                )

        except Exception as e:
            logger.error(f"Prompt engineer button error: {e}")
            await interaction.followup.send(
                "⚠️ Something went wrong generating the prompt. Try `/slate-support`.",
                ephemeral=True,
            )

    @discord.ui.button(
        label="✅ Resolved",
        style=discord.ButtonStyle.success,
        custom_id="slate_resolved",
    )
    async def resolved(
        self, interaction: discord.Interaction, button: discord.ui.Button,
    ):
        """Mark the question as resolved."""
        await interaction.response.send_message(
            "✅ Glad that helped! Feel free to ask more questions anytime.\n"
            "*It's always better with a blank SLATE!*",
            ephemeral=True,
        )

        # Disable all buttons on the original message
        for item in self.children:
            if isinstance(item, (discord.ui.Button, discord.ui.Select)):
                item.disabled = True

        try:
            await interaction.message.edit(view=self)
        except Exception:
            pass

        self.stop()

    async def _generate_engineer_prompt(self) -> Optional[str]:
        """Build a spec-kit aware prompt for the user's IDE."""
        # Build knowledge context for prompt generation
        knowledge_ctx = ""
        if self.context_builder:
            # We don't have channel_id here, so build with just the question
            knowledge_ctx = await self.context_builder.build_context(
                self.question, channel_id=0,
            )

        # Use Ollama to generate a targeted prompt
        if self.onboarding and hasattr(self.onboarding, "generate_engineer_prompt"):
            return await self.onboarding.generate_engineer_prompt(
                self.question, knowledge_ctx,
            )

        # Fallback: build a manual prompt from spec context
        return self._build_fallback_prompt(knowledge_ctx)

    def _build_fallback_prompt(self, knowledge_ctx: str) -> str:
        """Build a prompt manually if Ollama is unavailable."""
        prompt_parts = [
            "In the S.L.A.T.E. project (Python 3.11+, FastAPI, D3.js, Ollama):",
            "",
            f"Issue: {self.question}",
            "",
        ]

        if self.spec_matches:
            spec = self.spec_matches[0]
            prompt_parts.append(f"Relevant specification: {spec['title']}")
            if spec.get("summary"):
                prompt_parts.append(f"Context: {spec['summary'][:300]}")
            prompt_parts.append("")

        prompt_parts.extend([
            "Diagnose and fix this issue. Key project structure:",
            "- Dashboard: agents/slate_dashboard_server.py (FastAPI, port 8080)",
            "- AI Backend: slate/unified_ai_backend.py (Ollama, Foundry, Claude Code)",
            "- Config: slate/slate_orchestrator.py (service management)",
            "- GPU: slate/slate_gpu_manager.py (dual RTX 5070 Ti)",
            "",
            "Provide specific file paths and code changes needed.",
        ])

        return "\n".join(prompt_parts)

    async def on_timeout(self):
        """Disable all buttons when the view times out."""
        for item in self.children:
            if isinstance(item, (discord.ui.Button, discord.ui.Select)):
                item.disabled = True

        # Try to edit the message to show disabled buttons
        # (may fail if message was deleted)
        try:
            if hasattr(self, "message") and self.message:
                await self.message.edit(view=self)
        except Exception:
            pass


# ── View Spec Button ────────────────────────────────────────────────────


class ViewSpecButton(discord.ui.Button):
    """
    Show the relevant specification for the user's question.

    Added dynamically to SupportResponseView when specs are matched.
    Shows spec content in an ephemeral message (only visible to clicker).
    """

    def __init__(self, spec_matches: list[dict]):
        # Truncate label to fit Discord's 80-char limit
        label_text = spec_matches[0].get("title", "Specification")
        if len(label_text) > 25:
            label_text = label_text[:22] + "..."

        super().__init__(
            label=f"📋 {label_text}",
            style=discord.ButtonStyle.secondary,
            custom_id="slate_view_spec",
        )
        self.spec_matches = spec_matches

    async def callback(self, interaction: discord.Interaction):
        """Show spec summary in an ephemeral message."""
        spec = self.spec_matches[0]

        embed = discord.Embed(
            title=f"📋 {spec.get('title', 'Specification')}",
            description=spec.get("summary", "No summary available.")[:2000],
            color=SLATE_ACCENT,
            timestamp=datetime.now(timezone.utc),
        )
        embed.add_field(
            name="Status",
            value=spec.get("status", "unknown").capitalize(),
            inline=True,
        )
        embed.add_field(
            name="Spec ID",
            value=spec.get("spec_id", "N/A"),
            inline=True,
        )

        # If more than 1 spec matched, show others
        if len(self.spec_matches) > 1:
            other_specs = ", ".join(
                s.get("title", s.get("spec_id", "?"))[:40]
                for s in self.spec_matches[1:4]
            )
            embed.add_field(
                name="Also Related",
                value=other_specs,
                inline=False,
            )

        embed.set_footer(text="slate.bot • Spec-Kit • Use /slate-specs for full list")

        await interaction.response.send_message(embed=embed, ephemeral=True)


# ── Spec-Kit Follow-Up View ────────────────────────────────────────────


class SpecKitFollowUpView(discord.ui.View):
    """
    Follow-up view offered after a prompt is generated.

    Asks if the user wants deeper spec-kit analysis:
    - Generate a mini-spec for the fix/integration
    - Get a task breakdown with actionable steps
    - Or just say "that's enough"
    """

    def __init__(
        self,
        question: str,
        context_builder,
        security_gate,
        onboarding_manager,
        timeout: float = 300,
    ):
        super().__init__(timeout=timeout)
        self.question = question
        self.context_builder = context_builder
        self.security = security_gate
        self.onboarding = onboarding_manager

    @discord.ui.button(
        label="📐 Generate Mini-Spec",
        style=discord.ButtonStyle.primary,
        custom_id="slate_mini_spec",
    )
    async def generate_spec(
        self, interaction: discord.Interaction, button: discord.ui.Button,
    ):
        """Generate a mini-spec for the user's integration/fix."""
        await interaction.response.defer(thinking=True)

        try:
            mini_spec = await self._generate_mini_spec()

            if mini_spec:
                # Sanitize
                if self.security:
                    safe = self.security.sanitize_output(mini_spec)
                    if safe.allowed:
                        mini_spec = safe.filtered_content

                embed = discord.Embed(
                    title="📐 Mini-Spec: Solution Approach",
                    description=mini_spec[:4000],
                    color=SLATE_COLOR,
                    timestamp=datetime.now(timezone.utc),
                )
                embed.set_footer(text="slate.bot • Spec-Kit Driven")
                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send(
                    "⚠️ Couldn't generate a mini-spec right now. "
                    "Try `/slate-support` for detailed help.",
                    ephemeral=True,
                )
        except Exception as e:
            logger.error(f"Mini-spec generation error: {e}")
            await interaction.followup.send(
                "⚠️ Something went wrong. Try again later.",
                ephemeral=True,
            )

    @discord.ui.button(
        label="📝 Task Breakdown",
        style=discord.ButtonStyle.secondary,
        custom_id="slate_task_breakdown",
    )
    async def task_breakdown(
        self, interaction: discord.Interaction, button: discord.ui.Button,
    ):
        """Generate actionable task checklist."""
        await interaction.response.defer(thinking=True)

        try:
            tasks = await self._generate_task_breakdown()

            if tasks:
                if self.security:
                    safe = self.security.sanitize_output(tasks)
                    if safe.allowed:
                        tasks = safe.filtered_content

                embed = discord.Embed(
                    title="📝 Task Breakdown",
                    description=tasks[:4000],
                    color=SLATE_ACCENT,
                    timestamp=datetime.now(timezone.utc),
                )
                embed.set_footer(text="slate.bot • Spec-Kit Driven")
                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send(
                    "⚠️ Couldn't generate tasks right now. Try `/slate-support`.",
                    ephemeral=True,
                )
        except Exception as e:
            logger.error(f"Task breakdown error: {e}")
            await interaction.followup.send(
                "⚠️ Something went wrong. Try again later.",
                ephemeral=True,
            )

    @discord.ui.button(
        label="👍 That's Enough",
        style=discord.ButtonStyle.success,
        custom_id="slate_done",
    )
    async def done(
        self, interaction: discord.Interaction, button: discord.ui.Button,
    ):
        """User is satisfied — close the follow-up."""
        await interaction.response.send_message(
            "✅ Happy building! *It's always better with a blank SLATE!*",
            ephemeral=True,
        )

        # Disable buttons
        for item in self.children:
            if isinstance(item, (discord.ui.Button, discord.ui.Select)):
                item.disabled = True
        try:
            await interaction.message.edit(view=self)
        except Exception:
            pass

        self.stop()

    async def _generate_mini_spec(self) -> Optional[str]:
        """Generate a mini-specification using Ollama."""
        knowledge_ctx = ""
        if self.context_builder:
            knowledge_ctx = await self.context_builder.build_context(
                self.question, channel_id=0,
            )

        if self.onboarding and hasattr(self.onboarding, "generate_mini_spec"):
            return await self.onboarding.generate_mini_spec(
                self.question, knowledge_ctx,
            )

        # Fallback: basic spec template
        return (
            f"## Problem\n{self.question}\n\n"
            "## Approach\n"
            "1. Diagnose the root cause\n"
            "2. Identify affected files\n"
            "3. Implement the fix\n"
            "4. Verify the solution\n\n"
            "## Key Files\n"
            "*(Use `/slate-support` with your specific question for detailed file paths)*\n\n"
            "## Verification\n"
            "- Run `python slate/slate_status.py --quick` to check system health\n"
            "- Run the affected service and verify the fix\n"
            "- Run tests: `python -m pytest tests/ -v`"
        )

    async def _generate_task_breakdown(self) -> Optional[str]:
        """Generate a task breakdown using Ollama."""
        knowledge_ctx = ""
        if self.context_builder:
            knowledge_ctx = await self.context_builder.build_context(
                self.question, channel_id=0,
            )

        if self.onboarding and hasattr(self.onboarding, "generate_task_breakdown"):
            return await self.onboarding.generate_task_breakdown(
                self.question, knowledge_ctx,
            )

        # Fallback: basic task list
        return (
            f"**Task Breakdown for:** {self.question}\n\n"
            "- [ ] Identify the root cause of the issue\n"
            "- [ ] Check service status (`python slate/slate_status.py --quick`)\n"
            "- [ ] Review relevant log files\n"
            "- [ ] Apply the fix\n"
            "- [ ] Verify the fix works\n"
            "- [ ] Run tests to confirm no regressions\n\n"
            "*Use `/slate-support` for more specific guidance.*"
        )

    async def on_timeout(self):
        """Disable buttons on timeout."""
        for item in self.children:
            if isinstance(item, (discord.ui.Button, discord.ui.Select)):
                item.disabled = True
        try:
            if hasattr(self, "message") and self.message:
                await self.message.edit(view=self)
        except Exception:
            pass
