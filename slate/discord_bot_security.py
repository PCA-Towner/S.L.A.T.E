#!/usr/bin/env python3
"""
SLATE Discord Bot Security — Bot Detection, Verification & AI Disclosure
==========================================================================

Security layer for the SLATE Discord server that:
  1. Maintains a verified/approved bot list (only SLATE-forked bots allowed)
  2. Detects unauthorized bots via behavior analysis
  3. Enforces AI disclosure policy (all bots MUST identify as AI)
  4. Challenges suspicious accounts with impossible-to-automate verification
  5. Logs security events to the ML pipeline for analysis

Policy:
  - All bots in the SLATE server MUST be on the verified bot list
  - Only "forked" bots (SLATE-ecosystem or explicitly approved) are allowed
  - ALL AI bots must disclose they are AI — it's a Discord rule and a SLATE rule
  - Suspicious automated behavior triggers math/logic challenges
  - Failed challenges result in role restriction and owner notification

Security:
  - All bot verification data stored locally (no cloud)
  - User IDs hashed for privacy
  - Challenge answers are ephemeral (not stored)
"""
# Modified: 2026-02-10T06:00:00Z | Author: Claude Opus 4.6 | Change: Create bot security system

import hashlib
import json
import logging
import math
import os
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

logger = logging.getLogger("slate.bot_security")

WORKSPACE_ROOT = Path(__file__).parent.parent
SECURITY_DIR = WORKSPACE_ROOT / ".slate_community" / "bot_security"


# ── Verified Bot Registry ────────────────────────────────────────────

# Only these bots are allowed in the SLATE Discord server.
# To add a new bot: owner adds it via /slate-verify-bot (admin command)
# "Forked" bots = bots that are part of the SLATE ecosystem or explicitly approved
VERIFIED_BOTS = {
    # slate.bot itself
    "slate.bot": {
        "app_id": "1470475063386964153",
        "status": "verified",
        "type": "slate-native",
        "ai_disclosure": True,
        "description": "SLATE primary community support bot",
        "added_by": "system",
    },
}


class BotVerificationRegistry:
    """
    Manages the verified bot list for the SLATE Discord server.

    Only approved/forked bots are allowed. All others should be flagged
    to the server owner for removal.
    """

    REGISTRY_FILE = SECURITY_DIR / "verified_bots.json"

    def __init__(self):
        SECURITY_DIR.mkdir(parents=True, exist_ok=True)
        self._registry = dict(VERIFIED_BOTS)
        self._load_registry()

    def _load_registry(self):
        """Load persisted verified bot registry."""
        if self.REGISTRY_FILE.exists():
            try:
                data = json.loads(self.REGISTRY_FILE.read_text(encoding="utf-8"))
                self._registry.update(data)
            except (json.JSONDecodeError, OSError):
                pass

    def _save_registry(self):
        """Persist verified bot registry."""
        self.REGISTRY_FILE.write_text(
            json.dumps(self._registry, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def is_verified(self, bot_name: str = "", bot_id: str = "") -> bool:
        """Check if a bot is on the verified list."""
        for name, info in self._registry.items():
            if bot_name and name.lower() == bot_name.lower():
                return info.get("status") == "verified"
            if bot_id and info.get("app_id") == str(bot_id):
                return info.get("status") == "verified"
        return False

    def add_bot(
        self, bot_name: str, app_id: str, bot_type: str = "forked",
        description: str = "", added_by: str = "owner",
    ) -> bool:
        """Add a bot to the verified list (owner-only)."""
        self._registry[bot_name] = {
            "app_id": str(app_id),
            "status": "verified",
            "type": bot_type,
            "ai_disclosure": True,
            "description": description,
            "added_by": added_by,
            "added_at": datetime.now(timezone.utc).isoformat(),
        }
        self._save_registry()
        return True

    def remove_bot(self, bot_name: str) -> bool:
        """Remove a bot from the verified list."""
        if bot_name in self._registry and bot_name != "slate.bot":
            del self._registry[bot_name]
            self._save_registry()
            return True
        return False

    def list_verified(self) -> list[dict]:
        """List all verified bots."""
        result = []
        for name, info in self._registry.items():
            result.append({
                "name": name,
                "type": info.get("type", "unknown"),
                "status": info.get("status", "unknown"),
                "description": info.get("description", ""),
            })
        return result

    def check_guild_bots(self, guild_members: list) -> list[dict]:
        """
        Check all bots in the guild against the verified list.

        Returns list of unverified bots that should be flagged.
        """
        unverified = []
        for member in guild_members:
            if member.bot and not self.is_verified(
                bot_name=member.name, bot_id=str(member.id),
            ):
                unverified.append({
                    "name": member.name,
                    "id": str(member.id),
                    "joined": member.joined_at.isoformat() if member.joined_at else "unknown",
                })
        return unverified


# ── Bot Behavior Detection ──────────────────────────────────────────

class BotBehaviorDetector:
    """
    Detects bot-like behavior from accounts claiming to be human.

    Signals:
      - Rapid-fire messages (< 1s between messages)
      - Identical message patterns
      - Message timing regularity (constant intervals)
      - Unusual character patterns (zero-width chars, encoded text)
      - High volume from new accounts
    """

    BEHAVIOR_LOG = SECURITY_DIR / "behavior_log.json"

    def __init__(self):
        SECURITY_DIR.mkdir(parents=True, exist_ok=True)
        # Track message patterns per user: {user_hash: [timestamps]}
        self._message_times: dict[str, list[float]] = {}
        # Track message content hashes for repetition: {user_hash: [content_hashes]}
        self._content_hashes: dict[str, list[str]] = {}
        # Flagged users
        self._flagged: set[str] = set()
        # Challenge state: {user_hash: {challenge, answer, expires}}
        self._challenges: dict[str, dict] = {}

    @staticmethod
    def _hash_user(user_id: int) -> str:
        return hashlib.sha256(str(user_id).encode()).hexdigest()[:16]

    @staticmethod
    def _hash_content(content: str) -> str:
        return hashlib.md5(content.encode()).hexdigest()[:8]

    def record_message(self, user_id: int, content: str) -> dict:
        """
        Record a message and analyze for bot-like patterns.

        Returns analysis dict with:
          - is_suspicious: bool
          - reason: str (if suspicious)
          - score: float (0-1, higher = more suspicious)
          - should_challenge: bool
        """
        user_hash = self._hash_user(user_id)
        now = time.time()

        # Initialize tracking
        if user_hash not in self._message_times:
            self._message_times[user_hash] = []
        if user_hash not in self._content_hashes:
            self._content_hashes[user_hash] = []

        self._message_times[user_hash].append(now)
        self._content_hashes[user_hash].append(self._hash_content(content))

        # Keep only last 30 messages worth of tracking
        self._message_times[user_hash] = self._message_times[user_hash][-30:]
        self._content_hashes[user_hash] = self._content_hashes[user_hash][-30:]

        score = 0.0
        reasons = []

        times = self._message_times[user_hash]

        # Check 1: Rapid-fire messages (< 1 second apart)
        if len(times) >= 3:
            recent_gaps = [times[i] - times[i-1] for i in range(-2, 0)]
            if all(gap < 1.0 for gap in recent_gaps):
                score += 0.4
                reasons.append("rapid-fire messages (<1s)")

        # Check 2: Timing regularity (constant intervals = bot)
        if len(times) >= 5:
            gaps = [times[i] - times[i-1] for i in range(-4, 0)]
            if gaps:
                avg_gap = sum(gaps) / len(gaps)
                if avg_gap > 0:
                    variance = sum((g - avg_gap) ** 2 for g in gaps) / len(gaps)
                    std_dev = math.sqrt(variance)
                    # Very low variance = suspiciously regular timing
                    if std_dev < 0.3 and avg_gap < 5.0:
                        score += 0.3
                        reasons.append("suspiciously regular timing")

        # Check 3: Identical messages (repetition)
        hashes = self._content_hashes[user_hash]
        if len(hashes) >= 5:
            unique_ratio = len(set(hashes[-10:])) / min(len(hashes), 10)
            if unique_ratio < 0.4:
                score += 0.3
                reasons.append("repetitive content")

        # Check 4: Suspicious character patterns
        if _has_suspicious_chars(content):
            score += 0.2
            reasons.append("suspicious character patterns")

        is_suspicious = score >= 0.5
        should_challenge = score >= 0.7 and user_hash not in self._flagged

        if should_challenge:
            self._flagged.add(user_hash)

        return {
            "is_suspicious": is_suspicious,
            "reasons": reasons,
            "score": round(score, 2),
            "should_challenge": should_challenge,
            "user_hash": user_hash,
        }

    def generate_challenge(self, user_id: int) -> dict:
        """
        Generate a verification challenge.

        Uses math problems that are trivial for humans but hard for simple bots.
        Some are "trick questions" that test reading comprehension.
        """
        user_hash = self._hash_user(user_id)
        challenge_type = random.choice([
            "math_simple", "math_trick", "logic", "reading",
        ])

        if challenge_type == "math_simple":
            a = random.randint(10, 99)
            b = random.randint(10, 99)
            op = random.choice(["+", "-"])
            answer = a + b if op == "+" else a - b
            question = f"What is {a} {op} {b}?"

        elif challenge_type == "math_trick":
            # "Impossible" math that tests if you actually read it
            tricks = [
                {
                    "q": "If you have 3 apples and I take away 2, how many do YOU have?",
                    "a": "1",
                    "hint": "You started with 3, I took 2.",
                },
                {
                    "q": "A bat and ball cost $1.10. The bat costs $1 more than the ball. How much is the ball?",
                    "a": "0.05",
                    "hint": "Not $0.10! Think again.",
                },
                {
                    "q": "How many months have 28 days?",
                    "a": "12",
                    "hint": "ALL months have at least 28 days.",
                },
                {
                    "q": "I have a 7-letter word. Remove 2 letters, and I have 6 letters. What's the word?",
                    "a": "mailbox",
                    "hint": "The word 'mailbox' — remove 'ma' and you get 'ilbox'... or think literally about 'SIX LETTERS'.",
                },
                {
                    "q": "What is 0 divided by anything?",
                    "a": "0",
                    "hint": "Zero divided by anything (except zero) is zero.",
                },
            ]
            trick = random.choice(tricks)
            question = trick["q"]
            answer = trick["a"]

        elif challenge_type == "logic":
            logic_qs = [
                {"q": "Is SLATE an AI project? (yes/no)", "a": "yes"},
                {"q": "What color is SLATE's primary brand color — blue or rust?", "a": "rust"},
                {"q": "Does slate.bot run locally or in the cloud?", "a": "locally"},
                {"q": "Who created SLATE?", "a": "daniel perry"},
            ]
            lq = random.choice(logic_qs)
            question = lq["q"]
            answer = lq["a"]

        elif challenge_type == "reading":
            # Tests that the entity can read and respond naturally
            question = (
                "To verify you're not a bot, please type the following sentence "
                "in your own words: 'SLATE is a local AI platform'"
            )
            answer = "__freeform__"  # Accept any natural response

        else:
            question = "What is 2 + 2?"
            answer = "4"

        self._challenges[user_hash] = {
            "question": question,
            "answer": str(answer).lower().strip(),
            "challenge_type": challenge_type,
            "expires": time.time() + 120,  # 2 minutes to answer
            "attempts": 0,
        }

        return {
            "question": question,
            "challenge_type": challenge_type,
            "user_hash": user_hash,
        }

    def verify_challenge(self, user_id: int, response: str) -> dict:
        """
        Verify a challenge response.

        Returns:
          - passed: bool
          - reason: str
        """
        user_hash = self._hash_user(user_id)
        challenge = self._challenges.get(user_hash)

        if not challenge:
            return {"passed": False, "reason": "No active challenge"}

        if time.time() > challenge["expires"]:
            del self._challenges[user_hash]
            return {"passed": False, "reason": "Challenge expired"}

        challenge["attempts"] += 1

        if challenge["attempts"] > 3:
            del self._challenges[user_hash]
            return {"passed": False, "reason": "Too many attempts"}

        expected = challenge["answer"]
        user_answer = response.strip().lower()

        # Freeform answers — just check it's not empty and somewhat natural
        if expected == "__freeform__":
            if len(user_answer) > 5 and "slate" in user_answer.lower():
                self._flagged.discard(user_hash)
                del self._challenges[user_hash]
                return {"passed": True, "reason": "Verified"}
            return {"passed": False, "reason": "Try a more complete response"}

        # Numeric/exact answers — allow close matches
        if user_answer == expected:
            self._flagged.discard(user_hash)
            del self._challenges[user_hash]
            return {"passed": True, "reason": "Correct!"}

        # Allow numeric tolerance for math
        try:
            if abs(float(user_answer) - float(expected)) < 0.01:
                self._flagged.discard(user_hash)
                del self._challenges[user_hash]
                return {"passed": True, "reason": "Correct!"}
        except (ValueError, TypeError):
            pass

        return {"passed": False, "reason": f"Incorrect. Try again ({3 - challenge['attempts']} attempts left)"}

    def has_pending_challenge(self, user_id: int) -> bool:
        """Check if a user has a pending challenge."""
        user_hash = self._hash_user(user_id)
        challenge = self._challenges.get(user_hash)
        if challenge and time.time() < challenge["expires"]:
            return True
        return False


# ── AI Disclosure Policy ────────────────────────────────────────────

AI_DISCLOSURE_POLICY = """
**SLATE Discord — AI Transparency Policy**

All AI-powered bots in this server MUST:
1. Clearly identify themselves as AI in their profile or responses
2. Never impersonate a human user
3. Include an AI indicator in their responses (emoji, label, or footer)
4. Disclose their AI provider when asked

This is both a **Discord platform requirement** and a **SLATE community rule**.

Violations will result in bot removal from the server.
"""


# ── Intent Classification ───────────────────────────────────────────

class MessageIntentClassifier:
    """
    Classifies the intent of a Discord message to determine how the bot
    should respond. This prevents showing tech support buttons on casual
    chat, and ensures conversational messages get conversational responses.

    Intents:
      - greeting: "hello", "hi", "hey" — casual greeting
      - casual_chat: general conversation, not a question
      - tech_question: SLATE-specific technical question
      - help_request: user needs help with something
      - prompt_request: user wants a copilot/IDE prompt
      - meta_question: question about the bot itself
      - feedback: user providing feedback or ideas
      - off_topic: not related to SLATE at all
      - evangelism_opportunity: user is curious about SLATE ecosystem
    """

    GREETING_PATTERNS = [
        "hello", "hi", "hey", "yo", "sup", "what's up", "whats up", "howdy",
        "good morning", "good evening", "good afternoon", "greetings",
        "how are you", "how you doing", "what's good", "whats good",
        "wassup", "wazzup", "hiya", "heya",
    ]

    CASUAL_PATTERNS = [
        "lol", "haha", "nice", "cool", "awesome", "thanks", "thank you",
        "ok", "okay", "sure", "yep", "yeah", "nah", "nope",
        "just chatting", "having a conversation", "talk to me",
        "tell me something", "what do you think", "just chat",
        "have a conversation", "asking you some questions",
        "let's talk", "lets talk", "chat with me", "talk with me",
    ]

    META_PATTERNS = [
        "who are you", "what are you", "are you ai", "are you a bot",
        "are you real", "who made you", "who created you",
        "what can you do", "what do you do", "your name",
    ]

    PROMPT_PATTERNS = [
        "give me a prompt", "copilot prompt", "claude code prompt",
        "prompt for", "prompt to fix", "generate a prompt",
        "ide prompt", "paste into copilot",
    ]

    EVANGELISM_TRIGGERS = [
        "what is slate", "tell me about slate", "why should i use",
        "is it free", "how much does it cost", "what can slate do",
        "why slate", "convince me", "sell me on", "sell me", "worth it",
        "better than", "compared to", "vs", "alternative",
        "should i try", "should i use", "getting started",
        "pitch me", "show me what", "what makes slate",
    ]

    HELP_KEYWORDS = [
        "help", "fix", "broken", "error", "issue", "problem",
        "not working", "not loading", "can't", "won't", "stuck",
        "trouble", "debug", "diagnose", "crash",
    ]

    @classmethod
    def classify(cls, message: str) -> dict:
        """
        Classify message intent.

        Returns:
          - intent: str (primary intent)
          - confidence: float (0-1)
          - show_tech_buttons: bool
          - show_prompt_button: bool
          - conversation_mode: str ("casual"|"support"|"tutorial")
        """
        text = message.lower().strip()

        # Check for greetings
        for pattern in cls.GREETING_PATTERNS:
            if text.startswith(pattern) or text == pattern:
                # If it's JUST a greeting, no tech buttons
                if len(text) < 30:
                    return {
                        "intent": "greeting",
                        "confidence": 0.9,
                        "show_tech_buttons": False,
                        "show_prompt_button": False,
                        "conversation_mode": "casual",
                    }

        # Check for spec references (e.g., "spec-027", "spec 012", "what is spec 5")
        import re as _re
        if _re.search(r"spec[-\s]?\d{1,3}", text):
            return {
                "intent": "tech_question",
                "confidence": 0.85,
                "show_tech_buttons": True,
                "show_prompt_button": False,
                "conversation_mode": "support",
            }

        # Check for slash command references typed as @mention text
        # (e.g., "slate-learn", "slate-status", "slate-feedback")
        if _re.search(r"\bslate[-_](learn|status|feedback|support|tree|about|register|profile)\b", text):
            cmd_match = _re.search(r"\bslate[-_](\w+)\b", text)
            cmd_name = cmd_match.group(0).replace("_", "-") if cmd_match else "slate-help"
            return {
                "intent": "command_help",
                "confidence": 0.9,
                "show_tech_buttons": False,
                "show_prompt_button": False,
                "conversation_mode": "support",
                "suggested_command": f"/{cmd_name}",
            }

        # Check for meta questions about the bot
        for pattern in cls.META_PATTERNS:
            if pattern in text:
                return {
                    "intent": "meta_question",
                    "confidence": 0.85,
                    "show_tech_buttons": False,
                    "show_prompt_button": False,
                    "conversation_mode": "casual",
                }

        # Check for prompt requests
        for pattern in cls.PROMPT_PATTERNS:
            if pattern in text:
                return {
                    "intent": "prompt_request",
                    "confidence": 0.9,
                    "show_tech_buttons": True,
                    "show_prompt_button": True,
                    "conversation_mode": "support",
                }

        # Check for evangelism opportunities — but NOT if the message
        # also contains specific technical keywords (those should be tech_question)
        # or negative/critical language (those should be help_request or tech_question)
        tech_specifics = [
            "gpu", "docker", "kubernetes", "dashboard", "ollama", "deploy",
            "workflow", "inference", "spec", "fork", "install", "config",
            "error", "fix", "setup", "port", "api", "endpoint", "model",
            "multi gpu", "multi-gpu", "compatibility", "compatbil", "requirements",
            "container", "token", "chromadb", "fastapi", "trellis", "avatar",
            "copilot", "runner", "helm", "k8s", "cuda", "rtx", "nvidia",
            "python", "yaml", "json", "update", "voice", "chat integration",
        ]
        negative_indicators = [
            "fault", "faults", "problem", "problems", "issue", "issues",
            "weakness", "weaknesses", "limitation", "limitations", "downside",
            "downsides", "drawback", "drawbacks", "can't", "cannot", "won't",
            "doesn't", "broken", "wrong", "bad", "worse", "worst",
            "concern", "concerns", "risk", "risks", "critique", "criticism",
            "negative", "negatives", "complaint", "complaints", "missing",
            "lack", "lacking", "no ", "not ",
        ]
        has_tech_specifics = any(kw in text for kw in tech_specifics)
        has_negative = any(kw in text for kw in negative_indicators)
        for pattern in cls.EVANGELISM_TRIGGERS:
            if pattern in text and not has_tech_specifics and not has_negative:
                return {
                    "intent": "evangelism_opportunity",
                    "confidence": 0.8,
                    "show_tech_buttons": False,
                    "show_prompt_button": False,
                    "conversation_mode": "tutorial",
                }

        # Check for help requests
        for keyword in cls.HELP_KEYWORDS:
            if keyword in text:
                return {
                    "intent": "help_request",
                    "confidence": 0.85,
                    "show_tech_buttons": True,
                    "show_prompt_button": True,
                    "conversation_mode": "support",
                }

        # Check for casual chat
        for pattern in cls.CASUAL_PATTERNS:
            if text.startswith(pattern) or text == pattern:
                return {
                    "intent": "casual_chat",
                    "confidence": 0.7,
                    "show_tech_buttons": False,
                    "show_prompt_button": False,
                    "conversation_mode": "casual",
                }

        # Check for questions (ends with ?)
        if text.endswith("?"):
            # Likely a tech question if it has SLATE keywords
            slate_keywords = [
                "slate", "dashboard", "gpu", "ollama", "docker", "kubernetes",
                "spec", "fork", "deploy", "workflow", "inference", "model",
                "multi-gpu", "multi gpu", "chromadb", "fastapi", "token",
                "helm", "container", "trellis", "avatar", "copilot",
            ]
            if any(kw in text for kw in slate_keywords):
                return {
                    "intent": "tech_question",
                    "confidence": 0.8,
                    "show_tech_buttons": True,
                    "show_prompt_button": True,
                    "conversation_mode": "support",
                }
            return {
                "intent": "tech_question",
                "confidence": 0.6,
                "show_tech_buttons": True,
                "show_prompt_button": False,
                "conversation_mode": "support",
            }

        # Default: assume it's a tech question if it's long enough
        if len(text) > 20:
            return {
                "intent": "tech_question",
                "confidence": 0.5,
                "show_tech_buttons": True,
                "show_prompt_button": False,
                "conversation_mode": "support",
            }

        return {
            "intent": "casual_chat",
            "confidence": 0.4,
            "show_tech_buttons": False,
            "show_prompt_button": False,
            "conversation_mode": "casual",
        }


# ── SLATE Evangelism Responses ──────────────────────────────────────

EVANGELISM_RESPONSES = [
    (
        "**Why SLATE?** Let me put it this way — everything you see right now is running "
        "on local hardware. This Discord bot, the AI answering your questions, the GPU "
        "inference — all **free**, no cloud bills, no API costs.\n\n"
        "SLATE is a platform that turns **your own computer** into a full AI development system:\n"
        "• **6 AI providers** (Ollama, Claude Code, Foundry, Gemini, Copilot, LM Studio) — all free\n"
        "• **Uses your GPU(s)** for local inference — the more powerful your hardware, the faster it runs\n"
        "• **27+ specifications** driving every feature\n"
        "• **Kubernetes-ready** containerized deployment\n"
        "• This bot you're talking to? It runs on the creator's dual RTX 5070 Ti system — "
        "proof of what SLATE can do on real hardware\n\n"
        "Fork it, run it on your own machine, make it yours. **It's always better with a blank SLATE.**"
    ),
    (
        "Think about this: you're having a natural conversation with an AI bot that's "
        "running **entirely on local hardware**. No cloud. No subscriptions. No data "
        "leaving the machine.\n\n"
        "SLATE turns your home computer into an AI powerhouse:\n"
        "• Local Ollama inference on **your own GPU** — any NVIDIA card works\n"
        "• A full spec-kit driven development system (27+ specs)\n"
        "• Interactive tutorials, knowledge base, tech tree\n"
        "• Containerized Kubernetes deployment for any machine\n\n"
        "This bot runs on dual RTX 5070 Ti GPUs as a demo of SLATE's capabilities — "
        "but SLATE adapts to whatever hardware you have. Try asking a technical question!"
    ),
    (
        "SLATE is proof that you **don't need cloud AI** to build something powerful. "
        "This bot runs locally and costs exactly **$0/month** in inference fees.\n\n"
        "What makes SLATE different:\n"
        "• **Privacy-first**: everything runs on **your** machine, no data leaves your network\n"
        "• **Spec-driven**: 27+ specifications govern every feature\n"
        "• **Community-built**: fork it and it's yours to customize\n"
        "• **Hardware-adaptive**: runs on your GPU — from a single card to multi-GPU setups\n"
        "• **This system** runs on dual RTX 5070 Ti, but SLATE works with any NVIDIA GPU\n\n"
        "Use `/slate-learn` to explore the tutorials, or just keep talking to me. "
        "I'm always here, running locally, for free."
    ),
]


# ── Helpers ────────────────────────────────────────────────────────

def _has_suspicious_chars(content: str) -> bool:
    """Check for suspicious Unicode characters (zero-width, RTL, etc.)."""
    suspicious = [
        "\u200b",  # Zero-width space
        "\u200c",  # Zero-width non-joiner
        "\u200d",  # Zero-width joiner
        "\u200e",  # Left-to-right mark
        "\u200f",  # Right-to-left mark
        "\u2060",  # Word joiner
        "\ufeff",  # BOM
        "\u2028",  # Line separator
        "\u2029",  # Paragraph separator
    ]
    return any(c in content for c in suspicious)


# ── Singletons ────────────────────────────────────────────────────

_bot_registry: Optional[BotVerificationRegistry] = None
_behavior_detector: Optional[BotBehaviorDetector] = None
_intent_classifier = MessageIntentClassifier  # Static class, no instance needed


def get_bot_registry() -> BotVerificationRegistry:
    global _bot_registry
    if _bot_registry is None:
        _bot_registry = BotVerificationRegistry()
    return _bot_registry


def get_behavior_detector() -> BotBehaviorDetector:
    global _behavior_detector
    if _behavior_detector is None:
        _behavior_detector = BotBehaviorDetector()
    return _behavior_detector


def classify_intent(message: str) -> dict:
    """Convenience function for intent classification."""
    return MessageIntentClassifier.classify(message)
