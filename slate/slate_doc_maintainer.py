#!/usr/bin/env python3
# Modified: 2026-02-09T20:30:00Z | Author: Claude Opus 4.6 | Change: Autonomous documentation maintenance
"""
SLATE Doc Maintainer
====================

Autonomous documentation maintenance system that keeps
README, wiki, and changelogs in sync with the codebase.

Features:
- Detect stale docs (older than source by >7 days)
- Auto-update README.md sections (service counts, spec counts, badges)
- Run spec-kit wiki generation
- Generate CHANGELOG entries from git commits

Usage:
    python slate/slate_doc_maintainer.py --detect-stale    # Find outdated docs
    python slate/slate_doc_maintainer.py --update-readme    # Update README sections
    python slate/slate_doc_maintainer.py --update-wiki      # Generate wiki from specs
    python slate/slate_doc_maintainer.py --changelog        # Generate CHANGELOG entry
"""

import logging
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Optional

WORKSPACE_ROOT = Path(__file__).parent.parent

# Files that are considered "documentation"
DOC_FILES = [
    "README.md",
    "CLAUDE.md",
    "CHANGELOG.md",
    "docs/wiki/**/*.md",
]

# Source directories whose changes should trigger doc updates
SOURCE_DIRS = [
    "slate/",
    "slate_web/",
    "agents/",
    "slate_core/",
    "specs/",
]

STALENESS_THRESHOLD_DAYS = 7


class DocMaintainer:
    """Autonomous documentation maintenance."""

    def __init__(self, workspace_root: Optional[Path] = None):
        self.workspace = workspace_root or WORKSPACE_ROOT

    def detect_stale_docs(self) -> List[Dict]:
        """
        Compare doc timestamps vs source file timestamps.
        Flag docs older than their source by >7 days.
        """
        stale = []

        # Get most recent source modification time
        latest_source_mtime = self._get_latest_source_mtime()
        if latest_source_mtime is None:
            return stale

        threshold = timedelta(days=STALENESS_THRESHOLD_DAYS)

        doc_files = [
            self.workspace / "README.md",
            self.workspace / "CLAUDE.md",
            self.workspace / "CHANGELOG.md",
        ]

        # Also check wiki files
        wiki_dir = self.workspace / "docs" / "wiki"
        if wiki_dir.exists():
            doc_files.extend(wiki_dir.glob("**/*.md"))

        for doc_path in doc_files:
            if not doc_path.exists():
                stale.append({
                    "file": str(doc_path.relative_to(self.workspace)),
                    "status": "missing",
                    "doc_mtime": None,
                    "source_mtime": latest_source_mtime.isoformat(),
                    "days_behind": None,
                })
                continue

            doc_mtime = datetime.fromtimestamp(doc_path.stat().st_mtime, tz=timezone.utc)
            delta = latest_source_mtime - doc_mtime

            if delta > threshold:
                stale.append({
                    "file": str(doc_path.relative_to(self.workspace)),
                    "status": "stale",
                    "doc_mtime": doc_mtime.isoformat(),
                    "source_mtime": latest_source_mtime.isoformat(),
                    "days_behind": delta.days,
                })

        return stale

    def update_readme_sections(self) -> Dict:
        """
        Auto-update README.md sections:
        - Service count
        - Spec count and status summary
        - Tech tree progress (if available)
        - Recent changes summary
        """
        readme_path = self.workspace / "README.md"
        results = {"updated": False, "sections_updated": [], "errors": []}

        if not readme_path.exists():
            results["errors"].append("README.md not found")
            return results

        content = readme_path.read_text(encoding="utf-8")
        original = content

        # Update spec count
        specs_dir = self.workspace / "specs"
        if specs_dir.exists():
            spec_count = sum(1 for d in specs_dir.iterdir() if d.is_dir() and re.match(r"\d{3}-", d.name))

            # Count by status
            from slate.slate_spec_validator import SpecValidator
            try:
                validator = SpecValidator()
                specs = validator.scan_all_specs()
                status_counts = {}
                for s in specs:
                    ds = s["detected_status"]
                    status_counts[ds] = status_counts.get(ds, 0) + 1

                # Try to update a spec count marker in README
                spec_summary = f"{spec_count} specifications"
                status_parts = []
                for status in ["complete", "implementing", "tasked", "specified"]:
                    if status in status_counts:
                        status_parts.append(f"{status_counts[status]} {status}")
                if status_parts:
                    spec_summary += f" ({', '.join(status_parts)})"

                # Look for existing spec count pattern and update
                spec_pattern = re.compile(r"\d+ specifications?\s*\([^)]*\)")
                if spec_pattern.search(content):
                    content = spec_pattern.sub(spec_summary, content, count=1)
                    results["sections_updated"].append("spec_count")
            except Exception as e:
                results["errors"].append(f"Spec scan error: {e}")

        # Update service count
        services = self._count_services()
        service_pattern = re.compile(r"\d+ services?")
        if service_pattern.search(content) and services > 0:
            content = service_pattern.sub(f"{services} services", content, count=1)
            results["sections_updated"].append("service_count")

        # Update tech tree progress
        tech_tree_path = self.workspace / ".slate_tech_tree" / "tech_tree.json"
        if tech_tree_path.exists():
            try:
                tree = json.loads(tech_tree_path.read_text(encoding="utf-8"))
                nodes = tree.get("nodes", [])
                total = len(nodes)
                completed = sum(1 for n in nodes if n.get("status") == "complete")
                if total > 0:
                    pct = int((completed / total) * 100)
                    progress_text = f"{pct}% complete ({completed}/{total})"
                    tree_pattern = re.compile(r"\d+% complete \(\d+/\d+\)")
                    if tree_pattern.search(content):
                        content = tree_pattern.sub(progress_text, content, count=1)
                        results["sections_updated"].append("tech_tree")
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)
        if content != original:
            readme_path.write_text(content, encoding="utf-8")
            results["updated"] = True

        return results

    def update_wiki_from_specs(self) -> Dict:
        """Run spec-kit wiki generation for all specs."""
        results = {"generated": 0, "errors": []}

        try:
            result = subprocess.run(
                [sys.executable, "slate/slate_spec_kit.py", "--wiki"],
                capture_output=True,
                text=True,
                cwd=str(self.workspace),
                timeout=120,
            )
            if result.returncode == 0:
                # Count generated files
                wiki_dir = self.workspace / "docs" / "wiki"
                if wiki_dir.exists():
                    results["generated"] = sum(1 for _ in wiki_dir.glob("**/*.md"))
                results["output"] = result.stdout[:500]
            else:
                results["errors"].append(f"Wiki generation failed: {result.stderr[:200]}")
        except subprocess.TimeoutExpired:
            results["errors"].append("Wiki generation timed out")
        except Exception as e:
            results["errors"].append(f"Error: {e}")

        return results

    def generate_changelog_entry(self, since_tag: Optional[str] = None) -> str:
        """Generate CHANGELOG entry from recent git commits."""
        try:
            if since_tag:
                cmd = ["git", "log", f"{since_tag}..HEAD", "--pretty=format:%s|%h|%an", "--no-merges"]
            else:
                cmd = ["git", "log", "-20", "--pretty=format:%s|%h|%an", "--no-merges"]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=str(self.workspace),
                timeout=15,
            )
            if result.returncode != 0:
                return ""

            commits = []
            for line in result.stdout.strip().split("\n"):
                if not line.strip():
                    continue
                parts = line.split("|", 2)
                if len(parts) >= 2:
                    commits.append({
                        "message": parts[0].strip(),
                        "hash": parts[1].strip(),
                        "author": parts[2].strip() if len(parts) > 2 else "Unknown",
                    })

        except Exception:
            return ""

        if not commits:
            return ""

        # Categorize commits
        categories = {
            "Added": [],
            "Changed": [],
            "Fixed": [],
            "Removed": [],
            "Infrastructure": [],
        }

        for commit in commits:
            msg = commit["message"].lower()
            short_hash = commit["hash"][:7]
            entry = f"- {commit['message']} ({short_hash})"

            if any(kw in msg for kw in ["add", "new", "create", "implement"]):
                categories["Added"].append(entry)
            elif any(kw in msg for kw in ["fix", "bug", "patch", "resolve"]):
                categories["Fixed"].append(entry)
            elif any(kw in msg for kw in ["remove", "delete", "drop"]):
                categories["Removed"].append(entry)
            elif any(kw in msg for kw in ["ci", "workflow", "deploy", "docker", "k8s"]):
                categories["Infrastructure"].append(entry)
            else:
                categories["Changed"].append(entry)

        # Format
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        lines = [f"## [{today}]", ""]

        for category, entries in categories.items():
            if entries:
                lines.append(f"### {category}")
                lines.extend(entries)
                lines.append("")

        return "\n".join(lines)

    # ── Private Helpers ─────────────────────────────────────────────────

    def _get_latest_source_mtime(self) -> Optional[datetime]:
        """Get the most recent modification time across source directories."""
        latest = None
        for src_dir in SOURCE_DIRS:
            src_path = self.workspace / src_dir
            if not src_path.exists():
                continue
            for py_file in src_path.rglob("*.py"):
                mtime = datetime.fromtimestamp(py_file.stat().st_mtime, tz=timezone.utc)
                if latest is None or mtime > latest:
                    latest = mtime
        return latest

    def _count_services(self) -> int:
        """Count active SLATE services from status module."""
        try:
            result = subprocess.run(
                [sys.executable, "slate/slate_status.py", "--json"],
                capture_output=True,
                text=True,
                cwd=str(self.workspace),
                timeout=15,
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                services = data.get("services", {})
                return len(services)
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        return 0


def main():
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="SLATE Doc Maintainer")
    parser.add_argument("--detect-stale", action="store_true", help="Find outdated docs")
    parser.add_argument("--update-readme", action="store_true", help="Update README sections")
    parser.add_argument("--update-wiki", action="store_true", help="Generate wiki from specs")
    parser.add_argument("--changelog", action="store_true", help="Generate CHANGELOG entry")
    parser.add_argument("--since-tag", type=str, help="Git tag to generate changelog from")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    maintainer = DocMaintainer()

    if args.detect_stale:
        stale = maintainer.detect_stale_docs()
        if args.json:
            print(json.dumps(stale, indent=2))
        else:
            print(f"\nStale Documentation Check:")
            print(f"  Threshold: {STALENESS_THRESHOLD_DAYS} days\n")
            if not stale:
                print("  All documentation is up to date!")
            for doc in stale:
                status = doc["status"].upper()
                days = doc.get("days_behind", "N/A")
                print(f"  [{status}] {doc['file']} — {days} days behind")

    elif args.update_readme:
        results = maintainer.update_readme_sections()
        if args.json:
            print(json.dumps(results, indent=2))
        else:
            print(f"\nREADME Update Results:")
            print(f"  Updated: {results['updated']}")
            print(f"  Sections: {', '.join(results['sections_updated']) or 'none'}")
            for err in results.get("errors", []):
                print(f"  ERROR: {err}")

    elif args.update_wiki:
        results = maintainer.update_wiki_from_specs()
        if args.json:
            print(json.dumps(results, indent=2))
        else:
            print(f"\nWiki Update Results:")
            print(f"  Generated: {results['generated']} pages")
            for err in results.get("errors", []):
                print(f"  ERROR: {err}")

    elif args.changelog:
        entry = maintainer.generate_changelog_entry(args.since_tag)
        if args.json:
            print(json.dumps({"changelog": entry}))
        else:
            print(entry or "No commits found for changelog generation.")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
