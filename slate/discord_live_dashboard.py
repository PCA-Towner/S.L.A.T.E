#!/usr/bin/env python3
"""
SLATE Discord Live Dashboard
================================

Spec-027 §2 — Live Status Message (Editable Embed)

Creates and maintains a single Discord message in #slate-status that gets
edited every 5 minutes with live system data:
  - GPU utilization (both cards)
  - Ollama model status
  - Running tasks from current_tasks.json
  - Docker container health
  - Dashboard API health
  - Last commit info
  - Uptime counter

The message is created once (with ?wait=true to get the message ID), then
continuously edited via PATCH requests. The message ID is persisted to disk
so restarts resume editing the same message.

Dependencies: aiohttp (already installed), no discord.py needed.
"""
# Modified: 2026-02-10T12:00:00Z | Author: COPILOT | Change: Create live dashboard module (spec-027 §2)

import logging
import asyncio
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

WORKSPACE_ROOT = Path(__file__).parent.parent

# Import from spec-027 webhook engine
try:
    from slate.discord_webhooks import (
        DiscordWebhookEngine, get_webhook_engine, DiscordEmbed,
        EMBED_COLORS, WebhookResult,
    )
except ImportError:
    print("[!] discord_webhooks.py not found. Run from workspace root.")
    sys.exit(1)

# ── Constants ──────────────────────────────────────────────────────────

STATUS_MESSAGE_FILE = WORKSPACE_ROOT / ".slate_identity" / "discord_status_message.json"
DEFAULT_UPDATE_INTERVAL = 300  # 5 minutes
DASHBOARD_URL = "http://127.0.0.1:8080"

# Status bar characters
BAR_FULL = "█"
BAR_EMPTY = "░"
BAR_LENGTH = 10


# ── Helpers ────────────────────────────────────────────────────────────

def _progress_bar(percent: float, length: int = BAR_LENGTH) -> str:
    """Create a text-based progress bar."""
    filled = int(percent / 100 * length)
    return BAR_FULL * filled + BAR_EMPTY * (length - filled)


def _format_uptime(start_time: float) -> str:
    """Format uptime from a start timestamp."""
    elapsed = time.time() - start_time
    days = int(elapsed // 86400)
    hours = int((elapsed % 86400) // 3600)
    mins = int((elapsed % 3600) // 60)
    if days:
        return f"{days}d {hours}h {mins}m"
    elif hours:
        return f"{hours}h {mins}m"
    return f"{mins}m"


# ── System Data Collectors ─────────────────────────────────────────────

def collect_gpu_data() -> List[Dict[str, Any]]:
    """Collect GPU utilization data via nvidia-smi."""
    try:
        result = subprocess.run(
            ["nvidia-smi",
             "--query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode != 0:
            return []

        gpus = []
        for line in result.stdout.strip().split("\n"):
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 6:
                gpus.append({
                    "index": int(parts[0]),
                    "name": parts[1],
                    "gpu_util": int(parts[2]) if parts[2].isdigit() else 0,
                    "mem_used": int(parts[3]) if parts[3].isdigit() else 0,
                    "mem_total": int(parts[4]) if parts[4].isdigit() else 0,
                    "temp": int(parts[5]) if parts[5].isdigit() else 0,
                })
        return gpus
    except Exception:
        return []


def collect_ollama_data() -> Dict[str, Any]:
    """Collect Ollama model status."""
    try:
        import urllib.request
        req = urllib.request.Request("http://127.0.0.1:11434/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = data.get("models", [])
            return {
                "online": True,
                "model_count": len(models),
                "models": [m.get("name", "unknown") for m in models[:8]],
            }
    except Exception:
        return {"online": False, "model_count": 0, "models": []}


def collect_task_data() -> Dict[str, Any]:
    """Collect task data from current_tasks.json."""
    tasks_file = WORKSPACE_ROOT / "current_tasks.json"
    try:
        data = json.loads(tasks_file.read_text(encoding="utf-8"))
        tasks = data if isinstance(data, list) else data.get("tasks", [])
        pending = sum(1 for t in tasks if t.get("status") == "pending")
        in_progress = sum(1 for t in tasks if t.get("status") == "in_progress")
        completed = sum(1 for t in tasks if t.get("status") == "completed")
        return {
            "total": len(tasks),
            "pending": pending,
            "in_progress": in_progress,
            "completed": completed,
        }
    except Exception:
        return {"total": 0, "pending": 0, "in_progress": 0, "completed": 0}


def collect_docker_data() -> Dict[str, Any]:
    """Collect Docker container health."""
    try:
        result = subprocess.run(
            ["docker", "ps", "--format", "{{.Names}}\t{{.Status}}\t{{.State}}"],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode != 0:
            return {"available": False, "containers": []}

        containers = []
        for line in result.stdout.strip().split("\n"):
            if not line.strip():
                continue
            parts = line.split("\t")
            if len(parts) >= 3:
                containers.append({
                    "name": parts[0],
                    "status": parts[1],
                    "state": parts[2],
                })
        return {"available": True, "containers": containers}
    except Exception:
        return {"available": False, "containers": []}


def collect_dashboard_health() -> Dict[str, Any]:
    """Check dashboard API health."""
    try:
        import urllib.request
        req = urllib.request.Request(f"{DASHBOARD_URL}/health", method="GET")
        with urllib.request.urlopen(req, timeout=5) as resp:
            return {"online": True, "status_code": resp.status}
    except Exception:
        return {"online": False, "status_code": 0}


def collect_last_commit() -> Dict[str, str]:
    """Get last git commit info."""
    try:
        result = subprocess.run(
            ["git", "log", "-1", "--format=%h|%s|%cr|%an"],
            capture_output=True, text=True, timeout=10,
            cwd=str(WORKSPACE_ROOT),
        )
        if result.returncode == 0 and result.stdout.strip():
            parts = result.stdout.strip().split("|", 3)
            if len(parts) >= 4:
                return {
                    "sha": parts[0],
                    "message": parts[1][:60],
                    "relative_time": parts[2],
                    "author": parts[3],
                }
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return {"sha": "unknown", "message": "", "relative_time": "", "author": ""}


def collect_k8s_data() -> Dict[str, Any]:
    """Collect Kubernetes deployment health."""
    try:
        result = subprocess.run(
            ["kubectl", "get", "deployments", "-n", "slate",
             "-o", "jsonpath={range .items[*]}{.metadata.name},{.status.readyReplicas}/{.status.replicas} {end}"],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode != 0:
            return {"available": False, "deployments": []}

        deployments = []
        for item in result.stdout.strip().split():
            if "," in item:
                name, ratio = item.split(",", 1)
                deployments.append({"name": name, "status": ratio})
        return {"available": True, "deployments": deployments}
    except Exception:
        return {"available": False, "deployments": []}


# ── Status Embed Builder ──────────────────────────────────────────────

def build_status_embed(start_time: float) -> DiscordEmbed:
    """
    Build the live status embed with all system data.

    This is the single editable message in #slate-status.
    """
    # Collect all system data
    gpus = collect_gpu_data()
    ollama = collect_ollama_data()
    tasks = collect_task_data()
    docker = collect_docker_data()
    dashboard = collect_dashboard_health()
    commit = collect_last_commit()
    k8s = collect_k8s_data()

    # Determine overall health color
    issues = 0
    if not ollama["online"]:
        issues += 1
    if not dashboard["online"]:
        issues += 1
    if not gpus:
        issues += 1

    if issues == 0:
        color = EMBED_COLORS["success"]
        status_icon = "🟢"
        status_text = "All Systems Operational"
    elif issues == 1:
        color = EMBED_COLORS["warning"]
        status_icon = "🟡"
        status_text = "Degraded Performance"
    else:
        color = EMBED_COLORS["error"]
        status_icon = "🔴"
        status_text = "Multiple Issues Detected"

    embed = DiscordEmbed(
        title=f"{status_icon} SLATE System Dashboard",
        description=f"**{status_text}**\nUptime: `{_format_uptime(start_time)}`",
        color=color,
    )

    # GPU Section
    if gpus:
        gpu_lines = []
        for gpu in gpus:
            util_bar = _progress_bar(gpu["gpu_util"])
            gpu_lines.append(
                f"**GPU {gpu['index']}** `{util_bar}` {gpu['gpu_util']}% | "
                f"VRAM: {gpu['mem_used']}/{gpu['mem_total']} MB | {gpu['temp']}°C"
            )
        embed.add_field("🖥️ GPU", "\n".join(gpu_lines), inline=False)
    else:
        embed.add_field("🖥️ GPU", "❌ Not available", inline=False)

    # Ollama Section
    if ollama["online"]:
        model_list = ", ".join(ollama["models"][:5])
        if len(ollama["models"]) > 5:
            model_list += f" (+{len(ollama['models']) - 5} more)"
        embed.add_field("🤖 Ollama", f"✅ Online — {ollama['model_count']} models\n`{model_list}`", inline=False)
    else:
        embed.add_field("🤖 Ollama", "❌ Offline", inline=True)

    # Tasks Section
    task_line = (
        f"📋 {tasks['pending']} pending | ⏳ {tasks['in_progress']} active | "
        f"✅ {tasks['completed']} done | Total: {tasks['total']}"
    )
    embed.add_field("📊 Tasks", task_line, inline=False)

    # K8s Section
    if k8s["available"] and k8s["deployments"]:
        ready = sum(1 for d in k8s["deployments"] if d["status"].startswith(d["status"].split("/")[-1]))
        total = len(k8s["deployments"])
        k8s_icon = "✅" if ready == total else "⚠️"
        embed.add_field("☸️ Kubernetes", f"{k8s_icon} {total} deployments", inline=True)

    # Docker Section
    if docker["available"] and docker["containers"]:
        running = sum(1 for c in docker["containers"] if c["state"] == "running")
        total = len(docker["containers"])
        docker_icon = "✅" if running == total else "⚠️"
        embed.add_field("🐳 Docker", f"{docker_icon} {running}/{total} running", inline=True)

    # Dashboard Section
    dash_icon = "✅" if dashboard["online"] else "❌"
    embed.add_field("📡 Dashboard", f"{dash_icon} {'Online' if dashboard['online'] else 'Offline'}", inline=True)

    # Last Commit
    if commit["sha"] != "unknown":
        embed.add_field(
            "📝 Last Commit",
            f"`{commit['sha']}` {commit['message']}\n"
            f"by {commit['author']} — {commit['relative_time']}",
            inline=False,
        )

    embed.footer = f"SLATE v3.0.0 • Updated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"
    return embed


# ── Message Persistence ───────────────────────────────────────────────

def load_status_message_id() -> Optional[str]:
    """Load persisted status message ID."""
    try:
        if STATUS_MESSAGE_FILE.exists():
            raw: dict = json.loads(STATUS_MESSAGE_FILE.read_text(encoding="utf-8"))
            msg_id: str | None = raw.get("message_id")
            return msg_id
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return None


def save_status_message_id(message_id: str):
    """Save status message ID for resuming after restart."""
    STATUS_MESSAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATUS_MESSAGE_FILE.write_text(
        json.dumps({
            "message_id": message_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "channel": "status",
        }, indent=2),
        encoding="utf-8",
    )


# ── Live Dashboard Controller ─────────────────────────────────────────

class LiveDashboard:
    """
    Spec-027 §2 — Live Status Message controller.

    Manages the persistent status message in #slate-status.
    Creates the message on first run, then edits it on subsequent updates.
    """

    def __init__(self, engine: Optional[DiscordWebhookEngine] = None):
        self.engine = engine or get_webhook_engine()
        self.message_id = load_status_message_id()
        self.start_time = time.time()
        self.update_count = 0
        self._running = False

    @property
    def has_message(self) -> bool:
        return bool(self.message_id)

    def create_or_update(self) -> WebhookResult:
        """
        Create the status message (first time) or edit it (subsequent).

        Returns the result of the webhook operation.
        """
        embed = build_status_embed(self.start_time)

        if self.message_id:
            # Edit existing message
            result = self.engine.edit_message("status", self.message_id, embed)
            if result.success:
                self.update_count += 1
                return result
            # If edit fails (message deleted?), create new
            self.message_id = None

        # Create new message with ?wait=true to get message ID
        result = self.engine.send("status", embed, wait=True)
        if result.success and result.message_id:
            self.message_id = result.message_id
            save_status_message_id(self.message_id)
            self.update_count += 1
        return result

    async def async_create_or_update(self) -> WebhookResult:
        """Async version of create_or_update."""
        embed = build_status_embed(self.start_time)

        if self.message_id:
            result = await self.engine.async_edit_message("status", self.message_id, embed)
            if result.success:
                self.update_count += 1
                return result
            self.message_id = None

        result = await self.engine.async_send("status", embed, wait=True)
        if result.success and result.message_id:
            self.message_id = result.message_id
            save_status_message_id(self.message_id)
            self.update_count += 1
        return result

    async def run_loop(self, interval: int = DEFAULT_UPDATE_INTERVAL):
        """
        Run the live dashboard update loop.

        Updates the status message every `interval` seconds.
        """
        self._running = True
        print(f"[LiveDashboard] Starting update loop (interval: {interval}s)")

        while self._running:
            try:
                result = await self.async_create_or_update()
                if result.success:
                    action = "edited" if self.update_count > 1 else "created"
                    print(f"[LiveDashboard] Status message {action} "
                          f"(update #{self.update_count}, msg_id: {self.message_id})")
                else:
                    print(f"[LiveDashboard] Update failed: {result.error}")
            except Exception as e:
                print(f"[LiveDashboard] Error: {e}")

            await asyncio.sleep(interval)

    def stop(self):
        """Stop the update loop."""
        self._running = False

    def get_status(self) -> Dict[str, Any]:
        """Get live dashboard status."""
        return {
            "message_id": self.message_id,
            "update_count": self.update_count,
            "running": self._running,
            "start_time": datetime.fromtimestamp(self.start_time, tz=timezone.utc).isoformat(),
            "uptime": _format_uptime(self.start_time),
            "engine_enabled": self.engine.enabled,
            "status_channel_configured": "status" in self.engine.configured_channels,
        }

    def print_status(self):
        """Print live dashboard status."""
        status = self.get_status()
        print()
        print("=" * 60)
        print("  SLATE Live Dashboard (Spec-027)")
        print("=" * 60)
        print()
        print(f"  Status Channel: {'✅ Configured' if status['status_channel_configured'] else '❌ Not configured'}")
        print(f"  Message ID:     {status['message_id'] or 'None (will create on first update)'}")
        print(f"  Updates:        {status['update_count']}")
        print(f"  Running:        {'Yes' if status['running'] else 'No'}")
        print(f"  Uptime:         {status['uptime']}")
        print()
        print("=" * 60)
        print()


# ── Module Singleton ───────────────────────────────────────────────────

_dashboard: Optional[LiveDashboard] = None


def get_live_dashboard() -> LiveDashboard:
    """Get or create the live dashboard singleton."""
    global _dashboard
    if _dashboard is None:
        _dashboard = LiveDashboard()
    return _dashboard


# ── CLI ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="SLATE Discord Live Dashboard (Spec-027)")
    parser.add_argument("--status", action="store_true", help="Show live dashboard status")
    parser.add_argument("--update", action="store_true", help="Send one status update")
    parser.add_argument("--run", action="store_true", help="Run the live update loop")
    parser.add_argument("--interval", type=int, default=DEFAULT_UPDATE_INTERVAL,
                        help=f"Update interval in seconds (default: {DEFAULT_UPDATE_INTERVAL})")
    parser.add_argument("--reset", action="store_true", help="Reset message ID (create new on next update)")
    parser.add_argument("--preview", action="store_true", help="Preview the status embed as JSON")
    parser.add_argument("--json", action="store_true", help="Output as JSON")

    args = parser.parse_args()
    dashboard = get_live_dashboard()

    if args.reset:
        if STATUS_MESSAGE_FILE.exists():
            STATUS_MESSAGE_FILE.unlink()
        dashboard.message_id = None
        print("✅ Status message ID reset. A new message will be created on next update.")

    elif args.preview:
        embed = build_status_embed(time.time() - 3600)  # Simulate 1h uptime
        print(json.dumps(embed.to_dict(), indent=2))

    elif args.update:
        result = dashboard.create_or_update()
        if result.success:
            print(f"✅ Status message updated (msg_id: {dashboard.message_id})")
        else:
            print(f"❌ Update failed: {result.error}")

    elif args.run:
        print(f"Starting SLATE Live Dashboard (interval: {args.interval}s)")
        print("Press Ctrl+C to stop.")
        try:
            asyncio.run(dashboard.run_loop(interval=args.interval))
        except KeyboardInterrupt:
            dashboard.stop()
            print("\nLive dashboard stopped.")

    elif args.json:
        print(json.dumps(dashboard.get_status(), indent=2))

    else:
        dashboard.print_status()
