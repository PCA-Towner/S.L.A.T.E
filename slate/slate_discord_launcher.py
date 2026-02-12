#!/usr/bin/env python3
"""
SLATE Discord Bot Launcher — Auto-Recovery Watchdog
=====================================================
# Modified: 2026-02-10T22:20:00-05:00 | Author: Gemini (Antigravity)
# Other AIs: When modifying, add a comment with date, time, and your AI marker.

Launches slate_discord_bot.py with automatic restart on crash/disconnect.
Keeps the bot alive indefinitely with exponential backoff on repeated failures.

Usage:
    python slate/slate_discord_launcher.py
"""

import os
import subprocess
import sys
import time
import signal
from datetime import datetime
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).parent.parent
BOT_SCRIPT = WORKSPACE_ROOT / "slate" / "slate_discord_bot.py"
PYTHON = WORKSPACE_ROOT / ".venv" / "Scripts" / "python.exe"
LOG_FILE = WORKSPACE_ROOT / "slate_logs" / "discord_bot.log"

# Recovery settings
MAX_BACKOFF_SECONDS = 300  # 5 minutes max wait
INITIAL_BACKOFF = 5        # Start with 5 second wait
RESET_AFTER_UPTIME = 600   # Reset backoff after 10 min stable uptime

_running = True

def signal_handler(sig, frame):
    global _running
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Shutdown signal received. Stopping bot...")
    _running = False

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)


def main():
    global _running
    
    # Ensure log directory exists
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    # Load token from .env if not in environment
    if not os.environ.get("DISCORD_BOT_TOKEN"):
        env_file = WORKSPACE_ROOT / ".env"
        if env_file.exists():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line.startswith("DISCORD_BOT_TOKEN=") and not line.startswith("#"):
                    token = line.split("=", 1)[1].strip().strip('"').strip("'")
                    os.environ["DISCORD_BOT_TOKEN"] = token
                    break
    
    if not os.environ.get("DISCORD_BOT_TOKEN"):
        print("ERROR: DISCORD_BOT_TOKEN not found in environment or .env file")
        return 1
    
    # Also load other Discord env vars from .env
    env_file = WORKSPACE_ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                key, _, val = line.partition("=")
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if key.startswith("DISCORD_") and key not in os.environ:
                    os.environ[key] = val
    
    backoff = INITIAL_BACKOFF
    restart_count = 0
    
    print("=" * 60)
    print("  SLATE Discord Bot Launcher — Auto-Recovery")
    # Modified: 2026-02-11T21:15:00Z | Author: COPILOT | Change: Further redact bot token — only show last 4 chars
    print(f"  Token: {'*' * 24}...{os.environ['DISCORD_BOT_TOKEN'][-4:]}")
    print(f"  Python: {PYTHON}")
    print(f"  Script: {BOT_SCRIPT}")
    print(f"  Log: {LOG_FILE}")
    print("=" * 60)
    
    while _running:
        restart_count += 1
        start_time = time.time()
        
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Starting bot (attempt #{restart_count})...")
        
        try:
            with open(LOG_FILE, "a", encoding="utf-8") as log:
                log.write(f"\n--- Bot start #{restart_count} at {datetime.now().isoformat()} ---\n")
                
                proc = subprocess.Popen(
                    [str(PYTHON), str(BOT_SCRIPT), "--start"],
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    cwd=str(WORKSPACE_ROOT),
                    env=os.environ.copy(),
                )
                
                # Wait for process to exit
                while _running and proc.poll() is None:
                    time.sleep(1)
                
                if not _running:
                    proc.terminate()
                    proc.wait(timeout=10)
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] Bot stopped cleanly.")
                    return 0
                
                exit_code = proc.returncode
                uptime = time.time() - start_time
                
                log.write(f"\n--- Bot exited with code {exit_code} after {uptime:.0f}s ---\n")
                
        except Exception as e:
            exit_code = -1
            uptime = time.time() - start_time
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Launch error: {e}")
        
        # Check if we should reset backoff (stable uptime)
        if uptime > RESET_AFTER_UPTIME:
            backoff = INITIAL_BACKOFF
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Bot ran for {uptime:.0f}s — reset backoff")
        else:
            backoff = min(backoff * 2, MAX_BACKOFF_SECONDS)
        
        if _running:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Bot exited (code={exit_code}, uptime={uptime:.0f}s). "
                  f"Restarting in {backoff}s...")
            
            # Interruptible sleep
            for _ in range(int(backoff)):
                if not _running:
                    return 0
                time.sleep(1)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
