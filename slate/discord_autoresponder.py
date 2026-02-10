#!/usr/bin/env python3
"""
SLATE Discord Auto-Responder — Intelligent Question Detection & Conversation Tracking
======================================================================================
Modified: 2026-02-09T23:00:00Z | Author: Claude Opus 4.6 | Change: Initial creation

Monitors all guild messages for SLATE-related questions and auto-responds after 10 seconds
if nobody else answers. Maintains multi-turn conversations with users who engage the bot.

Architecture:
  QuestionDetector  — Determines if a message is a SLATE question (keyword + pattern match)
  AutoResponder     — 10-second timer with cancellation when someone else replies
  ConversationTracker — Multi-turn conversation state with 60s timeout
  DeferredResponseQueue — Retries AI responses when system frees up from busy state

Security: All responses pass through DiscordSecurityGate before reaching Discord.
"""

import asyncio
import json
import logging
import os
import re
import time
import urllib.request
import urllib.error
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Any

WORKSPACE_ROOT = Path(__file__).parent.parent
logger = logging.getLogger("slate.autoresponder")

# ── Configuration (env-overridable for K8s ConfigMap) ────────────────

AUTO_RESPONSE_ENABLED = os.environ.get("AUTO_RESPONSE_ENABLED", "true").lower() == "true"
AUTO_RESPONSE_DELAY = int(os.environ.get("AUTO_RESPONSE_DELAY_SECONDS", "10"))
CONVERSATION_TIMEOUT = int(os.environ.get("CONVERSATION_TIMEOUT_SECONDS", "60"))
CONVERSATION_MAX_TURNS = int(os.environ.get("CONVERSATION_MAX_TURNS", "10"))

# Brand constants (shared with slate_discord_bot.py)
SLATE_COLOR = 0xB85A3C
SLATE_FOOTER = "slate.ai — It's always better with a blank SLATE"


# ── Question Detection ───────────────────────────────────────────────

class QuestionDetector:
    """
    Determines if a Discord message is a SLATE-related question worth auto-responding to.

    Two-tier detection:
      1. Fast keyword match (free, instant) — checks for SLATE terms
      2. Question pattern match — checks for interrogative patterns
    Combined confidence score determines if we should respond.
    """

    # SLATE-specific keywords (case-insensitive)
    # NOTE: These MUST be SLATE-specific to avoid false triggers on common tech terms
    # High-confidence keywords (very SLATE-specific)
    SLATE_KEYWORDS_HIGH = [
        "slate", "s.l.a.t.e", "slate.bot", "slate.ai", "slatebot",
        "synchronized living", "daniel perry", "tech tree",
        "watchmaker", "actionguard", "action guard", "spec-kit", "speckit",
        "sdk source guard", "pii scanner", "slate dashboard",
        "slate runner", "slate workflow", "slate status",
        "rtx 5070", "dual gpu",
    ]
    # Medium-confidence keywords (need context or another keyword)
    SLATE_KEYWORDS_MEDIUM = [
        "ollama", "chromadb", "mistral-nemo", "foundry local",
        "mcp server", "claude code", "tech tree", "orrery",
        "schematic", "blueprint", "d3.js dashboard",
    ]
    # Legacy list for backwards compatibility (will be deprecated)
    SLATE_KEYWORDS = SLATE_KEYWORDS_HIGH + SLATE_KEYWORDS_MEDIUM

    # Question patterns (regex, case-insensitive)
    QUESTION_PATTERNS = [
        r"\?\s*$",                                  # Ends with ?
        r"^(how|what|when|where|why|who|which)\b",  # Interrogative start
        r"^(can|does|is|are|will|should|could|would)\b",  # Modal question
        r"^(help|stuck|error|issue|problem|trouble|broken)\b",  # Help request
        r"anyone know",
        r"how do (i|you|we)",
        r"what('s| is) the",
        r"is (it|there|this)",
        r"can (i|you|we|someone)",
        r"does (it|this|slate)",
        r"^(tell me|explain|show me|teach me)\b",
        r"(not|isn't|aren't|won't|can't|doesn't|didn't)\s+(work|load|start|run|show|connect|respond)",
        r"(fix|debug|diagnose|troubleshoot|resolve)\b",
        r"(need help|help me|assist|support)\b",
        r"(not loading|not working|not responding|not connecting)\b",
        r"(give me|send me|show me|get me)\b",
        r"(trying to|want to|need to)\b",
    ]

    # Channels where auto-response is DISABLED
    IGNORE_CHANNELS = [
        "bot-admin", "audit-log", "bot-testing", "rules", "welcome",
        "slate-status", "slate-builds", "slate-progress", "slate-alerts",
        "dev-logs",
    ]

    # Minimum message length to even consider (skip "ok", "lol", etc.)
    MIN_MESSAGE_LENGTH = 8

    _compiled_patterns = None

    @classmethod
    def _compile_patterns(cls):
        """Compile regex patterns once."""
        if cls._compiled_patterns is None:
            cls._compiled_patterns = [
                re.compile(p, re.IGNORECASE) for p in cls.QUESTION_PATTERNS
            ]

    @classmethod
    def is_slate_question(cls, content: str, channel_name: str) -> tuple[bool, float]:
        """
        Determine if a message is a SLATE-related question worth auto-responding to.

        Returns:
            (is_question: bool, confidence: float 0.0-1.0)
        """
        cls._compile_patterns()

        # Channel filter
        if channel_name.lower() in cls.IGNORE_CHANNELS:
            return False, 0.0

        # Length filter
        if len(content.strip()) < cls.MIN_MESSAGE_LENGTH:
            return False, 0.0

        content_lower = content.lower()
        confidence = 0.0

        # ── Keyword matching (tiered) ─────────────────────────────
        # High-confidence keywords are SLATE-specific → strong signal
        # Medium-confidence keywords need additional context
        high_hits = sum(1 for kw in cls.SLATE_KEYWORDS_HIGH if kw in content_lower)
        medium_hits = sum(1 for kw in cls.SLATE_KEYWORDS_MEDIUM if kw in content_lower)

        # No SLATE keywords at all → not relevant
        if high_hits == 0 and medium_hits == 0:
            return False, 0.0

        # High keywords give strong confidence
        # Medium keywords give weaker confidence (need question pattern)
        if high_hits >= 2:
            confidence = 0.75
        elif high_hits == 1:
            confidence = 0.55
        elif medium_hits >= 2:
            confidence = 0.45
        elif medium_hits == 1:
            confidence = 0.30  # Need question pattern to reach threshold

        # ── Question pattern matching ─────────────────────────────
        is_question_pattern = False
        for pattern in cls._compiled_patterns:
            if pattern.search(content):
                is_question_pattern = True
                break

        if is_question_pattern:
            confidence += 0.25  # Boost for question patterns

        # ── Threshold ────────────────────────────────────────────
        # Need at least 0.55 confidence to auto-respond
        # This requires either:
        #   - One high-confidence keyword (0.55), OR
        #   - Two medium keywords + question pattern (0.45 + 0.25 = 0.70), OR
        #   - One high keyword + question pattern (0.55 + 0.25 = 0.80)
        # Single medium keywords alone (0.30 + 0.25 = 0.55) just barely qualify
        is_question = confidence >= 0.55
        return is_question, min(confidence, 1.0)


# ── Conversation Tracking ────────────────────────────────────────────

@dataclass
class Conversation:
    """Active multi-turn conversation state."""
    user_id: int
    channel_id: int
    messages: list = field(default_factory=list)  # [{role, content, ts}]
    started_at: float = field(default_factory=time.time)
    last_activity: float = field(default_factory=time.time)
    turn_count: int = 0
    bot_message_ids: set = field(default_factory=set)  # Track bot reply IDs


class ConversationTracker:
    """
    Maintains multi-turn conversations so the bot waits for user replies.

    When a user is in an active conversation, every message from them in
    that channel is treated as a follow-up, and the bot responds with
    conversation context for coherent multi-turn dialogue.
    """

    def __init__(self):
        self._active: dict[tuple[int, int], Conversation] = {}
        self._monitor_task: Optional[asyncio.Task] = None

    def is_in_conversation(self, user_id: int, channel_id: int) -> bool:
        """Check if user has an active conversation in this channel."""
        key = (user_id, channel_id)
        conv = self._active.get(key)
        if conv is None:
            return False
        # Check timeout
        if (time.time() - conv.last_activity) > CONVERSATION_TIMEOUT:
            del self._active[key]
            return False
        # Check max turns
        if conv.turn_count >= CONVERSATION_MAX_TURNS:
            del self._active[key]
            return False
        return True

    def start_conversation(self, user_id: int, channel_id: int, initial_message: str) -> Conversation:
        """Start a new conversation."""
        key = (user_id, channel_id)
        conv = Conversation(
            user_id=user_id,
            channel_id=channel_id,
            messages=[{"role": "user", "content": initial_message, "ts": time.time()}],
            turn_count=1,
        )
        self._active[key] = conv
        logger.info(f"Conversation started: user={user_id} channel={channel_id}")
        return conv

    def add_user_message(self, user_id: int, channel_id: int, content: str) -> Optional[Conversation]:
        """Add a user message to an existing conversation."""
        key = (user_id, channel_id)
        conv = self._active.get(key)
        if conv is None:
            return None
        conv.messages.append({"role": "user", "content": content, "ts": time.time()})
        conv.last_activity = time.time()
        conv.turn_count += 1
        return conv

    def add_bot_response(self, user_id: int, channel_id: int, content: str, message_id: int = 0):
        """Record bot's response in the conversation."""
        key = (user_id, channel_id)
        conv = self._active.get(key)
        if conv is None:
            return
        conv.messages.append({"role": "assistant", "content": content, "ts": time.time()})
        conv.last_activity = time.time()
        if message_id:
            conv.bot_message_ids.add(message_id)

    def get_context(self, user_id: int, channel_id: int) -> list[dict]:
        """
        Get conversation history formatted for Ollama chat API.

        Returns list of {role: "user"|"assistant", content: str} dicts.
        """
        key = (user_id, channel_id)
        conv = self._active.get(key)
        if conv is None:
            return []
        # Return last 6 messages for context (3 user + 3 bot turns max)
        recent = conv.messages[-6:]
        return [{"role": m["role"], "content": m["content"]} for m in recent]

    def end_conversation(self, user_id: int, channel_id: int):
        """End an active conversation."""
        key = (user_id, channel_id)
        if key in self._active:
            conv = self._active.pop(key)
            logger.info(
                f"Conversation ended: user={user_id} channel={channel_id} "
                f"turns={conv.turn_count}"
            )

    def is_reply_to_bot(self, message, bot_user_id: int) -> bool:
        """Check if a message is a reply to one of the bot's messages."""
        if message.reference and message.reference.message_id:
            # Check if the referenced message was from the bot
            key = (message.author.id, message.channel.id)
            conv = self._active.get(key)
            if conv and message.reference.message_id in conv.bot_message_ids:
                return True
        return False

    @property
    def active_count(self) -> int:
        """Number of active conversations."""
        return len(self._active)

    async def timeout_monitor(self):
        """Background task: clean up timed-out conversations."""
        while True:
            await asyncio.sleep(15)  # Check every 15 seconds
            now = time.time()
            expired = [
                key for key, conv in self._active.items()
                if (now - conv.last_activity) > CONVERSATION_TIMEOUT
                or conv.turn_count >= CONVERSATION_MAX_TURNS
            ]
            for key in expired:
                conv = self._active.pop(key, None)
                if conv:
                    logger.debug(f"Conversation timed out: user={key[0]} channel={key[1]}")


# ── Deferred Response Queue ──────────────────────────────────────────

@dataclass
class DeferredItem:
    """A question that couldn't get an AI response due to system load."""
    message: Any              # discord.Message
    question: str
    timestamp: float
    channel_id: int
    user_id: int
    kb_answer: Optional[str] = None  # KB fallback already shown


class DeferredResponseQueue:
    """
    When the system is too busy for AI, questions are queued here.
    A background task processes them when GPU frees up, editing the
    original bot reply with a better AI-powered answer.
    """

    MAX_QUEUE_SIZE = 20
    MAX_AGE_SECONDS = 300  # 5 minutes — don't answer ancient questions

    def __init__(self):
        self._queue: list[DeferredItem] = []
        self._processing = False

    def add(self, item: DeferredItem):
        """Add a deferred question to the queue."""
        if len(self._queue) >= self.MAX_QUEUE_SIZE:
            self._queue.pop(0)  # Drop oldest
        self._queue.append(item)
        logger.info(f"Deferred question queued ({len(self._queue)} in queue)")

    @property
    def size(self) -> int:
        return len(self._queue)

    async def process_loop(self, get_ai_response, check_busy, security_gate):
        """
        Background task: process deferred items when GPU frees up.

        Args:
            get_ai_response: async callable(question, context) → str
            check_busy: callable() → (bool, str)
            security_gate: DiscordSecurityGate instance
        """
        while True:
            await asyncio.sleep(30)  # Check every 30 seconds

            if not self._queue or self._processing:
                continue

            is_busy, _ = check_busy()
            if is_busy:
                continue  # Still busy, try again later

            self._processing = True
            try:
                # Process up to 3 items per cycle
                processed = 0
                while self._queue and processed < 3:
                    item = self._queue.pop(0)

                    # Skip if too old
                    if (time.time() - item.timestamp) > self.MAX_AGE_SECONDS:
                        continue

                    try:
                        ai_response = await get_ai_response(item.question, [])
                        if ai_response:
                            # Sanitize
                            safe = security_gate.sanitize_output(ai_response, ai_generated=True)
                            if safe.allowed:
                                # Try to edit the original bot reply with better answer
                                # Import discord here to avoid circular imports
                                import discord
                                embed = discord.Embed(
                                    description=safe.filtered_content,
                                    color=SLATE_COLOR,
                                    timestamp=datetime.now(timezone.utc),
                                )
                                embed.set_footer(
                                    text="slate.bot • 🧠 AI (deferred) • System was busy, here's a better answer"
                                )
                                await item.message.edit(embed=embed)
                                logger.info(f"Deferred response delivered for user {item.user_id}")
                        processed += 1
                    except Exception as e:
                        logger.debug(f"Deferred response failed: {e}")
                        processed += 1
            finally:
                self._processing = False


# ── Auto-Responder ───────────────────────────────────────────────────

class AutoResponder:
    """
    Monitors guild messages and auto-responds to SLATE questions after 10 seconds.

    Flow:
      1. Every non-bot guild message passes through on_message()
      2. QuestionDetector evaluates if it's SLATE-related
      3. If yes → start a 10-second timer (asyncio task)
      4. If someone replies before timer fires → cancel
      5. If timer fires → generate response (AI → KB → fallback)
      6. Start a conversation for multi-turn follow-up
    """

    def __init__(self, bot, security_gate, community_manager, onboarding_manager, context_builder=None):
        self.bot = bot
        self.security = security_gate
        self.community = community_manager
        self.onboarding = onboarding_manager
        self.context_builder = context_builder
        self.conversations = ConversationTracker()
        self.deferred_queue = DeferredResponseQueue()

        # Pending auto-responses: message_id → asyncio.Task
        self._pending: dict[int, asyncio.Task] = {}

        # Track recent auto-responses to prevent flooding
        self._recent_channel_responses: dict[int, float] = {}  # channel_id → last_response_time
        self._channel_cooldown = 30  # seconds between auto-responses per channel

        # Owner ID (unlimited access, no rate limits)
        self._owner_guild_id = int(os.environ.get("DISCORD_GUILD_ID", "1469890015780933786"))

    def _is_guild_owner(self, message) -> bool:
        """Check if message author is the guild owner (unlimited access)."""
        if message.guild and message.guild.owner_id == message.author.id:
            return True
        return False

    async def on_message(self, message):
        """
        Process a guild message for auto-response or conversation routing.
        Called by the main bot's on_message handler for every non-bot guild message.
        """
        if not AUTO_RESPONSE_ENABLED:
            return

        # ── Check if this message cancels a pending auto-response ────
        # If someone replied in the channel after a question, cancel timer
        if message.reference and message.reference.message_id:
            ref_id = message.reference.message_id
            if ref_id in self._pending:
                self._cancel_pending(ref_id)
                return

        # ── Check for active conversation ────────────────────────────
        user_id = message.author.id
        channel_id = message.channel.id

        # Is the user replying to a bot message? (multi-turn)
        if self.conversations.is_reply_to_bot(message, self.bot.user.id):
            await self._handle_conversation_turn(message)
            return

        # Is the user in an active conversation in this channel?
        if self.conversations.is_in_conversation(user_id, channel_id):
            await self._handle_conversation_turn(message)
            return

        # ── Detect new SLATE question ────────────────────────────────
        is_question, confidence = QuestionDetector.is_slate_question(
            message.content, message.channel.name
        )

        if not is_question:
            return

        # ── Channel cooldown (prevent flooding) ──────────────────────
        last_response = self._recent_channel_responses.get(channel_id, 0)
        if (time.time() - last_response) < self._channel_cooldown:
            return  # Recently responded in this channel, skip

        # ── Start 10-second timer ────────────────────────────────────
        logger.info(
            f"SLATE question detected (conf={confidence:.2f}) in #{message.channel.name} "
            f"from {message.author.display_name}: {message.content[:80]}..."
        )
        task = asyncio.create_task(
            self._delayed_response(message, confidence)
        )
        self._pending[message.id] = task

        # Clean up when task completes
        task.add_done_callback(lambda t: self._pending.pop(message.id, None))

    async def _delayed_response(self, message, confidence: float):
        """Wait 10 seconds, then respond if nobody else did."""
        try:
            await asyncio.sleep(AUTO_RESPONSE_DELAY)
        except asyncio.CancelledError:
            return  # Someone else responded → timer cancelled

        # Double-check: has someone replied since the question?
        try:
            # Fetch recent messages after the question
            after_messages = []
            async for msg in message.channel.history(after=message, limit=5):
                if not msg.author.bot and msg.id != message.id:
                    after_messages.append(msg)

            if after_messages:
                # Someone replied → don't auto-respond
                logger.debug(f"Skipping auto-response: {len(after_messages)} replies found")
                return
        except Exception:
            pass  # If we can't check, respond anyway

        # ── Show the bot noticed ────────────────────────────────────
        # Add a reaction to show the bot is engaging (animated feel)
        try:
            await message.add_reaction("⚡")
        except Exception:
            pass  # Reaction not critical

        # ── Generate response ────────────────────────────────────────
        await self._generate_and_send_response(message, confidence, is_auto=True)

    async def _handle_conversation_turn(self, message):
        """Handle a follow-up message in an active conversation."""
        user_id = message.author.id
        channel_id = message.channel.id

        # Rate limit check (skip for owner)
        if not self._is_guild_owner(message):
            tier_check = self.community.check_question_limit_hardware_aware(str(user_id))
            if not tier_check.allowed:
                self.conversations.end_conversation(user_id, channel_id)
                return

        # Add to conversation
        conv = self.conversations.add_user_message(user_id, channel_id, message.content)
        if conv is None:
            return

        # Get conversation context for Ollama
        context = self.conversations.get_context(user_id, channel_id)

        # Generate contextual response
        await self._generate_and_send_response(
            message, confidence=0.9, is_auto=False, context=context
        )

    async def _generate_and_send_response(
        self, message, confidence: float, is_auto: bool = True,
        context: Optional[list] = None
    ):
        """Generate an AI/KB response and send it to the channel."""
        import discord
        from slate.discord_interactive import SupportResponseView, get_ml_logger
        from slate.discord_bot_security import classify_intent

        question = message.content
        user_id = str(message.author.id)
        is_owner = self._is_guild_owner(message)

        # Rate limit check (skip for owner)
        if not is_owner:
            tier_check = self.community.check_question_limit_hardware_aware(user_id)
            if not tier_check.allowed:
                return  # Silently skip — don't spam rate limit messages on auto-response

        # Show typing indicator
        async with message.channel.typing():
            from slate.slate_discord_bot import _check_system_busy, _get_busy_fallback_embed

            # Build knowledge context from all SLATE sources
            knowledge_ctx = ""
            if self.context_builder:
                try:
                    knowledge_ctx = await self.context_builder.build_context(
                        question, message.channel.id, context,
                    )
                except Exception as e:
                    logger.debug(f"Context builder error in autoresponder: {e}")

            is_busy, busy_reason = _check_system_busy()

            ai_response = None
            source = None
            bot_reply = None

            if not is_busy:
                try:
                    if knowledge_ctx:
                        # Knowledge-aware AI with full context
                        ai_response = await self.onboarding.get_ai_support_response_with_knowledge(
                            question, knowledge_ctx, context,
                        )
                    elif context:
                        # Multi-turn: send conversation context
                        ai_response = await self.onboarding.get_ai_support_response_with_context(
                            question, context
                        )
                    else:
                        ai_response = await self.onboarding.get_ai_support_response(question)
                    source = "🧠 AI"
                except Exception:
                    ai_response = None

            if not ai_response:
                # Fall back to KB
                from slate.slate_community import find_support_answer
                ai_response = find_support_answer(question)
                source = "📚 KB"

            if not ai_response:
                if is_busy:
                    # Send busy fallback embed
                    embed = _get_busy_fallback_embed("auto-response")
                    bot_reply = await message.reply(embed=embed)

                    # Queue for deferred AI response when system frees up
                    self.deferred_queue.add(DeferredItem(
                        message=bot_reply,
                        question=question,
                        timestamp=time.time(),
                        channel_id=message.channel.id,
                        user_id=message.author.id,
                    ))
                    return
                else:
                    ai_response = (
                        "Interesting question! I don't have a specific answer right now, "
                        "but here are some resources:\n"
                        "• Check our [docs](https://synchronizedlivingarchitecture.github.io/S.L.A.T.E/)\n"
                        "• Browse specs with `/slate-specs`\n"
                        "• Submit a topic request with `/slate-feedback`"
                    )
                    source = "📋 General"

        # Sanitize output (AI content: allow ports in educational context)
        safe_response = self.security.sanitize_output(ai_response, ai_generated=True)
        if not safe_response.allowed:
            ai_response = "I found an answer but it contained sensitive information."
            source = "⚠️ Filtered"
        else:
            ai_response = safe_response.filtered_content

        # Classify intent for smart button display
        intent = classify_intent(question)

        # Build embed
        auto_label = "Auto-detected" if is_auto else "Conversation"
        embed = discord.Embed(
            description=ai_response,
            color=SLATE_COLOR,
            timestamp=datetime.now(timezone.utc),
        )
        embed.set_footer(
            text=f"slate.bot • {source} • {auto_label} • Reply to continue the conversation"
        )

        # Contextual buttons — only for tech/help questions, not casual
        view = None
        if intent["show_tech_buttons"]:
            spec_matches = self.context_builder.get_last_spec_matches() if self.context_builder else []
            view = SupportResponseView(
                question, self.context_builder, self.security,
                self.onboarding, spec_matches,
            )

        # Send response
        bot_reply = await message.reply(embed=embed, view=view)

        # ML logging
        ml = get_ml_logger()
        ml.log_interaction(
            "auto_response" if is_auto else "conversation_response",
            message.author.id,
            channel_name=message.channel.name if hasattr(message.channel, "name") else "",
            input_text=question[:300],
            output_text=ai_response[:200],
            metadata={"source": source, "intent": intent["intent"], "confidence": confidence},
        )

        # Update channel cooldown
        self._recent_channel_responses[message.channel.id] = time.time()

        # Start/update conversation
        if not self.conversations.is_in_conversation(message.author.id, message.channel.id):
            self.conversations.start_conversation(
                message.author.id, message.channel.id, question
            )
        self.conversations.add_bot_response(
            message.author.id, message.channel.id,
            ai_response, message_id=bot_reply.id
        )

        # Record the question (skip for owner — unlimited)
        if not is_owner:
            self.community.record_question(user_id)

        # Audit
        self.security.audit_log(
            "auto_response" if is_auto else "conversation_response",
            user_id,
            f"#{message.channel.name} conf={confidence:.2f}",
            input_text=question[:200],
        )

    def _cancel_pending(self, message_id: int):
        """Cancel a pending auto-response timer."""
        task = self._pending.pop(message_id, None)
        if task and not task.done():
            task.cancel()
            logger.debug(f"Auto-response cancelled for message {message_id}")

    async def start_background_tasks(self):
        """Start all background monitoring tasks."""
        asyncio.create_task(self.conversations.timeout_monitor())

        # Start deferred queue processor
        async def _get_ai(question, context):
            return await self.onboarding.get_ai_support_response(question)

        from slate.slate_discord_bot import _check_system_busy
        asyncio.create_task(
            self.deferred_queue.process_loop(_get_ai, _check_system_busy, self.security)
        )
        logger.info("Auto-responder background tasks started")
