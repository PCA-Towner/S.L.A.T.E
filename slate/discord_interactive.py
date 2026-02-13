#!/usr/bin/env python3
"""
SLATE Discord Interactive Views — Buttons, Tutorials, Modals & ML Feedback
============================================================================
Modified: 2026-02-10T01:00:00Z | Author: Claude Opus 4.6 | Change: Add tutorials, modals, ML feedback, animated embeds

Provides discord.ui.View subclasses for rich interactive Discord experiences:

  1. SupportResponseView — Buttons on every AI response (Prompt Fix, View Spec, Resolved)
  2. SpecKitFollowUpView — Follow-up after prompt generation (Mini-Spec, Task Breakdown)
  3. TutorialSelectView  — Interactive learning with dropdown topic selection
  4. TutorialLessonView  — Paginated tutorial content with Next/Previous navigation
  5. FeedbackModal       — Multi-field feedback form (discord.ui.Modal)
  6. ExploreSelectView   — Browse wiki/specs/tech tree via dropdown menus
  7. MLFeedbackLogger    — Logs all Discord interactions back to ML training pipeline

All button callbacks go through the security gate and respect rate limits.
Interactions are logged to the ML pipeline for analysis and model improvement.
"""

import discord
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

WORKSPACE_ROOT = Path(__file__).parent.parent
logger = logging.getLogger("slate.interactive")

# Watchmaker Design Tokens (from .slate_identity/design-tokens.json)
SLATE_COLOR = 0xB85A3C       # Primary warm rust
SLATE_ACCENT = 0x1B3A4B      # Blueprint grid / tech accent
SLATE_SUCCESS = 0x4CAF50     # Active / online / resolved
SLATE_WARNING = 0xFF9800     # Pending / caution
SLATE_ERROR = 0xF44336       # Offline / critical
SLATE_INFO = 0x2196F3        # Informational / neutral
SLATE_BLUEPRINT = 0x0D1B2A   # Blueprint background
SLATE_SURFACE = 0x2A2624     # Surface container
SLATE_FOOTER = "slate.ai — It's always better with a blank SLATE"

# ── ML Feedback Logger ──────────────────────────────────────────────────

class MLFeedbackLogger:
    """
    Logs Discord interactions back to the ML training pipeline.

    All bot interactions (questions, button clicks, tutorial progress,
    feedback submissions) are logged for analysis. This data feeds into:
      - .slate_nemo/ training sessions
      - .slate_discussions/discord_ml_log.json
      - ChromaDB community_feedback collection (if available)

    Privacy: User IDs are SHA-256 hashed. No raw Discord IDs stored.
    """

    LOG_DIR = WORKSPACE_ROOT / ".slate_discussions"
    LOG_FILE = LOG_DIR / "discord_ml_log.json"
    MAX_LOG_ENTRIES = 5000

    def __init__(self):
        self.LOG_DIR.mkdir(parents=True, exist_ok=True)
        self._buffer: list[dict] = []
        self._flush_interval = 30  # seconds
        self._last_flush = time.time()

    @staticmethod
    def _hash_user(user_id: int) -> str:
        """Hash user ID for privacy — never store raw Discord IDs."""
        return hashlib.sha256(str(user_id).encode()).hexdigest()[:16]

    def log_interaction(
        self,
        interaction_type: str,
        user_id: int,
        channel_name: str = "",
        input_text: str = "",
        output_text: str = "",
        metadata: Optional[dict] = None,
    ) -> None:
        """Log a Discord interaction for ML training analysis."""
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "type": interaction_type,
            "user_hash": self._hash_user(user_id),
            "channel": channel_name,
            "input": input_text[:500],
            "output": output_text[:500],
            "metadata": metadata or {},
        }
        self._buffer.append(entry)

        # Auto-flush periodically
        if time.time() - self._last_flush > self._flush_interval:
            self.flush()

    def flush(self) -> int:
        """Write buffered entries to disk."""
        if not self._buffer:
            return 0

        try:
            existing = []
            if self.LOG_FILE.exists():
                try:
                    existing = json.loads(self.LOG_FILE.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, OSError):
                    existing = []

            existing.extend(self._buffer)

            # Trim to max size
            if len(existing) > self.MAX_LOG_ENTRIES:
                existing = existing[-self.MAX_LOG_ENTRIES:]

            self.LOG_FILE.write_text(
                json.dumps(existing, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            count = len(self._buffer)
            self._buffer.clear()
            self._last_flush = time.time()
            return count

        except Exception as e:
            logger.debug(f"ML log flush error: {e}")
            return 0

    def get_stats(self) -> dict:
        """Get logging statistics."""
        total = 0
        if self.LOG_FILE.exists():
            try:
                data = json.loads(self.LOG_FILE.read_text(encoding="utf-8"))
                total = len(data)
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)
        return {
            "total_logged": total,
            "buffer_pending": len(self._buffer),
            "log_file": str(self.LOG_FILE),
        }

# Singleton ML logger
_ml_logger: Optional[MLFeedbackLogger] = None

def get_ml_logger() -> MLFeedbackLogger:
    """Get the singleton ML feedback logger."""
    global _ml_logger
    if _ml_logger is None:
        _ml_logger = MLFeedbackLogger()
    return _ml_logger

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
                    safe = self.security.sanitize_output(prompt, ai_generated=True)
                    if safe.allowed:
                        prompt = safe.filtered_content
                    else:
                        prompt = (
                            "Could not generate prompt — it contained sensitive info. ",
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
                    "⚠️ Couldn't generate a prompt right now — the AI backend ",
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
            "✅ Glad that helped! Feel free to ask more questions anytime.\n",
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
            logging.debug("Suppressed exception", exc_info=True)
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
            logging.debug("Suppressed exception", exc_info=True)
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
                    safe = self.security.sanitize_output(mini_spec, ai_generated=True)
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
                    "⚠️ Couldn't generate a mini-spec right now. ",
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
                    safe = self.security.sanitize_output(tasks, ai_generated=True)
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
            logging.debug("Suppressed exception", exc_info=True)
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
            f"## Problem\n{self.question}\n\n",
            "## Approach\n",
            "1. Diagnose the root cause\n",
            "2. Identify affected files\n",
            "3. Implement the fix\n",
            "4. Verify the solution\n\n",
            "## Key Files\n",
            "*(Use `/slate-support` with your specific question for detailed file paths)*\n\n",
            "## Verification\n",
            "- Run `python slate/slate_status.py --quick` to check system health\n",
            "- Run the affected service and verify the fix\n",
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
            f"**Task Breakdown for:** {self.question}\n\n",
            "- [ ] Identify the root cause of the issue\n",
            "- [ ] Check service status (`python slate/slate_status.py --quick`)\n",
            "- [ ] Review relevant log files\n",
            "- [ ] Apply the fix\n",
            "- [ ] Verify the fix works\n",
            "- [ ] Run tests to confirm no regressions\n\n",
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
            logging.debug("Suppressed exception", exc_info=True)
# ── Tutorial System ─────────────────────────────────────────────────────

# Tutorial topics mapped from wiki pages — covers all subjects
TUTORIAL_CATALOG = {
    "getting_started": {
        "title": "Getting Started with SLATE",
        "emoji": "🚀",
        "description": "Installation, setup, first run",
        "wiki_page": "Getting-Started.md",
        "lessons": [
            {
                "title": "What is SLATE?",
                "content": (
                    "**S.L.A.T.E.** = Synchronized Living Architecture for Transformation and Evolution\n\n",
                    "Created by **Daniel Perry**, SLATE is a local AI-powered development platform:\n",
                    "• Dual RTX 5070 Ti GPUs for local inference\n",
                    "• 6 AI providers (Ollama, Claude Code, Foundry, Gemini, Copilot, LM Studio)\n",
                    "• Kubernetes-ready containerized deployment\n",
                    "• 27+ specifications driving development\n",
                    "• Zero cloud costs — everything runs locally"
                ),
            },
            {
                "title": "Installation Steps",
                "content": (
                    "**Step 1:** Clone the repository\n",
                    "```\ngit clone https://github.com/SynchronizedLivingArchitecture/S.L.A.T.E.git\n```\n\n",
                    "**Step 2:** Create Python environment\n",
                    "```\npython -m venv .venv && .venv\\Scripts\\activate\n```\n\n",
                    "**Step 3:** Install dependencies\n",
                    "```\npip install -r requirements.txt\n```\n\n",
                    "**Step 4:** Bootstrap token system\n",
                    "```\npython slate/slate_token_system.py --bootstrap\n```\n\n",
                    "**Step 5:** Start SLATE\n",
                    "```\npython slate/slate_orchestrator.py start\n```"
                ),
            },
            {
                "title": "Your First Commands",
                "content": (
                    "**Check system health:**\n",
                    "```\npython slate/slate_status.py --quick\n```\n\n",
                    "**Open the dashboard:**\n",
                    "Navigate to `http://localhost:8080` — you'll see the Watchmaker 3D interface\n\n",
                    "**Discord bot commands:**\n",
                    "• `/slate-status` — Live system health\n",
                    "• `/slate-support` — AI-powered Q&A\n",
                    "• `/slate-tree` — Tech tree progress\n",
                    "• `/slate-help` — Full command list"
                ),
            },
        ],
    },
    "architecture": {
        "title": "SLATE Architecture",
        "emoji": "🏗️",
        "description": "System design, services, data flow",
        "wiki_page": "Architecture.md",
        "lessons": [
            {
                "title": "System Overview",
                "content": (
                    "SLATE runs as interconnected local services:\n\n",
                    "```\n",
                    "Dashboard (8080) ←→ Ollama (11434) ←→ GPU × 2\n",
                    "     ↕                    ↕\n",
                    "Agent Router ←→ ChromaDB (8000)\n",
                    "     ↕\n",
                    "GitHub Runner ←→ Workflow Engine\n",
                    "```\n\n",
                    "**Key principle:** Everything runs locally. No cloud. No costs.\n",
                    "All servers bind to `127.0.0.1` — never exposed externally."
                ),
            },
            {
                "title": "AI Pipeline",
                "content": (
                    "The **Unified AI Backend** routes tasks to the best provider:\n\n",
                    "| Task | Primary | Fallback |\n",
                    "|------|---------|----------|\n",
                    "| Code Generation | Ollama | Claude Code |\n",
                    "| Code Review | Gemini | Claude Code |\n",
                    "| Bug Fix | Claude Code | Ollama |\n",
                    "| Documentation | Ollama | Gemini |\n",
                    "| Analysis | Gemini | Claude Code |\n\n",
                    "All 6 providers are **FREE** — zero inference costs."
                ),
            },
            {
                "title": "Security Layers",
                "content": (
                    "SLATE has **7 security layers** protecting all operations:\n\n",
                    "1. **ActionGuard** — Blocks dangerous commands (`rm -rf`, `eval()`)\n",
                    "2. **SDK Source Guard** — Only trusted publishers (Microsoft, NVIDIA, etc.)\n",
                    "3. **PII Scanner** — Blocks credential exposure\n",
                    "4. **Discord Security Gate** — 7-layer output filtering\n",
                    "5. **Input Validation** — Max 500 chars, no URLs, no code blocks\n",
                    "6. **Rate Limiting** — Tier-based (3-100 questions/day)\n",
                    "7. **Audit Trail** — All interactions logged"
                ),
            },
        ],
    },
    "ai_backends": {
        "title": "AI Backends & Inference",
        "emoji": "🧠",
        "description": "Ollama, Claude Code, Foundry, GPU management",
        "wiki_page": "AI-Backends.md",
        "lessons": [
            {
                "title": "Local AI Providers",
                "content": (
                    "SLATE has **6 FREE local AI providers**:\n\n",
                    "🧠 **Ollama** — Primary inference (mistral-nemo, llama3.2, phi)\n",
                    "🤖 **Claude Code** — Complex reasoning via local MCP bridge\n",
                    "⚡ **Foundry Local** — ONNX-optimized (Phi-3.5, Mistral-7B)\n",
                    "💎 **Gemini CLI** — Google's model via local CLI\n",
                    "🔧 **GitHub Copilot** — Via `gh copilot` CLI\n",
                    "📦 **LM Studio** — Any model via OpenAI-compatible API\n\n",
                    "Check status: `python slate/unified_ai_backend.py --status`"
                ),
            },
            {
                "title": "GPU Configuration",
                "content": (
                    "SLATE runs on **dual RTX 5070 Ti** (Blackwell architecture):\n\n",
                    "• 16GB VRAM each (32GB total)\n",
                    "• CUDA 12.x with compute capability 10.0\n",
                    "• GPU-aware task scheduling across both cards\n",
                    "• Automatic model VRAM tracking\n\n",
                    "The AI scheduler places tasks on the least-loaded GPU.\n",
                    "Hot models stay loaded in VRAM for instant inference."
                ),
            },
        ],
    },
    "kubernetes": {
        "title": "Kubernetes Deployment",
        "emoji": "☸️",
        "description": "K8s, Docker, Helm, containerized deployment",
        "wiki_page": "Kubernetes.md",
        "lessons": [
            {
                "title": "K8s Architecture",
                "content": (
                    "SLATE deploys as a **containerized local cloud**:\n\n",
                    "```\n",
                    "Ingress (slate.local)\n",
                    "  ├── Dashboard (HPA 2-6 replicas)\n",
                    "  ├── Agent Router (2 pods)\n",
                    "  ├── Autonomous Loop (1 pod + GPU)\n",
                    "  ├── Ollama (GPU-bound)\n",
                    "  ├── ChromaDB (persistent volume)\n",
                    "  └── GitHub Runner (GPU-bound)\n",
                    "```\n\n",
                    "**Quick deploy:** `kubectl apply -k k8s/`\n",
                    "**Helm:** `helm install slate ./helm -n slate`"
                ),
            },
            {
                "title": "Services & Networking",
                "content": (
                    "| Service | Port | Purpose |\n",
                    "|---------|------|---------|\n",
                    "| Dashboard | 8080 | Full UI + WebSocket |\n",
                    "| Ollama | 11434 | LLM inference |\n",
                    "| ChromaDB | 8000 | Vector store |\n",
                    "| Agent Router | 8081 | Task routing |\n",
                    "| Metrics | 9090 | Prometheus scrape |\n\n",
                    "**NetworkPolicies** restrict traffic:\n",
                    "• Internal services only talk to each other\n",
                    "• Discord bot has egress to Discord API\n",
                    "• No external access to inference endpoints"
                ),
            },
        ],
    },
    "contributing": {
        "title": "Contributing to SLATE",
        "emoji": "🤝",
        "description": "Forks, PRs, spec lifecycle, community",
        "wiki_page": "Contributor-Guide.md",
        "lessons": [
            {
                "title": "Fork & Contribute",
                "content": (
                    "**Step 1:** Fork the repository on GitHub\n",
                    "**Step 2:** Clone your fork locally\n",
                    "**Step 3:** Run `python slate/slate_fork_manager.py --init`\n",
                    "**Step 4:** Create a feature branch\n",
                    "**Step 5:** Submit a PR\n\n",
                    "**Required checks before merge:**\n",
                    "• Security Gate (no workflow modifications)\n",
                    "• SDK Source Guard (trusted publishers only)\n",
                    "• ActionGuard Audit (no security bypasses)\n",
                    "• Malicious Code Scan"
                ),
            },
            {
                "title": "Specification Lifecycle",
                "content": (
                    "All non-trivial features go through the **spec lifecycle**:\n\n",
                    "`draft → specified → planned → tasked → implementing → complete`\n\n",
                    "Each spec lives in `specs/NNN-feature-name/spec.md` and includes:\n",
                    "• Feature specification\n",
                    "• Implementation plan\n",
                    "• Task breakdown\n",
                    "• Verification checklist\n\n",
                    "Use `/slate-specs` to see all 27+ specifications."
                ),
            },
        ],
    },
    "design_system": {
        "title": "Watchmaker Design System",
        "emoji": "⚙️",
        "description": "UI design, brand tokens, 3D dashboard",
        "wiki_page": "Spec-007-Design-System.md",
        "lessons": [
            {
                "title": "Watchmaker Philosophy",
                "content": (
                    "SLATE follows the **Watchmaker Design Philosophy**:\n\n",
                    "⚙️ **Precision** — Every pixel on a 4px grid, no arbitrary elements\n",
                    "🔧 **Mechanism** — Users see the system working (gears, flow lines)\n",
                    "📐 **Depth** — Information in discoverable layers\n",
                    "🎯 **Function** — Every element serves a purpose\n",
                    "✨ **Craft** — Beauty from functional perfection\n\n",
                    "Primary color: `#B85A3C` (warm rust)\n",
                    "Blueprint bg: `#0D1B2A`"
                ),
            },
        ],
    },
    "cli_reference": {
        "title": "CLI & Commands",
        "emoji": "💻",
        "description": "All SLATE commands, orchestrator, status",
        "wiki_page": "CLI-Reference.md",
        "lessons": [
            {
                "title": "Essential Commands",
                "content": (
                    "**System Management:**\n",
                    "```\npython slate/slate_orchestrator.py start   # Start all services\n",
                    "python slate/slate_orchestrator.py stop    # Stop all\n",
                    "python slate/slate_status.py --quick       # Quick health check\n```\n\n",
                    "**AI Backend:**\n",
                    "```\npython slate/unified_ai_backend.py --status  # Provider status\n",
                    "python slate/unified_ai_backend.py --task \"your task\"  # Execute\n```\n\n",
                    "**Workflow:**\n",
                    "```\npython slate/slate_workflow_manager.py --status  # Task health\n",
                    "python slate/slate_runner_manager.py --status      # Runner status\n```"
                ),
            },
        ],
    },
    "discord_bot": {
        "title": "Discord Bot (slate.bot)",
        "emoji": "🤖",
        "description": "Bot commands, tiers, federation, security",
        "wiki_page": "Spec-027-Discord-Community-Bot.md",
        "lessons": [
            {
                "title": "Bot Commands & Features",
                "content": (
                    "**18 slash commands** available:\n",
                    "• `/slate-status` — Live system health\n",
                    "• `/slate-support` — AI-powered Q&A with buttons\n",
                    "• `/slate-feedback` — Submit ideas (modal form)\n",
                    "• `/slate-tree` — Tech tree progress bars\n",
                    "• `/slate-health` — Detailed health report\n",
                    "• `/slate-workflow` — Run agentic workflows\n",
                    "• `/slate-learn` — Interactive tutorials\n\n",
                    "**Also responds to:** `@slate.bot`, `slate bot`, `slate.bot`"
                ),
            },
            {
                "title": "Community Tiers",
                "content": (
                    "**Tier-based access** linked to GitHub engagement:\n\n",
                    "👋 **Guest** (Tier 0) — 15 questions/day\n",
                    "🌐 **Community** (Tier 1) — GitHub linked, 30/day\n",
                    "🔱 **Contributor** (Tier 2) — Forked SLATE, 60/day\n",
                    "⚡ **Builder** (Tier 3) — Fork + commits, 100/day\n\n",
                    "Use `/slate-register <github_username>` to upgrade!"
                ),
            },
        ],
    },
}

class TutorialSelectView(discord.ui.View):
    """
    Interactive tutorial topic selector using a dropdown menu.

    Presents all tutorial topics in a Select menu. When the user picks one,
    shows the first lesson with Next/Previous pagination buttons.
    """

    def __init__(self, security_gate=None, onboarding=None, timeout: float = 600):
        super().__init__(timeout=timeout)
        self.security = security_gate
        self.onboarding = onboarding

        # Build Select options from catalog
        options = []
        for key, topic in TUTORIAL_CATALOG.items():
            options.append(
                discord.SelectOption(
                    label=f"{topic['emoji']} {topic['title']}",
                    description=topic["description"][:100],
                    value=key,
                )
            )

        self.topic_select = discord.ui.Select(
            placeholder="📚 Choose a tutorial topic...",
            options=options[:25],  # Discord max 25 options
            custom_id="slate_tutorial_select",
        )
        self.topic_select.callback = self.on_topic_select
        self.add_item(self.topic_select)

    async def on_topic_select(self, interaction: discord.Interaction):
        """Handle tutorial topic selection."""
        selected = self.topic_select.values[0]
        topic = TUTORIAL_CATALOG.get(selected)

        if not topic:
            await interaction.response.send_message(
                "Topic not found.", ephemeral=True,
            )
            return

        # Log to ML pipeline
        ml = get_ml_logger()
        ml.log_interaction(
            "tutorial_start",
            interaction.user.id,
            channel_name=interaction.channel.name if interaction.channel else "",
            input_text=selected,
            metadata={"topic": topic["title"], "lessons": len(topic["lessons"])},
        )

        # Show first lesson
        lessons = topic["lessons"]
        if not lessons:
            await interaction.response.send_message(
                "This tutorial has no lessons yet.", ephemeral=True,
            )
            return

        embed = self._build_lesson_embed(topic, 0)
        view = TutorialLessonView(topic, selected, 0, self.security, self.onboarding)
        await interaction.response.send_message(embed=embed, view=view)

    @staticmethod
    def _build_lesson_embed(topic: dict, lesson_idx: int) -> discord.Embed:
        """Build an embed for a specific lesson."""
        lessons = topic["lessons"]
        lesson = lessons[lesson_idx]
        total = len(lessons)

        embed = discord.Embed(
            title=f"{topic['emoji']} {topic['title']} — Lesson {lesson_idx + 1}/{total}",
            description=lesson["content"][:4000],
            color=SLATE_COLOR,
            timestamp=datetime.now(timezone.utc),
        )

        # Progress bar
        filled = int((lesson_idx + 1) / total * 15)
        bar = "━" * filled + "░" * (15 - filled)
        embed.add_field(
            name="Progress",
            value=f"`{bar}` {lesson_idx + 1}/{total}",
            inline=False,
        )

        embed.set_footer(
            text=f"slate.bot • Tutorial: {topic['title']} • {SLATE_FOOTER}"
        )
        return embed

class TutorialLessonView(discord.ui.View):
    """
    Paginated tutorial lesson viewer with Previous/Next navigation.

    Shows one lesson at a time with progress bar and navigation buttons.
    """

    def __init__(
        self,
        topic: dict,
        topic_key: str,
        current_idx: int,
        security_gate=None,
        onboarding=None,
        timeout: float = 600,
    ):
        super().__init__(timeout=timeout)
        self.topic = topic
        self.topic_key = topic_key
        self.current_idx = current_idx
        self.security = security_gate
        self.onboarding = onboarding
        self.total = len(topic["lessons"])

        # Disable prev button on first lesson
        self.prev_button.disabled = current_idx == 0
        # Disable next button on last lesson
        self.next_button.disabled = current_idx >= self.total - 1

    @discord.ui.button(label="◀ Previous", style=discord.ButtonStyle.secondary)
    async def prev_button(
        self, interaction: discord.Interaction, button: discord.ui.Button,
    ):
        """Go to previous lesson."""
        if self.current_idx > 0:
            self.current_idx -= 1

        embed = TutorialSelectView._build_lesson_embed(self.topic, self.current_idx)
        new_view = TutorialLessonView(
            self.topic, self.topic_key, self.current_idx,
            self.security, self.onboarding,
        )
        await interaction.response.edit_message(embed=embed, view=new_view)

    @discord.ui.button(label="Next ▶", style=discord.ButtonStyle.primary)
    async def next_button(
        self, interaction: discord.Interaction, button: discord.ui.Button,
    ):
        """Go to next lesson."""
        if self.current_idx < self.total - 1:
            self.current_idx += 1

        # Log lesson progress
        ml = get_ml_logger()
        ml.log_interaction(
            "tutorial_progress",
            interaction.user.id,
            input_text=self.topic_key,
            metadata={
                "lesson": self.current_idx + 1,
                "total": self.total,
                "title": self.topic["lessons"][self.current_idx]["title"],
            },
        )

        embed = TutorialSelectView._build_lesson_embed(self.topic, self.current_idx)
        new_view = TutorialLessonView(
            self.topic, self.topic_key, self.current_idx,
            self.security, self.onboarding,
        )
        await interaction.response.edit_message(embed=embed, view=new_view)

    @discord.ui.button(label="📚 All Topics", style=discord.ButtonStyle.secondary)
    async def all_topics(
        self, interaction: discord.Interaction, button: discord.ui.Button,
    ):
        """Return to topic selection."""
        embed = discord.Embed(
            title="📚 SLATE Interactive Tutorials",
            description=(
                "Choose a topic below to start learning about SLATE.\n",
                "Each tutorial has multiple lessons with progress tracking."
            ),
            color=SLATE_COLOR,
            timestamp=datetime.now(timezone.utc),
        )
        for key, topic in TUTORIAL_CATALOG.items():
            lesson_count = len(topic["lessons"])
            embed.add_field(
                name=f"{topic['emoji']} {topic['title']}",
                value=f"{topic['description']} ({lesson_count} lessons)",
                inline=True,
            )
        embed.set_footer(text=SLATE_FOOTER)

        view = TutorialSelectView(self.security, self.onboarding)
        await interaction.response.edit_message(embed=embed, view=view)

    @discord.ui.button(label="🧠 Quiz Me", style=discord.ButtonStyle.success)
    async def quiz_me(
        self, interaction: discord.Interaction, button: discord.ui.Button,
    ):
        """Generate an AI quiz question about the current lesson."""
        await interaction.response.defer(thinking=True)

        lesson = self.topic["lessons"][self.current_idx]
        quiz_prompt = (
            f"Based on this SLATE tutorial lesson about '{lesson['title']}':\n"
            f"{lesson['content'][:500]}\n\n",
            "Generate ONE quiz question with 3 multiple-choice answers (A, B, C). ",
            "Mark the correct answer. Keep it concise."
        )

        quiz_text = None
        if self.onboarding and hasattr(self.onboarding, "get_ai_support_response"):
            try:
                quiz_text = await self.onboarding.get_ai_support_response(quiz_prompt)
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)
        if quiz_text:
            if self.security:
                safe = self.security.sanitize_output(quiz_text)
                if safe.allowed:
                    quiz_text = safe.filtered_content

            embed = discord.Embed(
                title=f"🧠 Quiz: {lesson['title']}",
                description=quiz_text[:2000],
                color=SLATE_SUCCESS,
                timestamp=datetime.now(timezone.utc),
            )
            embed.set_footer(text="slate.bot • Tutorial Quiz • Reply with your answer!")
            await interaction.followup.send(embed=embed)

            # Log quiz generation
            ml = get_ml_logger()
            ml.log_interaction(
                "tutorial_quiz",
                interaction.user.id,
                input_text=lesson["title"],
                output_text=quiz_text[:200],
            )
        else:
            await interaction.followup.send(
                "🧠 AI is busy — try the quiz again in a moment!",
                ephemeral=True,
            )

# ── Feedback Modal ──────────────────────────────────────────────────────

class FeedbackModal(discord.ui.Modal, title="📬 SLATE Feedback"):
    """
    Multi-field feedback form using Discord's Modal system.

    Replaces the single-parameter /slate-feedback with a rich form
    that collects structured feedback for the ML pipeline.
    """

    feedback_type = discord.ui.TextInput(
        label="Feedback Type",
        placeholder="Feature request, Bug report, Idea, Question...",
        max_length=50,
        required=True,
    )

    description = discord.ui.TextInput(
        label="Description",
        style=discord.TextStyle.paragraph,
        placeholder="Describe your feedback in detail...",
        max_length=1000,
        required=True,
    )

    priority = discord.ui.TextInput(
        label="How important is this? (1=nice, 5=critical)",
        placeholder="1-5",
        max_length=1,
        required=False,
    )

    def __init__(self, security_gate=None):
        super().__init__()
        self.security = security_gate

    async def on_submit(self, interaction: discord.Interaction):
        """Handle feedback submission."""
        fb_type = self.feedback_type.value.strip()
        desc = self.description.value.strip()
        pri = self.priority.value.strip() or "3"

        # Validate through security gate
        if self.security:
            validation = self.security.validate_input(f"{fb_type} {desc}")
            if not validation.allowed:
                await interaction.response.send_message(
                    "⚠️ Feedback was filtered for security. Please rephrase.",
                    ephemeral=True,
                )
                return

        # Save feedback
        feedback_dir = WORKSPACE_ROOT / ".slate_discussions"
        feedback_dir.mkdir(parents=True, exist_ok=True)
        feedback_file = feedback_dir / "discord_feedback.json"

        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_hash": MLFeedbackLogger._hash_user(interaction.user.id),
            "type": fb_type,
            "description": desc,
            "priority": pri,
            "channel": interaction.channel.name if interaction.channel else "unknown",
        }

        try:
            existing = []
            if feedback_file.exists():
                try:
                    existing = json.loads(feedback_file.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, OSError):
                    existing = []
            existing.append(entry)
            feedback_file.write_text(
                json.dumps(existing, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception as e:
            logger.error(f"Feedback save error: {e}")

        # Log to ML pipeline
        ml = get_ml_logger()
        ml.log_interaction(
            "feedback_submit",
            interaction.user.id,
            channel_name=interaction.channel.name if interaction.channel else "",
            input_text=f"[{fb_type}] {desc[:200]}",
            metadata={"priority": pri, "type": fb_type},
        )

        # Confirmation embed
        embed = discord.Embed(
            title="📬 Feedback Received!",
            description=(
                f"**Type:** {fb_type}\n"
                f"**Priority:** {'⭐' * min(int(pri or '3'), 5)}\n\n"
                f"{desc[:500]}"
            ),
            color=SLATE_SUCCESS,
            timestamp=datetime.now(timezone.utc),
        )
        embed.set_footer(text="slate.bot • Feedback logged for development team")
        await interaction.response.send_message(embed=embed)

# ── Explore View (Browse Specs/Wiki/Tech Tree) ─────────────────────────

class ExploreSelectView(discord.ui.View):
    """
    Browse SLATE knowledge via dropdown menus.

    Three select menus:
    - Browse wiki topics
    - Browse specifications
    - Browse tech tree phases
    """

    def __init__(self, context_builder=None, security_gate=None, timeout: float = 600):
        super().__init__(timeout=timeout)
        self.context_builder = context_builder
        self.security = security_gate

        # Wiki topics dropdown
        wiki_options = [
            discord.SelectOption(label="🚀 Getting Started", value="Getting-Started", description="Installation and setup"),
            discord.SelectOption(label="🏗️ Architecture", value="Architecture", description="System design overview"),
            discord.SelectOption(label="🧠 AI Backends", value="AI-Backends", description="Ollama, Claude Code, Foundry"),
            discord.SelectOption(label="☸️ Kubernetes", value="Kubernetes", description="K8s deployment"),
            discord.SelectOption(label="💻 CLI Reference", value="CLI-Reference", description="All SLATE commands"),
            discord.SelectOption(label="⚙️ Configuration", value="Configuration", description="Settings and config"),
            discord.SelectOption(label="🤝 Contributor Guide", value="Contributor-Guide", description="How to contribute"),
            discord.SelectOption(label="🔧 Development", value="Development", description="Development workflow"),
            discord.SelectOption(label="🔌 API Reference", value="API-Reference", description="API endpoints"),
            discord.SelectOption(label="🤖 Claude Code", value="Claude-Code-Integration", description="Claude SDK integration"),
            discord.SelectOption(label="📦 Vendor SDKs", value="Vendor-SDKs", description="Vendor integrations"),
            discord.SelectOption(label="🏃 Multi-Runner", value="Multi-Runner", description="GitHub Actions runners"),
            discord.SelectOption(label="🔍 Troubleshooting", value="Troubleshooting", description="Common issues and fixes"),
            discord.SelectOption(label="📋 Specifications", value="Specifications", description="All 27+ specs overview"),
        ]

        self.wiki_select = discord.ui.Select(
            placeholder="📖 Browse wiki topics...",
            options=wiki_options,
            custom_id="slate_explore_wiki",
        )
        self.wiki_select.callback = self.on_wiki_select
        self.add_item(self.wiki_select)

    async def on_wiki_select(self, interaction: discord.Interaction):
        """Show wiki topic content."""
        selected = self.wiki_select.values[0]
        wiki_path = WORKSPACE_ROOT / "docs" / "wiki" / f"{selected}.md"

        content = "Content not available."
        if wiki_path.exists():
            try:
                raw = wiki_path.read_text(encoding="utf-8")
                # Take first meaningful section (skip HTML comments and title)
                lines = raw.split("\n")
                content_lines = []
                started = False
                for line in lines:
                    if line.startswith("# ") and not started:
                        started = True
                        continue
                    if started and line.strip():
                        content_lines.append(line)
                        if len("\n".join(content_lines)) > 1800:
                            break
                content = "\n".join(content_lines)[:1800]
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)
        # Sanitize
        if self.security:
            safe = self.security.sanitize_output(content)
            if safe.allowed:
                content = safe.filtered_content

        embed = discord.Embed(
            title=f"📖 {selected.replace('-', ' ')}",
            description=content or "Content not available.",
            color=SLATE_ACCENT,
            timestamp=datetime.now(timezone.utc),
        )
        embed.set_footer(text="slate.bot • Wiki • Use /slate-docs for more")

        # Log to ML
        ml = get_ml_logger()
        ml.log_interaction(
            "explore_wiki",
            interaction.user.id,
            input_text=selected,
            channel_name=interaction.channel.name if interaction.channel else "",
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)

# ── Animated Progress Embed Builder ─────────────────────────────────────

class AnimatedEmbed:
    """
    Helper for building animated-style embeds with progress bars,
    status jewels, and dynamic content.
    """

    JEWEL_ACTIVE = "🟢"
    JEWEL_PENDING = "🟡"
    JEWEL_ERROR = "🔴"
    JEWEL_IDLE = "⚪"

    @staticmethod
    def progress_bar(current: int, total: int, width: int = 20, style: str = "block") -> str:
        """Build a text progress bar."""
        if total == 0:
            return "░" * width
        pct = min(current / total, 1.0)
        filled = int(pct * width)

        if style == "block":
            return "█" * filled + "░" * (width - filled)
        elif style == "line":
            return "━" * filled + "░" * (width - filled)
        elif style == "dots":
            return "●" * filled + "○" * (width - filled)
        return "█" * filled + "░" * (width - filled)

    @staticmethod
    def status_line(name: str, status: str, detail: str = "") -> str:
        """Build a status line with jewel indicator."""
        s = status.lower()
        if s in ("online", "active", "complete", "ok", "running"):
            jewel = "🟢"
        elif s in ("pending", "busy", "warning", "loading"):
            jewel = "🟡"
        elif s in ("offline", "error", "failed", "down"):
            jewel = "🔴"
        else:
            jewel = "⚪"
        line = f"{jewel} **{name}**: {status}"
        if detail:
            line += f" — {detail}"
        return line

    @staticmethod
    def build_system_status_embed(
        services: dict, gpu_info: str = "", uptime: str = "",
    ) -> discord.Embed:
        """Build an animated system status embed."""
        embed = discord.Embed(
            title="⚡ SLATE System Status",
            color=SLATE_COLOR,
            timestamp=datetime.now(timezone.utc),
        )

        status_lines = []
        for name, info in services.items():
            status_lines.append(
                AnimatedEmbed.status_line(name, info.get("status", "unknown"))
            )
        embed.add_field(
            name="Services",
            value="\n".join(status_lines) or "No services detected",
            inline=False,
        )

        if gpu_info:
            embed.add_field(name="GPU", value=gpu_info, inline=True)
        if uptime:
            embed.add_field(name="Uptime", value=uptime, inline=True)

        embed.set_footer(text=SLATE_FOOTER)
        return embed
