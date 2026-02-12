# CELL: slate_alignment [python]
# Modified: 2026-02-09T17:02:00-05:00 | Author: Gemini (Antigravity) | Change: v3.0.0-stable alignment metrics system
# AI Note: When modifying, add a comment with the current date, time, and a 'Gemini' marker.
"""
SLATE Alignment Metrics System
===============================
Modified: 2026-02-09T17:02:00-05:00 | Author: Gemini (Antigravity)

Tracks and enforces consistency between:
  1. Local source files (open source codebase)
  2. Docker image runtime (containerized deployment)
  3. GitHub stable release (canonical source of truth)

Provides:
  - Version alignment scanning across all files
  - Docker ↔ Source file hash comparison
  - Morph-distance configuration (user-controlled drift tolerance)
  - Alignment score (0.0–1.0) for mergence analysis

Usage:
    python slate/slate_alignment.py --scan          # Full alignment scan
    python slate/slate_alignment.py --score         # Quick alignment score
    python slate/slate_alignment.py --docker-diff   # Docker vs local diff
    python slate/slate_alignment.py --morph-config  # Show morph settings
    python slate/slate_alignment.py --set-morph <level>  # Set morph tolerance
"""

import logging
import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ── Constants ────────────────────────────────────────────────────────────────

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
ALIGNMENT_DIR = WORKSPACE_ROOT / ".slate_alignment"
ALIGNMENT_REPORT = ALIGNMENT_DIR / "alignment_report.json"
MORPH_CONFIG = WORKSPACE_ROOT / ".slate_config" / "morph_config.json"
VERSION = "3.0.0-stable"

# Files that define the "identity" of a SLATE release
# These are the critical files that must be version-aligned
IDENTITY_FILES = [
    "AGENTS.md",
    "pyproject.toml",
    "Dockerfile",
    "Dockerfile.cpu",
    "docker-compose.yml",
    "agents/slate_dashboard_server.py",
    "slate_web/dashboard_template.py",
    "slate_web/generated/dashboard-preview.html",
    "docs/pages/index.html",
    "docs/pages/status.html",
    "docs/pages/brand.html",
    "docs/pages/components.html",
    "docs/pages/tech-tree.html",
    "docs/pages/avatar.html",
    "docs/pages/404.html",
    "docs/pages/css/watchmaker.css",
    "docs/report/index.html",
    "plugins/slate-copilot/src/slateUnifiedDashboardView.ts",
]

# Docker-critical files — these must match between local and container
DOCKER_CRITICAL_FILES = [
    "agents/slate_dashboard_server.py",
    "slate_web/dashboard_template.py",
    "slate_web/design_system.py",
    "slate/slate_orchestrator.py",
    "slate/slate_status.py",
    "slate/slate_runtime.py",
    "AGENTS.md",
    "pyproject.toml",
]

# Version patterns to scan for
VERSION_PATTERNS = [
    (r"v3\.0\.0[-\u2011]stable", "current"),    # Target — v3.0.0-stable
    (r"v3\.0\.0(?![-\u2011])", "partial"),       # Partial — v3.0.0 without -stable
    (r"v2\.[0-9]+\.[0-9]+", "stale"),      # Stale — any v2.x.x
    (r"v4\.0(?:\.[0-9]+)?", "future"),     # Future — v4.0.x (roadmap, OK in context)
    (r"v1\.[0-9]+\.[0-9]+", "legacy"),     # Legacy — any v1.x.x
]

# Keywords that indicate a version is for a third-party dependency, not SLATE
# If a line contains a version match AND one of these keywords, it's excluded
DEPENDENCY_CONTEXT_KEYWORDS = [
    "Connected", "ChromaDB", "Schematic SDK", "Semantic Kernel", "AutoGen",
    "OpenAI", "Copilot SDK", "Protocol v", "torch", "pip install",
    "Ollama", "CUDA", "pytorch", "chromadb", "openai-agents",
    "pip", "npm", "package", "dependency",
]

# Morph distance levels
MORPH_LEVELS = {
    "locked": {
        "description": "Fully locked to stable release. No local modifications allowed.",
        "max_drift_files": 0,
        "auto_update": True,
        "allow_local_edits": False,
        "sync_on_pull": True,
    },
    "conservative": {
        "description": "Minimal drift. Only config and user preferences can differ.",
        "max_drift_files": 5,
        "auto_update": True,
        "allow_local_edits": True,
        "editable_paths": [".slate_config/", "templates/", "skills/"],
        "sync_on_pull": True,
    },
    "moderate": {
        "description": "Moderate drift. Source modifications tracked but allowed.",
        "max_drift_files": 25,
        "auto_update": False,
        "allow_local_edits": True,
        "sync_on_pull": False,
    },
    "experimental": {
        "description": "Full freedom. All modifications allowed, alignment tracked only.",
        "max_drift_files": -1,  # unlimited
        "auto_update": False,
        "allow_local_edits": True,
        "sync_on_pull": False,
    },
}


# ── Utility Functions ────────────────────────────────────────────────────────

def file_hash(filepath: Path) -> str:
    """SHA-256 hash of a file's contents (normalized line endings)."""
    try:
        content = filepath.read_text(encoding="utf-8", errors="replace")
        # Normalize line endings for cross-platform comparison
        content = content.replace("\r\n", "\n").replace("\r", "\n")
        return hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]
    except Exception:
        return "ERROR"


def _is_dependency_version(line: str, surrounding_lines: list[str] | None = None) -> bool:
    """Check if a version reference on this line is for a third-party dependency.
    
    Also checks surrounding lines (±2) since HTML tables often split
    the dependency name and version across different cells/lines.
    """
    check_lines = [line]
    if surrounding_lines:
        check_lines.extend(surrounding_lines)
    combined = " ".join(check_lines).lower()
    for keyword in DEPENDENCY_CONTEXT_KEYWORDS:
        if keyword.lower() in combined:
            return True
    return False


def scan_version_references(filepath: Path) -> list[dict[str, Any]]:
    """Scan a file for version references and classify them."""
    results = []
    try:
        content = filepath.read_text(encoding="utf-8", errors="replace")
        lines = content.split("\n")
        for i, line in enumerate(lines, 1):
            for pattern, classification in VERSION_PATTERNS:
                for match in re.finditer(pattern, line):
                    # Skip third-party dependency versions
                    if classification in ("stale", "legacy"):
                        # Get surrounding lines for context (±2)
                        surrounding = []
                        for offset in (-2, -1, 1, 2):
                            idx = (i - 1) + offset
                            if 0 <= idx < len(lines):
                                surrounding.append(lines[idx])
                        if _is_dependency_version(line, surrounding):
                            continue
                    results.append({
                        "file": str(filepath.relative_to(WORKSPACE_ROOT)),
                        "line": i,
                        "match": match.group(),
                        "classification": classification,
                        "context": line.strip()[:120],
                    })
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return results


def get_morph_config() -> dict[str, Any]:
    """Load or create default morph configuration."""
    if MORPH_CONFIG.exists():
        try:
            return json.loads(MORPH_CONFIG.read_text(encoding="utf-8"))
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    # Default: moderate
    default = {
        "level": "moderate",
        "version": VERSION,
        "created": datetime.now(timezone.utc).isoformat(),
        "modified": datetime.now(timezone.utc).isoformat(),
        **MORPH_LEVELS["moderate"],
    }
    MORPH_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    MORPH_CONFIG.write_text(json.dumps(default, indent=2), encoding="utf-8")
    return default


def set_morph_level(level: str) -> dict[str, Any]:
    """Set the morph-distance tolerance level."""
    if level not in MORPH_LEVELS:
        print(f"  [ERROR] Unknown morph level: {level}")
        print(f"  Valid levels: {', '.join(MORPH_LEVELS.keys())}")
        sys.exit(1)

    config = get_morph_config()
    config["level"] = level
    config["modified"] = datetime.now(timezone.utc).isoformat()
    config.update(MORPH_LEVELS[level])

    MORPH_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    MORPH_CONFIG.write_text(json.dumps(config, indent=2), encoding="utf-8")
    return config


# ── Alignment Scanning ──────────────────────────────────────────────────────

def scan_alignment() -> dict[str, Any]:
    """Full alignment scan across the codebase."""
    report: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": VERSION,
        "morph_config": get_morph_config(),
        "identity_files": {},
        "version_references": {
            "current": [],
            "partial": [],
            "stale": [],
            "future": [],
            "legacy": [],
        },
        "docker_alignment": {},
        "scores": {},
    }

    # 1. Hash all identity files
    total_files = 0
    missing_files = 0
    for rel_path in IDENTITY_FILES:
        full_path = WORKSPACE_ROOT / rel_path
        if full_path.exists():
            report["identity_files"][rel_path] = {
                "hash": file_hash(full_path),
                "size": full_path.stat().st_size,
                "modified": datetime.fromtimestamp(
                    full_path.stat().st_mtime, tz=timezone.utc
                ).isoformat(),
                "exists": True,
            }
            total_files += 1
        else:
            report["identity_files"][rel_path] = {"exists": False}
            missing_files += 1
            total_files += 1

    # 2. Scan version references across identity files
    for rel_path in IDENTITY_FILES:
        full_path = WORKSPACE_ROOT / rel_path
        if full_path.exists():
            refs = scan_version_references(full_path)
            for ref in refs:
                classification = ref["classification"]
                report["version_references"][classification].append(ref)

    # 3. Docker alignment check
    report["docker_alignment"] = check_docker_alignment()

    # 4. Calculate scores
    current_refs = len(report["version_references"]["current"])
    partial_refs = len(report["version_references"]["partial"])
    stale_refs = len(report["version_references"]["stale"])
    legacy_refs = len(report["version_references"]["legacy"])
    future_refs = len(report["version_references"]["future"])

    total_refs = current_refs + partial_refs + stale_refs + legacy_refs
    # future refs are OK (roadmap items), don't penalize

    version_score = 1.0
    if total_refs > 0:
        version_score = (current_refs + partial_refs * 0.8) / total_refs

    file_score = (total_files - missing_files) / total_files if total_files > 0 else 0

    docker_score = report["docker_alignment"].get("score", 0.0)

    # Composite alignment score (weighted)
    alignment_score = (
        version_score * 0.4 +
        file_score * 0.2 +
        docker_score * 0.4
    )

    report["scores"] = {
        "version_consistency": round(version_score, 4),
        "file_completeness": round(file_score, 4),
        "docker_alignment": round(docker_score, 4),
        "composite_alignment": round(alignment_score, 4),
        "stale_references": stale_refs + legacy_refs,
        "grade": _score_grade(alignment_score),
    }

    # Save report
    ALIGNMENT_DIR.mkdir(parents=True, exist_ok=True)
    ALIGNMENT_REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")

    return report


def _score_grade(score: float) -> str:
    """Convert alignment score to letter grade."""
    if score >= 0.95:
        return "A+"
    elif score >= 0.90:
        return "A"
    elif score >= 0.85:
        return "B+"
    elif score >= 0.80:
        return "B"
    elif score >= 0.70:
        return "C"
    elif score >= 0.60:
        return "D"
    else:
        return "F"


def check_docker_alignment() -> dict[str, Any]:
    """Check alignment between local source and Docker container."""
    result: dict[str, Any] = {
        "docker_available": False,
        "container_running": False,
        "files_checked": 0,
        "files_aligned": 0,
        "files_drifted": [],
        "score": 0.0,
    }

    # Check if Docker is available
    try:
        dr = subprocess.run(
            ["docker", "info"],
            capture_output=True, text=True, timeout=5
        )
        result["docker_available"] = (dr.returncode == 0)
    except Exception:
        # Docker not available — use file hashes only for score
        result["score"] = _compute_source_only_score()
        return result

    if not result["docker_available"]:
        result["score"] = _compute_source_only_score()
        return result

    # Check if slate container is running
    # Try exact name first, then partial match for K8s pods
    container_id = ""
    try:
        # Exact match: Docker Compose container named 'slate'
        cr = subprocess.run(
            ["docker", "ps", "--filter", "name=^/slate$", "--format", "{{.ID}}"],
            capture_output=True, text=True, timeout=5
        )
        container_id = cr.stdout.strip().split("\n")[0] if cr.stdout.strip() else ""

        # Fallback: K8s pod containers (k8s_slate_slate-core-...)
        if not container_id:
            cr = subprocess.run(
                ["docker", "ps", "--filter", "name=k8s_slate", "--format", "{{.ID}}"],
                capture_output=True, text=True, timeout=5
            )
            container_id = cr.stdout.strip().split("\n")[0] if cr.stdout.strip() else ""

        result["container_running"] = bool(container_id)
    except Exception:
        result["score"] = _compute_source_only_score()
        return result

    if not result["container_running"]:
        result["score"] = _compute_source_only_score()
        return result

    # Compare critical files between local and container
    for rel_path in DOCKER_CRITICAL_FILES:
        local_path = WORKSPACE_ROOT / rel_path
        if not local_path.exists():
            continue

        result["files_checked"] += 1
        local_h = file_hash(local_path)

        try:
            # Get file hash from running container (use resolved container_id)
            py_cmd = (
                f"import hashlib; "
                f"f=open('/slate/{rel_path}','r'); "
                "c=f.read().replace(chr(13)+chr(10),chr(10)); "
                "print(hashlib.sha256(c.encode()).hexdigest()[:16])"
            )
            hr = subprocess.run(
                ['docker', 'exec', container_id, 'python', '-c', py_cmd],
                capture_output=True, text=True, timeout=10
            )
            container_h = hr.stdout.strip() if hr.returncode == 0 else "UNAVAILABLE"

            if container_h == local_h:
                result["files_aligned"] += 1
            else:
                result["files_drifted"].append({
                    "file": rel_path,
                    "local_hash": local_h,
                    "container_hash": container_h,
                })
        except Exception:
            result["files_drifted"].append({
                "file": rel_path,
                "local_hash": local_h,
                "container_hash": "ERROR",
            })

    if result["files_checked"] > 0:
        result["score"] = result["files_aligned"] / result["files_checked"]
    else:
        result["score"] = _compute_source_only_score()

    return result


def _compute_source_only_score() -> float:
    """Compute alignment score from source files alone (no Docker comparison)."""
    total = 0
    aligned = 0
    for rel_path in DOCKER_CRITICAL_FILES:
        full_path = WORKSPACE_ROOT / rel_path
        if not full_path.exists():
            continue
        total += 1
        # Check if file has current version reference
        try:
            content = full_path.read_text(encoding="utf-8", errors="replace")
            if re.search(r"v3\.0\.0", content) or re.search(r"3\.0\.0", content):
                aligned += 1
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    return aligned / total if total > 0 else 0.0


# ── Git Alignment ────────────────────────────────────────────────────────────

def check_git_alignment() -> dict[str, Any]:
    """Check alignment between local working tree and GitHub stable release."""
    result: dict[str, Any] = {
        "branch": "unknown",
        "ahead": 0,
        "behind": 0,
        "dirty_files": 0,
        "untracked_files": 0,
        "last_fetch": None,
    }

    try:
        # Current branch
        br = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, timeout=5, cwd=str(WORKSPACE_ROOT)
        )
        result["branch"] = br.stdout.strip() if br.returncode == 0 else "unknown"

        # Ahead/behind main
        ab = subprocess.run(
            ["git", "rev-list", "--left-right", "--count", "HEAD...origin/main"],
            capture_output=True, text=True, timeout=5, cwd=str(WORKSPACE_ROOT)
        )
        if ab.returncode == 0:
            parts = ab.stdout.strip().split()
            result["ahead"] = int(parts[0]) if len(parts) > 0 else 0
            result["behind"] = int(parts[1]) if len(parts) > 1 else 0

        # Dirty files
        st = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True, text=True, timeout=5, cwd=str(WORKSPACE_ROOT)
        )
        if st.returncode == 0:
            lines = [l for l in st.stdout.strip().split("\n") if l.strip()]
            result["dirty_files"] = len([l for l in lines if not l.startswith("??")])
            result["untracked_files"] = len([l for l in lines if l.startswith("??")])

    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return result


# ── CLI Output ───────────────────────────────────────────────────────────────

def print_scan_report(report: dict[str, Any]) -> None:
    """Pretty-print the alignment scan report."""
    scores = report.get("scores", {})
    morph = report.get("morph_config", {})

    print()
    print("  ╔═══════════════════════════════════════════════════════════╗")
    print("  ║        S.L.A.T.E. ALIGNMENT METRICS REPORT              ║")
    print(f"  ║        Version: {VERSION:<20s} Grade: {scores.get('grade', '?'):<5s}   ║")
    print("  ╚═══════════════════════════════════════════════════════════╝")
    print()

    # Scores
    print("  ── Alignment Scores ─────────────────────────────────────")
    cs = scores.get("composite_alignment", 0)
    bar = "█" * int(cs * 20) + "░" * (20 - int(cs * 20))
    print(f"  Composite:    [{bar}] {cs:.1%}")

    vs = scores.get("version_consistency", 0)
    bar = "█" * int(vs * 20) + "░" * (20 - int(vs * 20))
    print(f"  Version:      [{bar}] {vs:.1%}")

    fs = scores.get("file_completeness", 0)
    bar = "█" * int(fs * 20) + "░" * (20 - int(fs * 20))
    print(f"  Files:        [{bar}] {fs:.1%}")

    ds = scores.get("docker_alignment", 0)
    bar = "█" * int(ds * 20) + "░" * (20 - int(ds * 20))
    print(f"  Docker:       [{bar}] {ds:.1%}")
    print()

    # Stale references
    stale = scores.get("stale_references", 0)
    if stale > 0:
        print(f"  ⚠  {stale} stale version reference(s) found:")
        for ref in report.get("version_references", {}).get("stale", []):
            print(f"     {ref['file']}:{ref['line']} → {ref['match']}")
        for ref in report.get("version_references", {}).get("legacy", []):
            print(f"     {ref['file']}:{ref['line']} → {ref['match']}")
        print()

    # Docker alignment
    da = report.get("docker_alignment", {})
    if da.get("docker_available"):
        if da.get("container_running"):
            drifted = da.get("files_drifted", [])
            if drifted:
                print(f"  ⚠  Docker drift detected ({len(drifted)} files):")
                for d in drifted:
                    print(f"     {d['file']}: local={d['local_hash']} container={d['container_hash']}")
            else:
                print(f"  ✓  Docker container aligned ({da['files_aligned']}/{da['files_checked']} files)")
        else:
            print("  ○  Docker available but SLATE container not running")
    else:
        print("  ○  Docker not available (source-only alignment)")
    print()

    # Morph config
    level = morph.get("level", "unknown")
    print(f"  ── Morph Distance: {level.upper()} ──────────────────────────")
    print(f"  {morph.get('description', 'N/A')}")
    if morph.get("max_drift_files", -1) >= 0:
        print(f"  Max drift files: {morph['max_drift_files']}")
    print(f"  Auto-update: {'Yes' if morph.get('auto_update') else 'No'}")
    print(f"  Sync on pull: {'Yes' if morph.get('sync_on_pull') else 'No'}")
    print()


def print_quick_score() -> None:
    """Quick alignment score without full scan."""
    # If we have a recent report, use it
    if ALIGNMENT_REPORT.exists():
        try:
            report = json.loads(ALIGNMENT_REPORT.read_text(encoding="utf-8"))
            ts = report.get("timestamp", "")
            scores = report.get("scores", {})
            print(f"\n  SLATE Alignment: {scores.get('composite_alignment', 0):.1%} "
                  f"(Grade: {scores.get('grade', '?')}) — {ts[:19]}")
            return
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    # Quick compute
    report = scan_alignment()
    scores = report.get("scores", {})
    print(f"\n  SLATE Alignment: {scores.get('composite_alignment', 0):.1%} "
          f"(Grade: {scores.get('grade', '?')})")


def print_morph_config() -> None:
    """Display current morph configuration."""
    config = get_morph_config()
    print(f"\n  Morph Level:   {config.get('level', 'unknown').upper()}")
    print(f"  Description:   {config.get('description', 'N/A')}")
    print(f"  Max Drift:     {config.get('max_drift_files', -1)} files")
    print(f"  Auto-Update:   {config.get('auto_update', False)}")
    print(f"  Local Edits:   {config.get('allow_local_edits', True)}")
    print(f"  Sync on Pull:  {config.get('sync_on_pull', False)}")
    print(f"  Version:       {config.get('version', 'unknown')}")
    print(f"  Last Modified: {config.get('modified', 'unknown')}")
    print(f"\n  Available levels: {', '.join(MORPH_LEVELS.keys())}")


# ── API Functions (for dashboard integration) ────────────────────────────────

def get_alignment_data() -> dict[str, Any]:
    """Get alignment data for API/dashboard consumption."""
    if ALIGNMENT_REPORT.exists():
        try:
            report = json.loads(ALIGNMENT_REPORT.read_text(encoding="utf-8"))
            # Add git status
            report["git"] = check_git_alignment()
            return report
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    # Fresh scan
    report = scan_alignment()
    report["git"] = check_git_alignment()
    return report


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="SLATE Alignment Metrics System")
    parser.add_argument("--scan", action="store_true", help="Full alignment scan")
    parser.add_argument("--score", action="store_true", help="Quick alignment score")
    parser.add_argument("--docker-diff", action="store_true", help="Docker vs local diff")
    parser.add_argument("--morph-config", action="store_true", help="Show morph settings")
    parser.add_argument("--set-morph", type=str, metavar="LEVEL", help="Set morph level")
    parser.add_argument("--json", action="store_true", help="Output as JSON")

    args = parser.parse_args()

    if args.set_morph:
        config = set_morph_level(args.set_morph)
        if args.json:
            print(json.dumps(config, indent=2))
        else:
            print(f"\n  ✓ Morph level set to: {args.set_morph.upper()}")
            print(f"  {config.get('description', '')}")
        return

    if args.morph_config:
        if args.json:
            print(json.dumps(get_morph_config(), indent=2))
        else:
            print_morph_config()
        return

    if args.score:
        if args.json:
            data = get_alignment_data()
            print(json.dumps(data.get("scores", {}), indent=2))
        else:
            print_quick_score()
        return

    if args.docker_diff:
        result = check_docker_alignment()
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"\n  Docker Alignment Score: {result.get('score', 0):.1%}")
            if result.get("files_drifted"):
                for d in result["files_drifted"]:
                    print(f"  ✗ {d['file']}")
            else:
                print("  ✓ All files aligned")
        return

    # Default: full scan
    report = scan_alignment()
    report["git"] = check_git_alignment()

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_scan_report(report)


if __name__ == "__main__":
    main()
