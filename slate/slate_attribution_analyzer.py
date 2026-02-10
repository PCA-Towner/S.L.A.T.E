#!/usr/bin/env python3
"""
SLATE Attribution Analyzer

Scans codebase for potential attribution issues in AI-generated code.
Detects patterns that may indicate external code sources requiring attribution.

This tool is part of SLATE's self-monitoring system to ensure proper attribution
when AI agents generate code that may inadvertently reproduce external patterns.

Modified: 2026-02-10T12:00:00Z | Author: Claude Opus 4.5 | Change: Initial implementation
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

# Add workspace root to path
WORKSPACE_ROOT = Path(__file__).parent.parent
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))


@dataclass
class AttributionIssue:
    """Represents a potential attribution issue."""
    file_path: str
    line_number: int
    issue_type: str
    description: str
    snippet: str
    severity: str = "info"  # info, warning, error
    suggested_action: str = ""


@dataclass
class AttributionReport:
    """Full attribution analysis report."""
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    files_scanned: int = 0
    issues: list = field(default_factory=list)
    external_references: list = field(default_factory=list)
    ai_attributions: list = field(default_factory=list)
    status: str = "clean"


class AttributionAnalyzer:
    """
    Analyzes codebase for attribution issues.

    Detects:
    - Stack Overflow patterns (common copy-paste signatures)
    - GitHub Gist references
    - Unattributed external URLs
    - Missing AI authorship headers
    - License header issues
    - Known algorithm implementations that need citation
    """

    # Patterns that may indicate external code
    EXTERNAL_PATTERNS = [
        # Stack Overflow signatures
        (r"stackoverflow\.com/\w+/\d+", "stackoverflow", "Stack Overflow reference"),
        (r"//\s*from\s+https?://", "url_comment", "URL in comment (may need attribution)"),
        (r"#\s*from\s+https?://", "url_comment", "URL in comment (may need attribution)"),

        # Code sharing sites
        (r"gist\.github\.com/\w+/\w+", "gist", "GitHub Gist reference"),
        (r"codepen\.io/\w+/pen/\w+", "codepen", "CodePen reference"),
        (r"jsfiddle\.net/\w+", "jsfiddle", "JSFiddle reference"),
        (r"pastebin\.com/\w+", "pastebin", "Pastebin reference"),

        # Common copy-paste indicators
        (r"copied\s+from", "copy_indicator", "Explicit copy indicator"),
        (r"taken\s+from", "copy_indicator", "Explicit copy indicator"),
        (r"borrowed\s+from", "copy_indicator", "Explicit copy indicator"),

        # License headers from other projects
        (r"Copyright\s+\(c\)\s+\d{4}(?!.*Daniel Perry)", "foreign_copyright", "Non-SLATE copyright"),
    ]

    # Known algorithms that should have citations
    ALGORITHM_PATTERNS = [
        (r"0x5f3759df", "fast_inverse_sqrt", "Quake III fast inverse square root"),
        (r"switch\s*\([^)]+\)\s*\{\s*case\s+\d+:\s*do\s*\{", "duffs_device", "Duff's device pattern"),
        (r"xorshift\d*", "xorshift", "XORShift random number generator"),
        (r"mersenne.?twister", "mersenne_twister", "Mersenne Twister RNG"),
        (r"djb2|sdbm.*hash", "hash_algorithm", "Classic hash algorithm"),
    ]

    # Expected AI attribution patterns
    AI_ATTRIBUTION_PATTERNS = [
        r"Author:\s*(Claude|Copilot|Antigravity|Gemini|Ollama)",
        r"Generated\s+(by|with)\s+(Claude|Copilot|Antigravity|slate-coder)",
        r"AI\s+Note:",
        r"Modified:.*\|\s*Author:",
    ]

    # File extensions to scan
    SCANNABLE_EXTENSIONS = {
        ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css",
        ".md", ".json", ".yaml", ".yml", ".sh", ".ps1"
    }

    # Directories to skip
    SKIP_DIRS = {
        ".git", ".venv", "venv", "node_modules", "__pycache__",
        ".pytest_cache", "vendor", "dist", "build", ".slate_index"
    }

    def __init__(self, workspace_root: Optional[Path] = None):
        self.workspace_root = workspace_root or WORKSPACE_ROOT
        self.report = AttributionReport()

    def scan_file(self, file_path: Path) -> list[AttributionIssue]:
        """Scan a single file for attribution issues."""
        issues = []

        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            lines = content.split("\n")
        except Exception as e:
            return [AttributionIssue(
                file_path=str(file_path),
                line_number=0,
                issue_type="read_error",
                description=f"Could not read file: {e}",
                snippet="",
                severity="warning"
            )]

        # Check for external patterns
        for line_num, line in enumerate(lines, 1):
            for pattern, issue_type, description in self.EXTERNAL_PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    issues.append(AttributionIssue(
                        file_path=str(file_path.relative_to(self.workspace_root)),
                        line_number=line_num,
                        issue_type=issue_type,
                        description=description,
                        snippet=line.strip()[:100],
                        severity="warning" if issue_type == "foreign_copyright" else "info",
                        suggested_action="Verify attribution is present or add proper citation"
                    ))

        # Check for algorithm patterns that need citation
        for pattern, algo_type, description in self.ALGORITHM_PATTERNS:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                # Find line number
                line_num = content[:match.start()].count("\n") + 1
                issues.append(AttributionIssue(
                    file_path=str(file_path.relative_to(self.workspace_root)),
                    line_number=line_num,
                    issue_type=f"algorithm_{algo_type}",
                    description=f"Known algorithm: {description}",
                    snippet=match.group(0),
                    severity="info",
                    suggested_action="Ensure original author/source is cited in comments"
                ))

        # Track AI attributions (positive)
        for pattern in self.AI_ATTRIBUTION_PATTERNS:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                line_num = content[:match.start()].count("\n") + 1
                self.report.ai_attributions.append({
                    "file": str(file_path.relative_to(self.workspace_root)),
                    "line": line_num,
                    "attribution": match.group(0)
                })

        return issues

    def scan_directory(self, directory: Optional[Path] = None) -> AttributionReport:
        """Scan entire directory for attribution issues."""
        scan_dir = directory or self.workspace_root

        for file_path in scan_dir.rglob("*"):
            # Skip directories
            if file_path.is_dir():
                continue

            # Skip excluded directories
            if any(skip in file_path.parts for skip in self.SKIP_DIRS):
                continue

            # Only scan relevant extensions
            if file_path.suffix.lower() not in self.SCANNABLE_EXTENSIONS:
                continue

            self.report.files_scanned += 1
            issues = self.scan_file(file_path)
            self.report.issues.extend(issues)

        # Determine overall status
        error_count = sum(1 for i in self.report.issues if i.severity == "error")
        warning_count = sum(1 for i in self.report.issues if i.severity == "warning")

        if error_count > 0:
            self.report.status = "error"
        elif warning_count > 0:
            self.report.status = "warning"
        else:
            self.report.status = "clean"

        return self.report

    def generate_report(self, format: str = "text") -> str:
        """Generate human-readable or JSON report."""
        if format == "json":
            return json.dumps({
                "timestamp": self.report.timestamp,
                "files_scanned": self.report.files_scanned,
                "status": self.report.status,
                "issues": [
                    {
                        "file": i.file_path,
                        "line": i.line_number,
                        "type": i.issue_type,
                        "description": i.description,
                        "severity": i.severity,
                        "snippet": i.snippet,
                        "action": i.suggested_action
                    }
                    for i in self.report.issues
                ],
                "ai_attributions_count": len(self.report.ai_attributions),
                "ai_attributions": self.report.ai_attributions[:20]  # First 20
            }, indent=2)

        # Text format
        lines = [
            "=" * 70,
            "SLATE Attribution Analysis Report",
            f"Generated: {self.report.timestamp}",
            "=" * 70,
            "",
            f"Files Scanned: {self.report.files_scanned}",
            f"Status: {self.report.status.upper()}",
            f"AI Attributions Found: {len(self.report.ai_attributions)}",
            f"Issues Found: {len(self.report.issues)}",
            "",
        ]

        if self.report.issues:
            lines.append("-" * 70)
            lines.append("ISSUES REQUIRING REVIEW:")
            lines.append("-" * 70)

            # Group by severity
            for severity in ["error", "warning", "info"]:
                severity_issues = [i for i in self.report.issues if i.severity == severity]
                if severity_issues:
                    lines.append(f"\n[{severity.upper()}] ({len(severity_issues)} issues)")
                    for issue in severity_issues:
                        lines.append(f"  {issue.file_path}:{issue.line_number}")
                        lines.append(f"    Type: {issue.issue_type}")
                        lines.append(f"    Description: {issue.description}")
                        if issue.snippet:
                            lines.append(f"    Snippet: {issue.snippet[:60]}...")
                        if issue.suggested_action:
                            lines.append(f"    Action: {issue.suggested_action}")
                        lines.append("")
        else:
            lines.append("-" * 70)
            lines.append("No attribution issues found.")
            lines.append("-" * 70)

        if self.report.ai_attributions:
            lines.append("")
            lines.append("-" * 70)
            lines.append(f"AI ATTRIBUTIONS (showing first 10 of {len(self.report.ai_attributions)}):")
            lines.append("-" * 70)
            for attr in self.report.ai_attributions[:10]:
                lines.append(f"  {attr['file']}:{attr['line']} - {attr['attribution']}")

        lines.append("")
        lines.append("=" * 70)
        lines.append("End of Report")
        lines.append("=" * 70)

        return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="SLATE Attribution Analyzer - Scan for potential attribution issues"
    )
    parser.add_argument(
        "--path", "-p",
        type=Path,
        default=WORKSPACE_ROOT,
        help="Path to scan (default: workspace root)"
    )
    parser.add_argument(
        "--format", "-f",
        choices=["text", "json"],
        default="text",
        help="Output format"
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        help="Output file (default: stdout)"
    )
    parser.add_argument(
        "--ci",
        action="store_true",
        help="CI mode - exit with error code if issues found"
    )

    args = parser.parse_args()

    analyzer = AttributionAnalyzer(args.path)
    report = analyzer.scan_directory()
    output = analyzer.generate_report(args.format)

    if args.output:
        args.output.write_text(output)
        print(f"Report written to: {args.output}")
    else:
        print(output)

    # CI mode - exit with error if issues
    if args.ci:
        error_count = sum(1 for i in report.issues if i.severity == "error")
        warning_count = sum(1 for i in report.issues if i.severity == "warning")
        if error_count > 0:
            sys.exit(2)
        elif warning_count > 0:
            sys.exit(1)

    return 0


if __name__ == "__main__":
    sys.exit(main())
