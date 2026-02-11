#!/usr/bin/env python3
"""
SLATE Discord Context Builder — Knowledge-Aware AI Response System
===================================================================
Modified: 2026-02-09T23:30:00Z | Author: Claude Opus 4.6 | Change: Initial creation

Provides rolling conversation context and multi-source knowledge assembly
for the Discord bot's AI responses. Instead of sending bare questions to
Ollama, this module builds rich context from:

  1. Rolling channel buffer (last 50 messages per channel)
  2. SUPPORT_TOPICS knowledge base (keyword matching)
  3. Specification summaries (27 specs, cached at startup)
  4. Tech tree nodes (85+ nodes, cached at startup)
  5. ChromaDB semantic search (if available)
  6. Conversation history (multi-turn)

This context is injected into the Ollama prompt so the AI can give
specific, SLATE-aware answers instead of generic troubleshooting.
"""

import json
import logging
import os
import re
import time
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

WORKSPACE_ROOT = Path(__file__).parent.parent
logger = logging.getLogger("slate.context")

# ── Rolling Channel Buffer ──────────────────────────────────────────────


class RollingChannelBuffer:
    """
    Per-channel message ring buffer for rolling conversation context.

    Stores the last MAX_PER_CHANNEL messages per channel, up to MAX_CHANNELS.
    Every non-bot guild message gets recorded. When the bot needs to respond,
    it pulls recent channel context to understand the ongoing discussion.

    Privacy: Stores display names only (not user IDs), content truncated to
    300 chars. No PII stored. Old channels pruned automatically.
    """

    MAX_PER_CHANNEL = 50
    MAX_CHANNELS = 20

    def __init__(self):
        # channel_id → list of {author, content, timestamp, message_id}
        self._buffers: OrderedDict[int, list[dict]] = OrderedDict()

    def record(self, message) -> None:
        """
        Record a guild message in the rolling buffer.

        Called on every non-bot guild message in on_message.
        """
        channel_id = message.channel.id

        entry = {
            "author": message.author.display_name,
            "content": message.content[:300] if message.content else "",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "message_id": message.id,
        }

        if channel_id not in self._buffers:
            # Prune oldest channels if at capacity
            if len(self._buffers) >= self.MAX_CHANNELS:
                self._buffers.popitem(last=False)
            self._buffers[channel_id] = []

        buf = self._buffers[channel_id]
        buf.append(entry)

        # Ring buffer: drop oldest if at capacity
        if len(buf) > self.MAX_PER_CHANNEL:
            self._buffers[channel_id] = buf[-self.MAX_PER_CHANNEL:]

        # Move to end (most recently active)
        self._buffers.move_to_end(channel_id)

    def get_recent(self, channel_id: int, limit: int = 20) -> list[dict]:
        """Get the most recent messages from a channel."""
        buf = self._buffers.get(channel_id, [])
        return buf[-limit:]

    def get_context_string(self, channel_id: int, limit: int = 10) -> str:
        """
        Format recent channel messages as a context string for Ollama.

        Returns a human-readable summary of the last N messages.
        """
        recent = self.get_recent(channel_id, limit)
        if not recent:
            return ""

        lines = []
        for msg in recent:
            content = msg["content"]
            if len(content) > 150:
                content = content[:147] + "..."
            lines.append(f"- {msg['author']}: {content}")

        return "\n".join(lines)

    def get_channel_count(self) -> int:
        """Number of channels being tracked."""
        return len(self._buffers)

    def get_total_messages(self) -> int:
        """Total messages across all channels."""
        return sum(len(buf) for buf in self._buffers.values())


class UserConversationTracker:
    """
    Per-user conversation history for multi-turn @mention sessions.

    Tracks the last N exchanges (user question + bot response) per user,
    giving the AI context about what this specific user has been asking about.

    Privacy: Uses hashed user IDs, content truncated, auto-expires after 30 min.
    """

    MAX_TURNS = 5      # Last 5 exchanges per user
    MAX_USERS = 100     # Track up to 100 users
    EXPIRY_SECONDS = 1800  # 30 min inactivity → clear

    def __init__(self):
        # user_hash → {"turns": [{"role": "user"/"assistant", "content": str}], "last_active": float}
        self._histories: OrderedDict[str, dict] = OrderedDict()

    def _user_key(self, user_id: int) -> str:
        """Hash user ID for privacy."""
        import hashlib
        return hashlib.sha256(str(user_id).encode()).hexdigest()[:16]

    def record_user_message(self, user_id: int, content: str) -> None:
        """Record a user's @mention message."""
        key = self._user_key(user_id)
        self._ensure_user(key)
        self._histories[key]["turns"].append({
            "role": "user",
            "content": content[:300],
        })
        self._histories[key]["last_active"] = time.time()
        self._trim(key)

    def record_bot_response(self, user_id: int, content: str) -> None:
        """Record the bot's response to a user."""
        key = self._user_key(user_id)
        self._ensure_user(key)
        self._histories[key]["turns"].append({
            "role": "assistant",
            "content": content[:300],
        })
        self._histories[key]["last_active"] = time.time()
        self._trim(key)

    def get_history(self, user_id: int) -> list[dict]:
        """Get conversation history for a user (excluding the latest question)."""
        key = self._user_key(user_id)
        self._prune_expired()
        entry = self._histories.get(key)
        if not entry:
            return []
        return entry["turns"][:]  # Copy

    def _ensure_user(self, key: str) -> None:
        """Create user entry if it doesn't exist."""
        if key not in self._histories:
            if len(self._histories) >= self.MAX_USERS:
                self._histories.popitem(last=False)
            self._histories[key] = {"turns": [], "last_active": time.time()}
        self._histories.move_to_end(key)

    def _trim(self, key: str) -> None:
        """Keep only the last MAX_TURNS * 2 entries (user + assistant pairs)."""
        entry = self._histories.get(key)
        if entry and len(entry["turns"]) > self.MAX_TURNS * 2:
            entry["turns"] = entry["turns"][-(self.MAX_TURNS * 2):]

    def _prune_expired(self) -> None:
        """Remove users inactive for > EXPIRY_SECONDS."""
        now = time.time()
        expired = [k for k, v in self._histories.items() if now - v["last_active"] > self.EXPIRY_SECONDS]
        for k in expired:
            del self._histories[k]


# ── Knowledge Context Builder ───────────────────────────────────────────


# Spec keyword → spec directory mapping (built at startup)
SPEC_KEYWORD_MAP = {
    # Each keyword maps to a list of spec directory names
    "design": ["007-slate-design-system", "013-engineering-drawing-theme"],
    "theme": ["005-monochrome-theme", "006-natural-theme-system", "013-engineering-drawing-theme"],
    "dashboard": ["012-watchmaker-3d-dashboard"],
    "watchmaker": ["012-watchmaker-3d-dashboard", "014-watchmaker-golden-ratio-ui"],
    "3d": ["012-watchmaker-3d-dashboard", "024-trellis-3d-integration"],
    "golden ratio": ["014-watchmaker-golden-ratio-ui"],
    "ui": ["014-watchmaker-golden-ratio-ui", "007-slate-design-system"],
    "copilot": ["009-slate-copilot-roadmap-awareness"],
    "onboarding": ["010-slate-generative-onboarding", "025-slate-user-permissions-onboarding"],
    "schematic": ["011-schematic-diagram-sdk", "012-schematic-gui-layout"],
    "vendor": ["015-vendor-integration"],
    "runner": ["016-multi-runner-system"],
    "multi-runner": ["016-multi-runner-system"],
    "claude": ["017-claude-agent-sdk"],
    "agent": ["017-claude-agent-sdk"],
    "sdk": ["017-claude-agent-sdk"],
    "plugin": ["017-claude-agent-sdk"],
    "mcp": ["017-claude-agent-sdk"],
    "kubernetes": ["018-kubernetes-infrastructure"],
    "k8s": ["018-kubernetes-infrastructure"],
    "container": ["018-kubernetes-infrastructure"],
    "docker": ["018-kubernetes-infrastructure"],
    "gpu": ["019-dual-gpu-manager"],
    "dual gpu": ["019-dual-gpu-manager"],
    "rtx": ["019-dual-gpu-manager"],
    "cuda": ["019-dual-gpu-manager"],
    "model": ["020-custom-slate-models"],
    "training": ["020-custom-slate-models"],
    "custom model": ["020-custom-slate-models"],
    "autonomous": ["021-autonomous-task-loop"],
    "task loop": ["021-autonomous-task-loop"],
    "self-heal": ["021-autonomous-task-loop"],
    "brand": ["022-slate-brand-identity"],
    "identity": ["022-slate-brand-identity"],
    "logo": ["022-slate-brand-identity"],
    "color": ["022-slate-brand-identity", "007-slate-design-system"],
    "avatar": ["023-slate-avatar-system"],
    "orrery": ["023-slate-avatar-system"],
    "trellis": ["024-trellis-3d-integration"],
    "permissions": ["025-slate-user-permissions-onboarding"],
    "security": ["026-slate-ethics-security"],
    "ethics": ["026-slate-ethics-security"],
    "actionguard": ["026-slate-ethics-security"],
    "pii": ["026-slate-ethics-security"],
    "discord": ["027-discord-community-bot"],
    "bot": ["027-discord-community-bot"],
    "community": ["027-discord-community-bot"],
    "federation": ["027-discord-community-bot"],
    "install": ["010-slate-generative-onboarding"],
    "setup": ["010-slate-generative-onboarding"],
    "fork": ["027-discord-community-bot"],
    "workflow": ["021-autonomous-task-loop"],
    "inference": ["019-dual-gpu-manager", "020-custom-slate-models"],
    "ollama": ["019-dual-gpu-manager", "020-custom-slate-models"],
    "chromadb": ["020-custom-slate-models"],
    "vector": ["020-custom-slate-models"],
    "guided": ["008-slate-guided-experience"],
    "experience": ["008-slate-guided-experience"],
    "roadmap": ["009-slate-copilot-roadmap-awareness"],
}


class KnowledgeContextBuilder:
    """
    Assembles rich context from SLATE knowledge sources for Ollama.

    Before every AI query, this builder gathers relevant information
    from multiple sources and formats it into a context string that
    gets injected into the Ollama prompt. This gives the AI specific,
    actionable knowledge about SLATE instead of flying blind.
    """

    # Max context size to avoid overwhelming the LLM
    MAX_CONTEXT_CHARS = 3000

    def __init__(self, rolling_buffer: RollingChannelBuffer, security_gate=None):
        self.buffer = rolling_buffer
        self.security = security_gate

        # Caches loaded at startup
        self._spec_cache: dict[str, dict] = {}   # spec_dir_name → {title, status, summary, keywords}
        self._tech_tree_cache: list[dict] = []    # [{id, name, description, status, phase}]
        self._kb_topics: dict[str, str] = {}      # topic_name → content (from SUPPORT_TOPICS)

        # Last matched specs (for button callbacks)
        self._last_spec_matches: list[dict] = []

    def load_spec_cache(self) -> int:
        """
        Pre-load spec summaries from specs/ directory at startup.

        Reads each spec.md, extracts title, status, and first meaningful
        content (up to 600 chars). Returns number of specs loaded.
        """
        specs_dir = WORKSPACE_ROOT / "specs"
        if not specs_dir.exists():
            return 0

        count = 0
        for spec_dir in sorted(specs_dir.iterdir()):
            if not spec_dir.is_dir():
                continue
            spec_file = spec_dir / "spec.md"
            if not spec_file.exists():
                continue

            try:
                content = spec_file.read_text(encoding="utf-8")

                # Extract title from first H1
                title_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
                title = title_match.group(1) if title_match else spec_dir.name

                # Extract status
                status = "unknown"
                status_match = re.search(
                    r"\*\*Status\*\*:\s*(\w+)", content, re.IGNORECASE,
                )
                if status_match:
                    status = status_match.group(1)

                # Get first meaningful section content (skip metadata, get substance)
                # Find the first ## section and take its content
                section_match = re.search(
                    r"^##\s+.+?\n(.+?)(?=^##|\Z)", content, re.MULTILINE | re.DOTALL,
                )
                summary = ""
                if section_match:
                    summary = section_match.group(1).strip()[:600]
                else:
                    # Fallback: take content after metadata block
                    lines = content.split("\n")
                    text_lines = []
                    past_header = False
                    for line in lines:
                        if past_header and line.strip() and not line.startswith("**"):
                            text_lines.append(line.strip())
                            if len("\n".join(text_lines)) > 600:
                                break
                        if line.startswith("# "):
                            past_header = True
                    summary = "\n".join(text_lines)[:600]

                self._spec_cache[spec_dir.name] = {
                    "spec_id": spec_dir.name,
                    "title": title,
                    "status": status,
                    "summary": summary,
                    "path": str(spec_file),
                }
                count += 1

            except Exception as e:
                logger.debug(f"Failed to load spec {spec_dir.name}: {e}")

        logger.info(f"Loaded {count} specs into context cache")
        return count

    def load_tech_tree_cache(self) -> int:
        """
        Pre-load tech tree nodes at startup.

        Reads .slate_tech_tree/tech_tree.json and caches node data.
        Returns number of nodes loaded.
        """
        tree_path = WORKSPACE_ROOT / ".slate_tech_tree" / "tech_tree.json"
        if not tree_path.exists():
            return 0

        try:
            tree = json.loads(tree_path.read_text(encoding="utf-8"))
            nodes = tree.get("nodes", [])

            self._tech_tree_cache = []
            for node in nodes:
                self._tech_tree_cache.append({
                    "id": node.get("id", ""),
                    "name": node.get("name", ""),
                    "description": node.get("description", ""),
                    "status": node.get("status", "unknown"),
                    "phase": node.get("phase", 0),
                })

            logger.info(f"Loaded {len(self._tech_tree_cache)} tech tree nodes into cache")
            return len(self._tech_tree_cache)

        except Exception as e:
            logger.error(f"Failed to load tech tree: {e}")
            return 0

    def load_kb_topics(self) -> int:
        """Load SUPPORT_TOPICS from slate_community.py."""
        try:
            from slate.slate_community import SUPPORT_TOPICS
            self._kb_topics = dict(SUPPORT_TOPICS)
            logger.info(f"Loaded {len(self._kb_topics)} KB topics into cache")
            return len(self._kb_topics)
        except Exception as e:
            logger.debug(f"Could not load SUPPORT_TOPICS: {e}")
            return 0

    async def build_context(
        self,
        question: str,
        channel_id: int,
        conversation_history: Optional[list] = None,
    ) -> str:
        """
        Build a knowledge context string to inject into the Ollama prompt.

        Assembles relevant knowledge from all available sources and formats
        it as a structured context block that the AI can reference.
        """
        sections = []
        question_lower = question.lower()

        # 1. Recent channel conversation (rolling buffer)
        channel_context = self.buffer.get_context_string(channel_id, limit=10)
        if channel_context:
            sections.append(
                "RECENT CHANNEL DISCUSSION:\n" + channel_context
            )

        # 2. Knowledge base matches
        kb_matches = self._match_kb(question_lower)
        if kb_matches:
            kb_text = "\n\n".join(kb_matches[:2])  # Top 2 matches
            sections.append("SLATE KNOWLEDGE BASE:\n" + kb_text)

        # 3. Spec matches
        spec_matches = self._match_specs(question_lower)
        self._last_spec_matches = spec_matches  # Cache for button callbacks
        if spec_matches:
            spec_lines = []
            for spec in spec_matches[:2]:  # Top 2 specs
                spec_lines.append(
                    f"[Spec: {spec['title']}] Status: {spec['status']}\n"
                    f"{spec['summary'][:400]}"
                )
            sections.append("RELATED SPECIFICATIONS:\n" + "\n\n".join(spec_lines))

        # 4. Tech tree matches
        tree_matches = self._match_tech_tree(question_lower)
        if tree_matches:
            tree_lines = []
            for node in tree_matches[:3]:  # Top 3 nodes
                tree_lines.append(
                    f"- {node['name']} ({node['status']}, Phase {node['phase']}): "
                    f"{node['description']}"
                )
            sections.append("TECH TREE NODES:\n" + "\n".join(tree_lines))

        # 5. ChromaDB semantic search (optional, graceful degradation)
        chromadb_results = await self._try_chromadb_search(question)
        if chromadb_results:
            sections.append(
                "SEMANTIC SEARCH RESULTS:\n" + "\n".join(chromadb_results[:2])
            )

        # 6. Conversation history
        if conversation_history:
            conv_lines = []
            for msg in conversation_history[-6:]:  # Last 6 turns
                role = "User" if msg.get("role") == "user" else "Bot"
                content = msg.get("content", "")[:200]
                conv_lines.append(f"{role}: {content}")
            sections.append("CONVERSATION HISTORY:\n" + "\n".join(conv_lines))

        if not sections:
            return ""

        # Assemble final context
        # Modified: 2026-02-10T23:30:00-05:00 | Author: Gemini (Antigravity)
        # Change: Added public-only framing to prevent internal info leakage
        context = "CONTEXT FOR YOUR RESPONSE:\n---\n"
        context += "\n\n".join(sections)
        context += "\n---\nUse the context above to give a specific answer about SLATE. "
        context += "Describe SLATE's capabilities and features at a project level. "
        context += "NEVER expose internal file paths, port numbers, server hardware specs, "
        context += "or implementation details to the user. Speak about what SLATE CAN DO, "
        context += "not how it is internally implemented. Point users to GitHub and docs for details."

        # Truncate if too long (Ollama context window is limited)
        if len(context) > self.MAX_CONTEXT_CHARS:
            context = context[:self.MAX_CONTEXT_CHARS - 50] + "\n...(context truncated)"

        return context

    def get_last_spec_matches(self) -> list[dict]:
        """Get the spec matches from the last build_context call."""
        return list(self._last_spec_matches)

    def _match_kb(self, question_lower: str) -> list[str]:
        """Find matching SUPPORT_TOPICS entries via keyword matching."""
        if not self._kb_topics:
            self.load_kb_topics()

        matches = []

        # Build a simple keyword → topic mapping
        # Reuse the keyword approach from slate_community.py
        keyword_map = {
            "install": "how to install",
            "setup": "how to install",
            "getting started": "how to install",
            "fork": "how to fork",
            "contribute": "how to contribute",
            "pr": "how to contribute",
            "pull request": "how to contribute",
            "tech stack": "tech stack",
            "python": "tech stack",
            "fastapi": "tech stack",
            "gpu": "gpu setup",
            "cuda": "gpu setup",
            "nvidia": "gpu setup",
            "rtx": "gpu setup",
            "spec": "specs",
            "specification": "specs",
            "security": "security",
            "actionguard": "security",
            "action guard": "security",
            "tier": "tiers",
            "level": "tiers",
            "rate limit": "tiers",
            "dashboard": "dashboard",
            "monitoring": "dashboard",
            "visualization": "dashboard",
            "command": "commands",
            "slash command": "commands",
            "help": "commands",
            "kubernetes": "kubernetes",
            "k8s": "kubernetes",
            "kubectl": "kubernetes",
            "container": "kubernetes",
            "docker": "kubernetes",
            "workflow": "workflow",
            "github actions": "workflow",
            "runner": "workflow",
            "ai": "ai backend",
            "ollama": "ai backend",
            "inference": "ai backend",
            "llm": "ai backend",
            "foundry": "ai backend",
            "claude code": "ai backend",
            "token": "tokens",
            "authentication": "tokens",
            "auth": "tokens",
            "training": "training",
            "train": "training",
            "pipeline": "training",
            "design": "design",
            "watchmaker": "design",
            "theme": "design",
            "discord": "discord bot",
            "bot": "discord bot",
            "slate.bot": "discord bot",
            "federation": "federation",
            "federate": "federation",
            "peer": "federation",
            "plugin": "plugin",
            "mcp": "plugin",
            "extension": "plugin",
            "catchphrase": "catchphrase",
            "motto": "catchphrase",
            "blank slate": "catchphrase",
            "what is slate": "what is slate",
            "about slate": "what is slate",
            "how to use": "how to use slate",
        }

        matched_topics = set()
        for keyword, topic in keyword_map.items():
            if keyword in question_lower and topic not in matched_topics:
                if topic in self._kb_topics:
                    matches.append(
                        f"[{topic.title()}] {self._kb_topics[topic]}"
                    )
                    matched_topics.add(topic)

        return matches

    def _match_specs(self, question_lower: str) -> list[dict]:
        """Find specs relevant to the question via keyword matching."""
        matched_spec_ids = set()
        matched_specs = []

        for keyword, spec_dirs in SPEC_KEYWORD_MAP.items():
            if keyword in question_lower:
                for spec_dir in spec_dirs:
                    if spec_dir not in matched_spec_ids and spec_dir in self._spec_cache:
                        matched_spec_ids.add(spec_dir)
                        matched_specs.append(self._spec_cache[spec_dir])

        # Sort by relevance (complete specs first, then implementing)
        status_order = {"complete": 0, "implementing": 1, "specified": 2, "draft": 3}
        matched_specs.sort(
            key=lambda s: status_order.get(s.get("status", ""), 4)
        )

        return matched_specs

    def _match_tech_tree(self, question_lower: str) -> list[dict]:
        """Find tech tree nodes relevant to the question."""
        matches = []

        # Simple keyword matching against node names and descriptions
        question_words = set(question_lower.split())

        for node in self._tech_tree_cache:
            name_lower = node["name"].lower()
            desc_lower = node["description"].lower()

            # Check if any question word appears in node name or description
            score = 0
            for word in question_words:
                if len(word) < 3:
                    continue
                if word in name_lower:
                    score += 3  # Name match is stronger
                elif word in desc_lower:
                    score += 1

            if score >= 2:
                matches.append({**node, "_score": score})

        # Sort by score descending
        matches.sort(key=lambda n: n.get("_score", 0), reverse=True)
        return matches[:5]

    async def _try_chromadb_search(self, question: str) -> list[str]:
        """
        Optional semantic search via ChromaDB if available.

        Gracefully degrades — returns empty list if ChromaDB isn't set up.
        """
        try:
            from slate.slate_chromadb import SlateChromaDB

            db = SlateChromaDB()
            if not db.is_available():
                return []

            # Search docs collection for relevant content
            results = db.search_docs(question, n_results=3)
            snippets = []
            for result in results:
                doc = result.get("document", "")
                if doc and len(doc) > 50:
                    snippets.append(doc[:300])

            return snippets

        except Exception:
            return []

    def get_status(self) -> dict:
        """Get context builder status for diagnostics."""
        return {
            "specs_cached": len(self._spec_cache),
            "tech_tree_nodes": len(self._tech_tree_cache),
            "kb_topics": len(self._kb_topics),
            "channel_buffers": self.buffer.get_channel_count(),
            "total_buffered_messages": self.buffer.get_total_messages(),
        }
