#!/usr/bin/env python3
# Modified: 2026-02-09T20:30:00Z | Author: Claude Opus 4.6 | Change: Autonomous spec lifecycle validator
"""
SLATE Spec Validator
====================

Automated specification lifecycle management for the SLATE system.

Scans all 27+ specs, detects actual status from content analysis,
updates spec.md Status fields, and validates completeness.

Spec Lifecycle: draft -> specified -> planned -> tasked -> implementing -> complete

Usage:
    python slate/slate_spec_validator.py --scan           # Scan all specs, show detected statuses
    python slate/slate_spec_validator.py --update-statuses # Auto-update spec Status fields
    python slate/slate_spec_validator.py --validate SPEC   # Validate a specific spec directory
    python slate/slate_spec_validator.py --needs-spec JSON # Check if a task needs a spec
"""

import logging
import argparse
import json
import re
from pathlib import Path
from typing import Dict, List, Optional

WORKSPACE_ROOT = Path(__file__).parent.parent
SPECS_DIR = WORKSPACE_ROOT / "specs"

# Status hierarchy (order matters for progression detection)
STATUS_HIERARCHY = [
    "draft",
    "specified",
    "planned",
    "tasked",
    "implementing",
    "complete",
]

# Required artifacts per status level
STATUS_ARTIFACTS = {
    "specified": ["spec.md"],
    "planned": ["spec.md", "plan.md"],
    "tasked": ["spec.md", "tasks.md"],
    "implementing": ["spec.md", "tasks.md"],
    "complete": ["spec.md"],
}


class SpecValidator:
    """Automated spec lifecycle management."""

    def __init__(self, specs_dir: Optional[Path] = None):
        self.specs_dir = specs_dir or SPECS_DIR

    def scan_all_specs(self) -> List[Dict]:
        """
        Scan all specs, detect actual status from content analysis.

        Returns list of dicts:
        [{spec_id, name, dir, declared_status, detected_status,
          has_spec, has_plan, has_tasks, has_checklist, needs_update}]
        """
        results = []
        if not self.specs_dir.exists():
            return results

        for spec_dir in sorted(self.specs_dir.iterdir()):
            if not spec_dir.is_dir():
                continue
            # Extract spec ID and name
            dir_name = spec_dir.name
            match = re.match(r"(\d{3})-(.+)", dir_name)
            if not match:
                continue

            spec_id = match.group(1)
            spec_name = match.group(2).replace("-", " ").title()

            # Check which artifacts exist
            has_spec = (spec_dir / "spec.md").exists()
            has_plan = (spec_dir / "plan.md").exists()
            has_tasks = (spec_dir / "tasks.md").exists()
            has_checklist = (spec_dir / "checklist.md").exists()

            # Read declared status from spec.md
            declared_status = self._read_declared_status(spec_dir / "spec.md") if has_spec else "unknown"

            # Detect actual status from artifacts
            detected_status = self._detect_status(spec_dir, has_spec, has_plan, has_tasks, has_checklist)

            needs_update = declared_status.lower() != detected_status.lower()

            results.append({
                "spec_id": spec_id,
                "name": spec_name,
                "dir": str(spec_dir),
                "declared_status": declared_status,
                "detected_status": detected_status,
                "has_spec": has_spec,
                "has_plan": has_plan,
                "has_tasks": has_tasks,
                "has_checklist": has_checklist,
                "needs_update": needs_update,
            })

        return results

    def update_spec_statuses(self) -> Dict:
        """
        Auto-update spec.md Status fields based on artifact presence.

        Status detection logic:
        - Has spec.md only -> 'specified'
        - Has spec.md + plan.md -> 'planned'
        - Has spec.md + tasks.md -> 'tasked'
        - Has implementation evidence -> 'implementing'
        - All checklist items checked -> 'complete'

        Returns dict with updated/skipped/error counts.
        """
        results = {"updated": 0, "skipped": 0, "errors": 0, "details": []}
        specs = self.scan_all_specs()

        for spec in specs:
            if not spec["needs_update"]:
                results["skipped"] += 1
                continue

            spec_path = Path(spec["dir"]) / "spec.md"
            if not spec_path.exists():
                results["errors"] += 1
                results["details"].append(f"SKIP {spec['spec_id']}: no spec.md")
                continue

            try:
                content = spec_path.read_text(encoding="utf-8")
                new_status = spec["detected_status"].capitalize()

                # Update the Status field using multiple format patterns
                updated = False

                # Pattern 1: **Status**: value
                pattern1 = re.compile(r"(\*\*Status\*\*\s*:\s*)(\w+)", re.IGNORECASE)
                if pattern1.search(content):
                    content = pattern1.sub(rf"\g<1>{new_status}", content, count=1)
                    updated = True

                # Pattern 2: - **Status**: value (in list)
                if not updated:
                    pattern2 = re.compile(r"(-\s*\*\*Status\*\*\s*:\s*)(\w+)", re.IGNORECASE)
                    if pattern2.search(content):
                        content = pattern2.sub(rf"\g<1>{new_status}", content, count=1)
                        updated = True

                # Pattern 3: Status: value (plain)
                if not updated:
                    pattern3 = re.compile(r"(Status\s*:\s*)(\w+)", re.IGNORECASE)
                    if pattern3.search(content):
                        content = pattern3.sub(rf"\g<1>{new_status}", content, count=1)
                        updated = True

                if updated:
                    spec_path.write_text(content, encoding="utf-8")
                    results["updated"] += 1
                    results["details"].append(
                        f"UPDATE {spec['spec_id']}: {spec['declared_status']} -> {new_status}"
                    )
                else:
                    results["skipped"] += 1
                    results["details"].append(
                        f"SKIP {spec['spec_id']}: no Status field found in spec.md"
                    )

            except Exception as e:
                results["errors"] += 1
                results["details"].append(f"ERROR {spec['spec_id']}: {e}")

        return results

    def validate_spec_completeness(self, spec_dir: str) -> Dict:
        """
        Check required artifacts exist and are non-empty.

        Returns dict with validation results.
        """
        spec_path = Path(spec_dir)
        if not spec_path.exists():
            return {"valid": False, "error": "Directory does not exist"}

        result = {
            "valid": True,
            "dir": str(spec_path),
            "artifacts": {},
            "issues": [],
        }

        # Check each possible artifact
        for artifact in ["spec.md", "plan.md", "tasks.md", "checklist.md"]:
            path = spec_path / artifact
            exists = path.exists()
            size = path.stat().st_size if exists else 0
            result["artifacts"][artifact] = {
                "exists": exists,
                "size": size,
                "empty": exists and size < 50,
            }
            if exists and size < 50:
                result["issues"].append(f"{artifact} exists but appears empty ({size} bytes)")

        # Must have spec.md
        if not result["artifacts"]["spec.md"]["exists"]:
            result["valid"] = False
            result["issues"].append("Missing required spec.md")

        # Check for Status field
        spec_file = spec_path / "spec.md"
        if spec_file.exists():
            content = spec_file.read_text(encoding="utf-8")
            if not re.search(r"Status\s*:", content, re.IGNORECASE):
                result["issues"].append("spec.md missing Status field")

        return result

    def detect_needs_spec(self, task: Dict) -> bool:
        """
        Determine if a task should become a spec.

        Criteria:
        - Architecture change (keywords: architecture, refactor, redesign)
        - Multi-module impact (keywords: across, all, system-wide)
        - External integration (keywords: API, SDK, service, integration)
        - User-facing feature (keywords: UI, dashboard, user, feature)
        - Estimated large change (>20 lines or multi-file)
        """
        title = (task.get("title", "") + " " + task.get("description", "")).lower()

        arch_keywords = ["architecture", "refactor", "redesign", "restructure", "migrate"]
        multi_keywords = ["across", "all modules", "system-wide", "global", "everywhere"]
        integration_keywords = ["api", "sdk", "service", "integration", "external", "webhook"]
        feature_keywords = ["feature", "ui", "dashboard", "user-facing", "new capability"]

        score = 0
        for kw in arch_keywords:
            if kw in title:
                score += 3
        for kw in multi_keywords:
            if kw in title:
                score += 2
        for kw in integration_keywords:
            if kw in title:
                score += 2
        for kw in feature_keywords:
            if kw in title:
                score += 1

        # High priority tasks often need specs
        priority = task.get("priority", "medium")
        if priority in ("critical", "high"):
            score += 1

        return score >= 3

    # ── Private Helpers ─────────────────────────────────────────────────

    def _read_declared_status(self, spec_path: Path) -> str:
        """Read the declared Status from a spec.md file."""
        try:
            content = spec_path.read_text(encoding="utf-8")
            # Try multiple patterns
            for pattern in [
                r"\*\*Status\*\*\s*:\s*(\w+)",
                r"Status\s*:\s*(\w+)",
            ]:
                match = re.search(pattern, content, re.IGNORECASE)
                if match:
                    return match.group(1).lower()
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        return "unspecified"

    def _detect_status(
        self,
        spec_dir: Path,
        has_spec: bool,
        has_plan: bool,
        has_tasks: bool,
        has_checklist: bool,
    ) -> str:
        """
        Detect the actual status of a spec based on artifacts.

        Logic:
        - No spec.md -> draft
        - spec.md only -> specified
        - spec.md + plan.md -> planned
        - spec.md + tasks.md -> tasked
        - tasks.md with in-progress items -> implementing
        - checklist with all items checked -> complete
        - tasks.md with all items done -> complete
        """
        if not has_spec:
            return "draft"

        # Check for completion indicators
        if has_checklist:
            checklist_content = (spec_dir / "checklist.md").read_text(encoding="utf-8")
            # Count checked vs unchecked
            checked = len(re.findall(r"\[x\]", checklist_content, re.IGNORECASE))
            unchecked = len(re.findall(r"\[\s\]", checklist_content))
            if checked > 0 and unchecked == 0:
                return "complete"

        if has_tasks:
            tasks_content = (spec_dir / "tasks.md").read_text(encoding="utf-8")
            checked = len(re.findall(r"\[x\]", tasks_content, re.IGNORECASE))
            unchecked = len(re.findall(r"\[\s\]", tasks_content))
            total = checked + unchecked
            if total > 0 and unchecked == 0:
                return "complete"
            if checked > 0:
                return "implementing"
            return "tasked"

        if has_plan:
            return "planned"

        # Check spec.md for existing declared status
        declared = self._read_declared_status(spec_dir / "spec.md")
        if declared in ("complete", "completed", "implementing"):
            return declared.rstrip("d") if declared.endswith("ed") and declared != "specified" else declared

        return "specified"


def main():
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="SLATE Spec Validator")
    parser.add_argument("--scan", action="store_true", help="Scan all specs and show detected statuses")
    parser.add_argument("--update-statuses", action="store_true", help="Auto-update spec Status fields")
    parser.add_argument("--validate", type=str, help="Validate a specific spec directory")
    parser.add_argument("--needs-spec", type=str, help="Check if a task JSON needs a spec")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    validator = SpecValidator()

    if args.scan:
        specs = validator.scan_all_specs()
        if args.json:
            print(json.dumps(specs, indent=2))
        else:
            print(f"\n{'='*75}")
            print(f"  SLATE Spec Status Scan — {len(specs)} specs found")
            print(f"{'='*75}\n")

            status_counts = {}
            for s in specs:
                ds = s["detected_status"]
                status_counts[ds] = status_counts.get(ds, 0) + 1

                marker = " *" if s["needs_update"] else ""
                artifacts = []
                if s["has_spec"]:
                    artifacts.append("spec")
                if s["has_plan"]:
                    artifacts.append("plan")
                if s["has_tasks"]:
                    artifacts.append("tasks")
                if s["has_checklist"]:
                    artifacts.append("checklist")

                print(f"  [{s['spec_id']}] {s['name'][:35]:35s}  "
                      f"{s['detected_status']:14s}  "
                      f"({', '.join(artifacts)}){marker}")

            print(f"\n{'─'*75}")
            print("  Status Summary:")
            for status in STATUS_HIERARCHY:
                count = status_counts.get(status, 0)
                bar = "█" * count
                print(f"    {status:14s}  {count:2d}  {bar}")
            needs_update = sum(1 for s in specs if s["needs_update"])
            print(f"\n  * = needs status update ({needs_update} specs)")

    elif args.update_statuses:
        results = validator.update_spec_statuses()
        if args.json:
            print(json.dumps(results, indent=2))
        else:
            print(f"\nSpec Status Update Results:")
            print(f"  Updated: {results['updated']}")
            print(f"  Skipped: {results['skipped']}")
            print(f"  Errors:  {results['errors']}")
            for detail in results["details"]:
                print(f"    {detail}")

    elif args.validate:
        result = validator.validate_spec_completeness(args.validate)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"\nValidation: {result['dir']}")
            print(f"  Valid: {result['valid']}")
            for art, info in result.get("artifacts", {}).items():
                status = "OK" if info["exists"] and not info["empty"] else "MISSING" if not info["exists"] else "EMPTY"
                print(f"  {art:15s}: {status}")
            for issue in result.get("issues", []):
                print(f"  ISSUE: {issue}")

    elif args.needs_spec:
        try:
            task = json.loads(args.needs_spec)
        except json.JSONDecodeError:
            task = {"title": args.needs_spec}
        result = validator.detect_needs_spec(task)
        if args.json:
            print(json.dumps({"needs_spec": result, "task": task}))
        else:
            print(f"Task: {task.get('title', 'unknown')}")
            print(f"Needs spec: {'YES' if result else 'No'}")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
