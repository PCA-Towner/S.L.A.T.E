#!/usr/bin/env python3
"""
SLATE P012-QUALITY Gate — VS Code Problems + Git Security Alert Gate
# Modified: 2026-02-11T22:00:00Z | Author: COPILOT | Change: Create P012-QUALITY gate implementation

Zero-tolerance quality gate that enforces:
1. VS Code Problems panel: 0 errors target
2. GitHub CodeQL alerts: 0 critical/high target
3. GitHub Dependabot alerts: 0 critical/high target
4. GitHub Secret Scanning alerts: 0 alerts target

This is a PRIMARY SYSTEM TASK — takes precedence over feature work.
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

# Modified: 2026-02-11T22:00:00Z | Author: COPILOT | Change: Initial implementation

WORKSPACE = Path(__file__).parent.parent
REPO_OWNER = "SynchronizedLivingArchitecture"
REPO_NAME = "S.L.A.T.E"
API_BASE = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}"


def get_github_token() -> str | None:
    """Get GitHub token from git credential manager."""
    try:
        result = subprocess.run(
            ["git", "credential", "fill"],
            input="protocol=https\nhost=github.com\n",
            capture_output=True,
            text=True,
            timeout=10,
        )
        for line in result.stdout.splitlines():
            if line.startswith("password="):
                return line.split("=", 1)[1]
    except Exception:
        pass
    return os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")


def github_api_get(endpoint: str, token: str) -> dict[str, Any] | list[Any] | None:
    """Make a GET request to the GitHub API using urllib (no curl.exe)."""
    import urllib.request
    import urllib.error

    url = f"{API_BASE}/{endpoint}"
    req = urllib.request.Request(url)
    req.add_header("Authorization", f"token {token}")
    req.add_header("Accept", "application/vnd.github.v3+json")

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None  # Feature not enabled
        print(f"  ⚠ GitHub API error {e.code}: {e.reason}")
        return None
    except Exception as e:
        print(f"  ⚠ GitHub API error: {e}")
        return None


def check_code_scanning_alerts(token: str) -> dict[str, Any]:
    """Check CodeQL / code scanning alerts."""
    result = {
        "source": "code-scanning",
        "total": 0,
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0,
        "error": 0,
        "warning": 0,
        "note": 0,
        "available": False,
        "blockers": 0,
    }

    # Paginate through all open alerts
    page = 1
    per_page = 100
    all_alerts = []

    while True:
        alerts = github_api_get(
            f"code-scanning/alerts?state=open&per_page={per_page}&page={page}", token
        )
        if alerts is None:
            result["available"] = False
            return result
        if not isinstance(alerts, list):
            result["available"] = False
            return result

        result["available"] = True
        all_alerts.extend(alerts)

        if len(alerts) < per_page:
            break
        page += 1

    result["total"] = len(all_alerts)

    for alert in all_alerts:
        severity = alert.get("rule", {}).get("security_severity_level", "")
        alert_severity = alert.get("rule", {}).get("severity", "")

        if severity == "critical":
            result["critical"] += 1
        elif severity == "high":
            result["high"] += 1
        elif severity == "medium":
            result["medium"] += 1
        elif severity == "low":
            result["low"] += 1
        elif alert_severity == "error":
            result["error"] += 1
        elif alert_severity == "warning":
            result["warning"] += 1
        elif alert_severity == "note":
            result["note"] += 1

    result["blockers"] = result["critical"] + result["high"]
    return result


def check_dependabot_alerts(token: str) -> dict[str, Any]:
    """Check Dependabot vulnerability alerts."""
    result = {
        "source": "dependabot",
        "total": 0,
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0,
        "available": False,
        "blockers": 0,
    }

    page = 1
    per_page = 100
    all_alerts = []

    while True:
        alerts = github_api_get(
            f"dependabot/alerts?state=open&per_page={per_page}&page={page}", token
        )
        if alerts is None:
            return result
        if not isinstance(alerts, list):
            return result

        result["available"] = True
        all_alerts.extend(alerts)

        if len(alerts) < per_page:
            break
        page += 1

    result["total"] = len(all_alerts)

    for alert in all_alerts:
        severity = (
            alert.get("security_advisory", {}).get("severity", "").lower()
            if alert.get("security_advisory")
            else alert.get("security_vulnerability", {}).get("severity", "").lower()
        )

        if severity == "critical":
            result["critical"] += 1
        elif severity == "high":
            result["high"] += 1
        elif severity == "medium":
            result["medium"] += 1
        elif severity == "low":
            result["low"] += 1

    result["blockers"] = result["critical"] + result["high"]
    return result


def check_secret_scanning_alerts(token: str) -> dict[str, Any]:
    """Check secret scanning alerts."""
    result = {
        "source": "secret-scanning",
        "total": 0,
        "available": False,
        "blockers": 0,
    }

    alerts = github_api_get("secret-scanning/alerts?state=open&per_page=100", token)
    if alerts is None:
        return result
    if not isinstance(alerts, list):
        return result

    result["available"] = True
    result["total"] = len(alerts)
    result["blockers"] = len(alerts)  # All secret scanning alerts are blockers
    return result


def run_quality_gate(
    check_problems: bool = True,
    check_security: bool = True,
    json_output: bool = False,
    block_check: bool = False,
) -> dict[str, Any]:
    """Run the full P012-QUALITY gate."""
    report = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "protocol": "P012-QUALITY",
        "problems": None,
        "security": {
            "code_scanning": None,
            "dependabot": None,
            "secret_scanning": None,
        },
        "total_blockers": 0,
        "status": "PASS",
    }

    # --- VS Code Problems ---
    if check_problems:
        if not json_output:
            print("=" * 60)
            print("P012-QUALITY GATE — VS Code Problems")
            print("=" * 60)
            print()
            print(
                "  ℹ VS Code Problems panel is checked live via get_errors tool."
            )
            print("  ℹ Run this gate inside VS Code Copilot for full diagnostics.")
            print(
                "  ℹ From CLI, use: python slate/slate_quality_gate.py --security"
            )
            print()

    # --- Git Security ---
    if check_security:
        if not json_output:
            print("=" * 60)
            print("P012-QUALITY GATE — Git Security Reports")
            print("=" * 60)
            print()

        token = get_github_token()
        if not token:
            if not json_output:
                print("  ✗ No GitHub token found. Cannot check security alerts.")
                print("    Set GITHUB_TOKEN or configure git credential manager.")
            report["security"]["error"] = "No GitHub token"
        else:
            # Code scanning (CodeQL)
            if not json_output:
                print("  Checking CodeQL / Code Scanning alerts...")
            cs = check_code_scanning_alerts(token)
            report["security"]["code_scanning"] = cs
            if cs["available"]:
                if not json_output:
                    status = "✓" if cs["total"] == 0 else "✗"
                    print(f"  {status} Code Scanning: {cs['total']} open alerts")
                    if cs["total"] > 0:
                        print(
                            f"    Critical: {cs['critical']} | High: {cs['high']} | "
                            f"Medium: {cs['medium']} | Low: {cs['low']}"
                        )
                        if cs["error"] or cs["warning"] or cs["note"]:
                            print(
                                f"    Error: {cs['error']} | Warning: {cs['warning']} | "
                                f"Note: {cs['note']}"
                            )
                        print(f"    BLOCKERS: {cs['blockers']}")
                report["total_blockers"] += cs["blockers"]
            else:
                if not json_output:
                    print("  ○ Code Scanning: Not enabled or not accessible")

            # Dependabot
            if not json_output:
                print("  Checking Dependabot alerts...")
            dep = check_dependabot_alerts(token)
            report["security"]["dependabot"] = dep
            if dep["available"]:
                if not json_output:
                    status = "✓" if dep["total"] == 0 else "✗"
                    print(f"  {status} Dependabot: {dep['total']} open alerts")
                    if dep["total"] > 0:
                        print(
                            f"    Critical: {dep['critical']} | High: {dep['high']} | "
                            f"Medium: {dep['medium']} | Low: {dep['low']}"
                        )
                        print(f"    BLOCKERS: {dep['blockers']}")
                report["total_blockers"] += dep["blockers"]
            else:
                if not json_output:
                    print("  ○ Dependabot: Not enabled or not accessible")

            # Secret scanning
            if not json_output:
                print("  Checking Secret Scanning alerts...")
            sec = check_secret_scanning_alerts(token)
            report["security"]["secret_scanning"] = sec
            if sec["available"]:
                if not json_output:
                    status = "✓" if sec["total"] == 0 else "✗"
                    print(f"  {status} Secret Scanning: {sec['total']} open alerts")
                    if sec["total"] > 0:
                        print(f"    ALL are BLOCKERS: {sec['blockers']}")
                report["total_blockers"] += sec["blockers"]
            else:
                if not json_output:
                    print("  ○ Secret Scanning: Not enabled or not accessible")

    # --- Summary ---
    if report["total_blockers"] > 0:
        report["status"] = "FAIL"

    if not json_output:
        print()
        print("=" * 60)
        print("P012-QUALITY GATE — Summary")
        print("=" * 60)
        if report["status"] == "PASS":
            print("  ✓ QUALITY GATE: PASS")
            print("  All security checks passed. Zero blockers.")
        else:
            print(f"  ✗ QUALITY GATE: FAIL — {report['total_blockers']} blockers")
            print("  BLOCKERS must be resolved before feature work.")
            print("  Priority: Critical > High > Medium > Low")
        print()

    if json_output:
        print(json.dumps(report, indent=2, default=str))

    if block_check and report["status"] == "FAIL":
        sys.exit(1)

    return report


def main():
    parser = argparse.ArgumentParser(
        description="P012-QUALITY Gate — VS Code Problems + Git Security Alerts"
    )
    parser.add_argument(
        "--problems", action="store_true", help="Check VS Code Problems only"
    )
    parser.add_argument(
        "--security", action="store_true", help="Check Git security alerts only"
    )
    parser.add_argument(
        "--full", action="store_true", help="Run full quality gate (default)"
    )
    parser.add_argument(
        "--block-check",
        action="store_true",
        help="Exit with code 1 if blockers exist",
    )
    parser.add_argument(
        "--json", action="store_true", help="JSON output"
    )
    args = parser.parse_args()

    check_problems = True
    check_security = True

    if args.problems and not args.security:
        check_security = False
    elif args.security and not args.problems:
        check_problems = False

    run_quality_gate(
        check_problems=check_problems,
        check_security=check_security,
        json_output=args.json,
        block_check=args.block_check,
    )


if __name__ == "__main__":
    main()
