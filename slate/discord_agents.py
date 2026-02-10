#!/usr/bin/env python3
"""
SLATE Discord Agent Bridge — Agent Registry + FORGE Viewer
============================================================

Provides Discord commands for viewing SLATE agent status, routing tasks
to agents, and reading the FORGE.md collaborative operations log.

Architecture:
  Discord → discord_agents.py → instruction_loader.py → Agent Registry
                               → FORGE.md (append-only log)
                               → unified_ai_backend.py → Ollama providers

Security:
  - All output sanitized through discord_security.py
  - No system internals (IPs, ports, tokens) exposed
  - Agent routing respects ActionGuard patterns
  - FORGE entries are read-only from Discord (append via CLI only)
"""
# Modified: 2026-02-10T05:00:00Z | Author: COPILOT | Change: Create Discord agent bridge module

import json
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Any

logger = logging.getLogger("slate.discord.agents")

# Workspace root
WORKSPACE = Path(os.environ.get("SLATE_WORKSPACE", Path(__file__).parent.parent))

# Agent definitions (mirrors instruction_loader.py registry)
AGENT_REGISTRY = {
    "ALPHA": {
        "role": "Coding Agent",
        "emoji": "⚡",
        "patterns": ["implement", "code", "build", "fix"],
        "gpu": True,
        "model": "slate-coder (12B)",
        "description": "Code generation, bug fixes, feature implementation",
    },
    "BETA": {
        "role": "Testing Agent",
        "emoji": "🧪",
        "patterns": ["test", "validate", "verify", "coverage"],
        "gpu": True,
        "model": "slate-coder (12B)",
        "description": "Test creation, validation, coverage analysis",
    },
    "GAMMA": {
        "role": "Planning Agent",
        "emoji": "📊",
        "patterns": ["analyze", "plan", "research", "document"],
        "gpu": False,
        "model": "slate-planner (7B)",
        "description": "Architecture planning, documentation, research",
    },
    "DELTA": {
        "role": "External Bridge",
        "emoji": "🔌",
        "patterns": ["claude", "mcp", "sdk", "integration"],
        "gpu": False,
        "model": "N/A",
        "description": "External tool integration, MCP bridge, SDK ops",
    },
    "COPILOT": {
        "role": "Full Orchestration",
        "emoji": "🤖",
        "patterns": ["complex", "multi-step"],
        "gpu": True,
        "model": "All models",
        "description": "Multi-step orchestration, complex task coordination",
    },
    "COPILOT_CHAT": {
        "role": "Chat Participant",
        "emoji": "💬",
        "patterns": ["diagnose", "investigate", "troubleshoot", "explain"],
        "gpu": False,
        "model": "N/A (VS Code)",
        "description": "Interactive troubleshooting via @slate VS Code participant",
    },
    "ANTIGRAVITY": {
        "role": "Primary Developer",
        "emoji": "🌀",
        "patterns": ["architect", "refactor", "master"],
        "gpu": True,
        "model": "Gemini (Google AI Ultra)",
        "description": "Architecture design, major refactoring, system mastery",
    },
    "CLAUDECODE": {
        "role": "Inference + Collaboration",
        "emoji": "🧠",
        "patterns": ["inference", "prompt", "reasoning", "bridge"],
        "gpu": False,
        "model": "Claude Opus 4.6 (Anthropic)",
        "description": "Complex reasoning, prompt engineering, cross-agent coordination",
    },
}


class AgentBridge:
    """Bridge between Discord bot and the SLATE agent registry."""

    def __init__(self, security_gate=None):
        self.security = security_gate
        self._forge_path = WORKSPACE / "FORGE.md"
        self._tasks_path = WORKSPACE / "current_tasks.json"

    def get_agent_registry(self) -> list[dict]:
        """Get sanitized agent registry for Discord display."""
        agents = []
        for name, info in AGENT_REGISTRY.items():
            agents.append({
                "name": name,
                "role": info["role"],
                "emoji": info["emoji"],
                "gpu": info["gpu"],
                "model": info["model"],
                "description": info["description"],
                "patterns": info["patterns"],
            })
        return agents

    def get_agent_info(self, agent_name: str) -> Optional[dict]:
        """Get detailed info for a specific agent."""
        name = agent_name.upper().strip()
        if name in AGENT_REGISTRY:
            info = AGENT_REGISTRY[name].copy()
            info["name"] = name
            return info
        return None

    def classify_task(self, description: str) -> dict:
        """Classify a task description and route to the appropriate agent.

        Returns:
            dict with 'agent', 'confidence', 'reason' keys
        """
        desc_lower = description.lower()

        best_agent = None
        best_score = 0
        best_patterns = []

        for name, info in AGENT_REGISTRY.items():
            score = 0
            matched = []
            for pattern in info["patterns"]:
                if pattern in desc_lower:
                    score += 1
                    matched.append(pattern)

            if score > best_score:
                best_score = score
                best_agent = name
                best_patterns = matched

        if not best_agent:
            # Default to COPILOT for unclassified tasks
            best_agent = "COPILOT"
            best_patterns = ["unclassified"]
            best_score = 0

        confidence = min(1.0, best_score / 2.0)  # Normalize to 0-1

        return {
            "agent": best_agent,
            "confidence": confidence,
            "matched_patterns": best_patterns,
            "emoji": AGENT_REGISTRY[best_agent]["emoji"],
            "role": AGENT_REGISTRY[best_agent]["role"],
            "reason": (
                f"Matched patterns: {', '.join(best_patterns)}"
                if best_patterns != ["unclassified"]
                else "No specific pattern matched — defaulting to COPILOT for orchestration"
            ),
        }

    def get_forge_entries(self, limit: int = 5) -> list[dict]:
        """Read recent FORGE.md entries for Discord display.

        Returns sanitized entries with no system internals.
        """
        entries = []

        if not self._forge_path.exists():
            return entries

        try:
            content = self._forge_path.read_text(encoding="utf-8")

            # Parse FORGE entries: ### [AGENT] TIMESTAMP | ACTION: description
            pattern = r"### \[(\w+)\] (\S+) \| (\w+): (.+)"
            matches = re.finditer(pattern, content)

            for match in matches:
                agent = match.group(1)
                timestamp = match.group(2)
                action = match.group(3)
                description = match.group(4)

                # Sanitize — remove any system paths or IPs
                safe_desc = self._sanitize_forge_entry(description)

                entries.append({
                    "agent": agent,
                    "timestamp": timestamp,
                    "action": action,
                    "description": safe_desc,
                    "emoji": AGENT_REGISTRY.get(agent, {}).get("emoji", "🔹"),
                })

            # Return most recent entries
            return entries[-limit:]

        except Exception as e:
            logger.error(f"Error reading FORGE.md: {e}")
            return []

    def _sanitize_forge_entry(self, text: str) -> str:
        """Remove system internals from FORGE entries."""
        # Remove file paths
        text = re.sub(r'[A-Z]:\\[\w\\/.]+', '[path]', text)
        text = re.sub(r'/home/\w+/[\w/.]+', '[path]', text)

        # Remove IPs and ports
        text = re.sub(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(:\d+)?', '[internal]', text)

        # Remove tokens/hashes
        text = re.sub(r'[a-f0-9]{32,}', '[hash]', text)

        return text

    def get_current_tasks_summary(self) -> dict:
        """Get sanitized task queue summary for Discord display."""
        if not self._tasks_path.exists():
            return {"total": 0, "pending": 0, "in_progress": 0, "completed": 0, "tasks": []}

        try:
            data = json.loads(self._tasks_path.read_text(encoding="utf-8"))
            tasks = data.get("tasks", [])

            summary = {
                "total": len(tasks),
                "pending": sum(1 for t in tasks if t.get("status") == "pending"),
                "in_progress": sum(1 for t in tasks if t.get("status") == "in_progress"),
                "completed": sum(1 for t in tasks if t.get("status") == "completed"),
                "tasks": [],
            }

            # Include recent tasks (sanitized)
            for task in tasks[-10:]:
                summary["tasks"].append({
                    "id": task.get("id", "?"),
                    "title": task.get("title", task.get("description", "Untitled"))[:80],
                    "status": task.get("status", "unknown"),
                    "agent": task.get("agent", task.get("assigned_agent", "unassigned")),
                    "priority": task.get("priority", "normal"),
                })

            return summary

        except Exception as e:
            logger.error(f"Error reading tasks: {e}")
            return {"total": 0, "pending": 0, "in_progress": 0, "completed": 0, "tasks": []}

    def get_team_status(self) -> dict:
        """Get collaborative team status (all agents + FORGE activity)."""
        forge_entries = self.get_forge_entries(limit=3)
        tasks = self.get_current_tasks_summary()

        # Determine which agents have recent FORGE activity
        active_agents = set()
        for entry in forge_entries:
            active_agents.add(entry["agent"])

        return {
            "total_agents": len(AGENT_REGISTRY),
            "active_agents": list(active_agents),
            "recent_forge_entries": len(forge_entries),
            "task_queue": {
                "pending": tasks["pending"],
                "in_progress": tasks["in_progress"],
                "completed": tasks["completed"],
            },
            "latest_activity": forge_entries[-1] if forge_entries else None,
        }


# ── Singleton ─────────────────────────────────────────────────────────

_agent_bridge: Optional[AgentBridge] = None


def get_agent_bridge(security_gate=None) -> AgentBridge:
    """Get or create the agent bridge singleton."""
    global _agent_bridge
    if _agent_bridge is None:
        _agent_bridge = AgentBridge(security_gate)
    return _agent_bridge
