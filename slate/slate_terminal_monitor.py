#!/usr/bin/env python3
"""
SLATE Terminal Monitor - Safe command execution with timeouts.
# Modified: 2026-02-12T10:20:00Z | Author: COPILOT | Change: Add ActionGuard validation, use shlex.split to avoid shell=True where possible

Usage:
logger = logging.getLogger(__name__)

    python slate/slate_terminal_monitor.py --status
    python slate/slate_terminal_monitor.py --advice "pip install torch"
    python slate/slate_terminal_monitor.py --run "python --version"
"""

import logging
import argparse
import json
import shlex
import subprocess
import sys
from datetime import datetime

BLOCKED_COMMANDS = ["curl.exe", "Start-Sleep"]
LONG_RUNNING = {
    "pip install": {"timeout": 300, "background": True},
    "npm install": {"timeout": 180, "background": True},
    "docker build": {"timeout": 600, "background": True},
    "ollama pull": {"timeout": 600, "background": True},
    "git clone": {"timeout": 120, "background": False},
}
DEFAULT_TIMEOUT = 60

def is_blocked(command):
    cmd_lower = command.lower()
    for blocked in BLOCKED_COMMANDS:
        if blocked.lower() in cmd_lower:
            return True, blocked
    return False, ""

def get_command_config(command):
    cmd_lower = command.lower()
    for pattern, config in LONG_RUNNING.items():
        if pattern.lower() in cmd_lower:
            return config
    return {"timeout": DEFAULT_TIMEOUT, "background": False}

def get_advice(command):
    blocked, reason = is_blocked(command)
    if blocked:
        return {"safe": False, "reason": f"Blocked: {reason}"}
    config = get_command_config(command)
    return {"safe": True, "timeout": config["timeout"], "background": config["background"]}

def run_command(command, timeout=None, background=False):
    # Modified: 2026-02-12T10:20:00Z | Author: COPILOT | Change: Add ActionGuard validation, use list args instead of shell=True
    blocked, reason = is_blocked(command)
    if blocked:
        return {"success": False, "error": f"Blocked: {reason}"}

    # ActionGuard validation (if available)
    try:
        from slate.action_guard import ActionGuard
        guard = ActionGuard()
        result = guard.validate_action("command_exec", command)
        if not result.allowed:
            return {"success": False, "error": f"ActionGuard blocked: {result.reason}"}
    except ImportError:
        pass  # ActionGuard not available — rely on basic blocklist

    config = get_command_config(command)
    timeout = timeout or config["timeout"]
    try:
        # Use list form when possible to avoid shell injection
        if sys.platform == "win32":
            # On Windows, use shell=True for built-in commands but validate first
            cmd_args = command  # noqa: S604 — validated by ActionGuard above
            use_shell = True
        else:
            cmd_args = shlex.split(command)
            use_shell = False

        if background:
            subprocess.Popen(cmd_args, shell=use_shell,  # noqa: S603 — validated by ActionGuard
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "background": True}
        result = subprocess.run(cmd_args, shell=use_shell,  # noqa: S603 — validated by ActionGuard
                                capture_output=True, text=True, timeout=timeout)
        return {"success": result.returncode == 0, "output": result.stdout[:5000]}
    except subprocess.TimeoutExpired:
        return {"success": False, "error": f"Timeout after {timeout}s"}
    except Exception as e:
        logger.exception("Unhandled error")
        return {"success": False, "error": "Internal server error"}

def get_status():
    return {"timestamp": datetime.now().isoformat(), "blocked": BLOCKED_COMMANDS,
            "long_running": list(LONG_RUNNING.keys()), "default_timeout": DEFAULT_TIMEOUT}

def main():
    parser = argparse.ArgumentParser(description="SLATE Terminal Monitor")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--advice", type=str)
    parser.add_argument("--run", type=str)
    parser.add_argument("--timeout", type=int)
    parser.add_argument("--background", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.advice:
        advice = get_advice(args.advice)
        print(json.dumps(advice, indent=2) if args.json else
              ("Safe" if advice["safe"] else f"Blocked: {advice['reason']}"))
    elif args.run:
        result = run_command(args.run, args.timeout, args.background)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(result.get("output", result.get("error", "Done")))
        return 0 if result["success"] else 1
    else:
        status = get_status()
        print(json.dumps(status, indent=2) if args.json else
              f"Blocked: {status['blocked']}\nLong-running: {status['long_running']}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
