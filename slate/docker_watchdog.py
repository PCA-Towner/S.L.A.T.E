#!/usr/bin/env python3
# Modified: 2026-02-11T22:00:00Z | Author: COPILOT | Change: Create Docker watchdog for self-healing container stability
"""
SLATE Docker Watchdog — Self-Healing Container Monitor

Ensures Docker Desktop is running and SLATE containers stay up.
Designed to run as a scheduled task or background process.

Usage:
    python slate/docker_watchdog.py --check       # One-shot health check
    python slate/docker_watchdog.py --start        # Start watchdog loop (every 60s)
    python slate/docker_watchdog.py --ensure-up    # Ensure Docker Desktop + containers are running
    python slate/docker_watchdog.py --install-task  # Install as Windows Scheduled Task (auto-start on boot)
    python slate/docker_watchdog.py --json          # JSON output for one-shot check
"""

import argparse
import json
import logging
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

# ─── Constants ────────────────────────────────────────────────────────────────

WORKSPACE = Path(os.environ.get('SLATE_WORKSPACE', Path(__file__).resolve().parent.parent))
LOG_DIR = WORKSPACE / 'slate_logs'
LOG_DIR.mkdir(exist_ok=True)

# Modified: 2026-02-13T22:00:00Z | Author: COPILOT | Change: Accept -dev suffix container names for dev compose

DOCKER_DESKTOP_PATH = r"C:\Program Files\Docker\Docker\Docker Desktop.exe"
DOCKER_CLI = "docker"
COMPOSE_FILE = WORKSPACE / "docker-compose.yml"

# Core containers that MUST be running (matches prod OR dev names)
REQUIRED_CONTAINERS = ["slate", "ollama", "chromadb"]
REQUIRED_CONTAINER_ALIASES = {
    "slate": ["slate", "slate-dev"],
    "ollama": ["ollama"],
    "chromadb": ["chromadb", "chromadb-dev"],
}
# Optional containers — restart if they were previously running
OPTIONAL_CONTAINERS = [
    "slate-behavioral-loop", "slate-discord-bot", "slate-discord-bot-dev",
    "aurora-grafana", "aurora-grafana-dev",
]

WATCHDOG_STATE_FILE = WORKSPACE / ".slate_docker_watchdog.json"
HEARTBEAT_INTERVAL = 60  # seconds

logger = logging.getLogger("slate.docker_watchdog")


# ─── Docker Desktop Management ───────────────────────────────────────────────

def is_docker_running() -> bool:
    """Check if Docker daemon is responsive."""
    try:
        result = subprocess.run(
            [DOCKER_CLI, "info", "--format", "{{.ServerVersion}}"],
            capture_output=True, text=True, timeout=10,
            encoding='utf-8',
        )
        return result.returncode == 0 and result.stdout.strip() != ""
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return False


def start_docker_desktop() -> bool:
    """Start Docker Desktop if not running."""
    if is_docker_running():
        return True

    if not Path(DOCKER_DESKTOP_PATH).exists():
        logger.error("Docker Desktop not found at %s", DOCKER_DESKTOP_PATH)
        return False

    logger.info("Starting Docker Desktop...")
    try:
        subprocess.Popen(
            [DOCKER_DESKTOP_PATH],
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception as e:
        logger.error("Failed to start Docker Desktop: %s", e)
        return False

    # Wait for Docker daemon to become responsive (up to 120s)
    for i in range(24):
        time.sleep(5)
        if is_docker_running():
            logger.info("Docker Desktop ready after %ds", (i + 1) * 5)
            return True
        if i % 6 == 5:
            logger.info("Waiting for Docker Desktop... (%ds)", (i + 1) * 5)

    logger.error("Docker Desktop failed to start within 120s")
    return False


# ─── Container Management ────────────────────────────────────────────────────

def get_container_status() -> dict:
    """Get status of all SLATE containers."""
    try:
        result = subprocess.run(
            [DOCKER_CLI, "ps", "-a", "--filter", "name=slate",
             "--filter", "name=ollama", "--filter", "name=chromadb",
             "--filter", "name=aurora-grafana",
             "--format", "{{.Names}}|{{.Status}}|{{.State}}"],
            capture_output=True, text=True, timeout=15,
            encoding='utf-8',
        )
        if result.returncode != 0:
            return {}

        containers = {}
        for line in result.stdout.strip().splitlines():
            parts = line.split("|")
            if len(parts) >= 3:
                name = parts[0].strip()
                status_text = parts[1].strip()
                state = parts[2].strip()
                containers[name] = {
                    "status": status_text,
                    "state": state,
                    "healthy": "healthy" in status_text.lower(),
                    "running": state == "running",
                }
        return containers
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return {}


def restart_container(name: str) -> bool:
    """Restart a specific container."""
    try:
        logger.info("Restarting container: %s", name)
        result = subprocess.run(
            [DOCKER_CLI, "restart", name],
            capture_output=True, text=True, timeout=60,
            encoding='utf-8',
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def start_compose_stack() -> bool:
    """Start the full Docker Compose stack."""
    if not COMPOSE_FILE.exists():
        logger.error("docker-compose.yml not found at %s", COMPOSE_FILE)
        return False

    logger.info("Starting Docker Compose stack...")
    try:
        result = subprocess.run(
            [DOCKER_CLI, "compose", "-f", str(COMPOSE_FILE), "up", "-d"],
            capture_output=True, text=True, timeout=300,
            cwd=str(WORKSPACE),
            encoding='utf-8',
        )
        if result.returncode == 0:
            logger.info("Docker Compose stack started successfully")
            return True
        else:
            logger.error("Docker Compose failed: %s", result.stderr[:500])
            return False
    except subprocess.TimeoutExpired:
        logger.error("Docker Compose timed out after 300s")
        return False


# ─── Health Check Logic ──────────────────────────────────────────────────────

def check_health() -> dict:
    """Run a full health check and return status."""
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "docker_running": False,
        "containers": {},
        "issues": [],
        "actions_taken": [],
        "overall": "unknown",
    }

    # 1. Check Docker daemon
    report["docker_running"] = is_docker_running()
    if not report["docker_running"]:
        report["issues"].append("Docker daemon not running")
        report["overall"] = "critical"
        return report

    # 2. Get container status
    containers = get_container_status()
    report["containers"] = containers

    # 3. Check required containers (with alias support for dev/prod names)
    for logical_name in REQUIRED_CONTAINERS:
        aliases = REQUIRED_CONTAINER_ALIASES.get(logical_name, [logical_name])
        found = None
        for alias in aliases:
            if alias in containers:
                found = alias
                break
        if found is None:
            report["issues"].append(f"Required container '{logical_name}' does not exist")
        elif not containers[found]["running"]:
            report["issues"].append(
                f"Required container '{found}' is not running "
                f"(state: {containers[found]['state']})"
            )
        elif "unhealthy" in containers[found].get("status", "").lower():
            report["issues"].append(f"Required container '{found}' is unhealthy")

    # 4. Check optional containers
    for name in OPTIONAL_CONTAINERS:
        if name in containers and not containers[name]["running"]:
            report["issues"].append(f"Optional container '{name}' is stopped")

    # 5. Overall status
    if not report["issues"]:
        report["overall"] = "healthy"
    elif any("Required" in i for i in report["issues"]):
        report["overall"] = "degraded"
    else:
        report["overall"] = "warning"

    return report


def ensure_up() -> dict:
    """Ensure Docker Desktop and all containers are running. Self-heals."""
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "actions_taken": [],
        "issues": [],
        "overall": "unknown",
    }

    # 1. Ensure Docker Desktop is running
    if not is_docker_running():
        report["actions_taken"].append("Starting Docker Desktop")
        if not start_docker_desktop():
            report["issues"].append("Failed to start Docker Desktop")
            report["overall"] = "critical"
            return report
        report["actions_taken"].append("Docker Desktop started successfully")

    # 2. Check container status
    containers = get_container_status()

    # 3. If no containers exist at all, start the full stack
    required_exist = any(
        any(alias in containers for alias in REQUIRED_CONTAINER_ALIASES.get(name, [name]))
        for name in REQUIRED_CONTAINERS
    )
    if not required_exist:
        report["actions_taken"].append("No SLATE containers found — starting full Compose stack")
        if start_compose_stack():
            report["actions_taken"].append("Compose stack started")
            # Wait for containers to come up
            time.sleep(10)
            containers = get_container_status()
        else:
            report["issues"].append("Failed to start Compose stack")
            report["overall"] = "critical"
            return report

    # 4. Restart stopped required containers (alias-aware)
    for logical_name in REQUIRED_CONTAINERS:
        aliases = REQUIRED_CONTAINER_ALIASES.get(logical_name, [logical_name])
        found = None
        for alias in aliases:
            if alias in containers:
                found = alias
                break
        if found and not containers[found]["running"]:
            report["actions_taken"].append(f"Restarting stopped container: {found}")
            if restart_container(found):
                report["actions_taken"].append(f"Container {found} restarted")
            else:
                report["issues"].append(f"Failed to restart {found}")
        elif found is None:
            # Container doesn't exist — need full compose up
            report["actions_taken"].append(f"Container {logical_name} missing — running compose up")
            start_compose_stack()
            break

    # 5. Restart stopped optional containers (only if they previously existed)
    for name in OPTIONAL_CONTAINERS:
        if name in containers and not containers[name]["running"]:
            report["actions_taken"].append(f"Restarting optional container: {name}")
            restart_container(name)

    # 6. Handle unhealthy containers with restart
    time.sleep(5)
    containers = get_container_status()
    for logical_name in REQUIRED_CONTAINERS:
        aliases = REQUIRED_CONTAINER_ALIASES.get(logical_name, [logical_name])
        for alias in aliases:
            if alias in containers and "unhealthy" in containers[alias].get("status", "").lower():
                report["actions_taken"].append(f"Restarting unhealthy container: {alias}")
                restart_container(alias)

    # 7. Final status
    time.sleep(5)
    final_containers = get_container_status()
    all_required_running = all(
        any(
            alias in final_containers and final_containers[alias]["running"]
            for alias in REQUIRED_CONTAINER_ALIASES.get(name, [name])
        )
        for name in REQUIRED_CONTAINERS
    )

    if all_required_running:
        report["overall"] = "healthy"
    elif report["issues"]:
        report["overall"] = "degraded"
    else:
        report["overall"] = "recovering"

    report["containers"] = final_containers
    return report


# ─── Watchdog Loop ────────────────────────────────────────────────────────────

def watchdog_loop(interval: int = HEARTBEAT_INTERVAL):
    """Continuous watchdog loop — checks and heals every interval seconds."""
    logger.info("SLATE Docker Watchdog started (interval=%ds)", interval)

    consecutive_failures = 0
    max_failures = 5

    while True:
        try:
            health = check_health()

            if health["overall"] == "healthy":
                consecutive_failures = 0
                _write_heartbeat("healthy", health)
            elif health["overall"] in ("degraded", "critical"):
                consecutive_failures += 1
                logger.warning(
                    "Health check failed (%d/%d): %s",
                    consecutive_failures, max_failures, health["issues"]
                )

                if consecutive_failures <= max_failures:
                    # Attempt self-healing
                    heal_report = ensure_up()
                    logger.info("Self-heal actions: %s", heal_report["actions_taken"])
                    _write_heartbeat("healing", heal_report)
                else:
                    logger.error(
                        "Max consecutive failures (%d) reached — backing off for 5 minutes",
                        max_failures
                    )
                    _write_heartbeat("backoff", health)
                    time.sleep(300)  # 5 minute backoff
                    consecutive_failures = 0
            else:
                _write_heartbeat("warning", health)

        except Exception as e:
            logger.exception("Watchdog error: %s", e)
            _write_heartbeat("error", {"error": "Internal server error"})

        time.sleep(interval)


def _write_heartbeat(status: str, data: dict):
    """Write watchdog heartbeat to state file."""
    state = {
        "watchdog_status": status,
        "last_check": datetime.now(timezone.utc).isoformat(),
        "pid": os.getpid(),
        **data,
    }
    try:
        WATCHDOG_STATE_FILE.write_text(
            json.dumps(state, indent=2, default=str),
            encoding='utf-8'
        )
    except Exception:
        pass


# ─── Windows Scheduled Task ──────────────────────────────────────────────────

def install_scheduled_task():
    """Install Docker Watchdog as a Windows Scheduled Task that runs on login.
    Falls back to a Startup folder shortcut if the user lacks admin rights."""
    # Modified: 2026-02-12T22:00:00Z | Author: COPILOT | Change: Use PowerShell Register-ScheduledTask for current user, startup shortcut fallback
    if os.name != "nt":
        print("Scheduled tasks only supported on Windows")
        return False

    python_exe = str(WORKSPACE / ".venv" / "Scripts" / "pythonw.exe")
    script_path = str(WORKSPACE / "slate" / "docker_watchdog.py")
    task_name = "SLATE-DockerWatchdog"

    # Try 1: PowerShell Register-ScheduledTask (works without full admin)
    ps_cmd = (
        f'$action = New-ScheduledTaskAction '
        f'-Execute "{python_exe}" '
        f'-Argument "{script_path} --start" '
        f'-WorkingDirectory "{WORKSPACE}"; '
        f'$trigger = New-ScheduledTaskTrigger -AtLogOn; '
        f'$settings = New-ScheduledTaskSettingsSet '
        f'-AllowStartIfOnBatteries -DontStopIfGoingOnBatteries '
        f'-ExecutionTimeLimit ([TimeSpan]::Zero) '
        f'-RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 5); '
        f'Unregister-ScheduledTask -TaskName "{task_name}" -Confirm:$false '
        f'-ErrorAction SilentlyContinue; '
        f'Register-ScheduledTask -TaskName "{task_name}" '
        f'-Action $action -Trigger $trigger -Settings $settings '
        f'-Description "SLATE Docker Watchdog" '
        f'-Force'
    )

    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True, text=True, timeout=15,
            encoding='utf-8',
        )
        if result.returncode == 0:
            print(f"[OK] Scheduled task '{task_name}' installed")
            print("     Runs on login — continuously monitors Docker + containers")
            return True
        logger.warning("Scheduled task failed: %s", result.stderr[:300])
    except Exception as e:
        logger.warning("Scheduled task error: %s", e)

    # Try 2: Startup folder shortcut (.bat)
    try:
        startup_dir = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
        if startup_dir.exists():
            bat_path = startup_dir / "SLATE-DockerWatchdog.bat"
            bat_content = (
                f'@echo off\r\n'
                f'start /b "" "{python_exe}" "{script_path}" --start\r\n'
            )
            bat_path.write_text(bat_content, encoding='utf-8')
            print(f"[OK] Startup shortcut installed: {bat_path}")
            print("     Docker Watchdog will auto-start on login")
            return True
    except Exception as e:
        logger.warning("Startup shortcut error: %s", e)

    print("[X] Failed to install auto-start — run manually via 'SLATE: Docker Watchdog' task")
    return False


# ─── CLI ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="SLATE Docker Watchdog")
    parser.add_argument("--check", action="store_true", help="One-shot health check")
    parser.add_argument("--start", action="store_true", help="Start watchdog loop")
    parser.add_argument("--ensure-up", action="store_true", help="Ensure Docker + containers are running")
    parser.add_argument("--install-task", action="store_true", help="Install as Windows Scheduled Task")
    parser.add_argument("--json", action="store_true", help="JSON output")
    parser.add_argument("--interval", type=int, default=60, help="Check interval in seconds")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(LOG_DIR / "docker_watchdog.log", encoding='utf-8'),
        ],
    )

    if args.install_task:
        install_scheduled_task()
    elif args.ensure_up:
        report = ensure_up()
        if args.json:
            print(json.dumps(report, indent=2, default=str))
        else:
            print(f"\nSLATE Docker Watchdog — Ensure Up")
            print(f"{'=' * 50}")
            print(f"  Overall: {report['overall'].upper()}")
            if report["actions_taken"]:
                print(f"\n  Actions taken:")
                for action in report["actions_taken"]:
                    print(f"    - {action}")
            if report["issues"]:
                print(f"\n  Issues:")
                for issue in report["issues"]:
                    print(f"    [!] {issue}")
            if report.get("containers"):
                print(f"\n  Containers:")
                for name, info in report["containers"].items():
                    state_icon = "OK" if info["running"] else "X"
                    print(f"    [{state_icon}] {name}: {info['status']}")
            print()
    elif args.start:
        # First ensure everything is up, then enter watchdog loop
        print("SLATE Docker Watchdog — initializing...")
        ensure_up()
        watchdog_loop(interval=args.interval)
    else:
        # Default: one-shot check
        report = check_health()
        if args.json:
            print(json.dumps(report, indent=2, default=str))
        else:
            print(f"\nSLATE Docker Health Check")
            print(f"{'=' * 50}")
            print(f"  Docker:  {'Running' if report['docker_running'] else 'NOT RUNNING'}")
            print(f"  Overall: {report['overall'].upper()}")
            if report["issues"]:
                print(f"\n  Issues:")
                for issue in report["issues"]:
                    print(f"    [!] {issue}")
            if report["containers"]:
                print(f"\n  Containers:")
                for name, info in report["containers"].items():
                    state_icon = "OK" if info["running"] else "X"
                    health_tag = " (healthy)" if info.get("healthy") else ""
                    print(f"    [{state_icon}] {name}: {info['status']}{health_tag}")
            print()


if __name__ == "__main__":
    main()
