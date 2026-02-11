#!/usr/bin/env python3
"""
SLATE Security Analyzer

Comprehensive security scanning for the SLATE codebase.
Detects potential vulnerabilities in AI-generated and human-written code.

Scans for:
- OWASP Top 10 patterns (injection, XSS, CSRF, etc.)
- Hardcoded secrets and credentials
- Insecure network configurations
- Dangerous code patterns
- Dependency vulnerabilities
- Path traversal risks

Modified: 2026-02-11T12:30:00Z | Author: Claude Opus 4.6 | Change: Expand context-aware false positive filtering (test fixtures, example keys, setup guides)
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
class SecurityIssue:
    """Represents a security vulnerability or risk."""
    file_path: str
    line_number: int
    issue_type: str
    severity: str  # critical, high, medium, low, info
    description: str
    snippet: str
    cwe_id: str = ""  # Common Weakness Enumeration
    remediation: str = ""


@dataclass
class SecurityReport:
    """Full security analysis report."""
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    files_scanned: int = 0
    issues: list = field(default_factory=list)
    summary: dict = field(default_factory=dict)
    status: str = "secure"


class SecurityAnalyzer:
    """
    Comprehensive security analyzer for SLATE codebase.

    Categories:
    - Injection (SQL, Command, Code)
    - XSS (Cross-Site Scripting)
    - Secrets (Hardcoded credentials)
    - Network (Insecure bindings, SSRF)
    - Path Traversal
    - Deserialization
    - Cryptography (Weak algorithms)
    """

    # ─── Injection Patterns ──────────────────────────────────────────────────
    INJECTION_PATTERNS = [
        # SQL Injection
        (r"execute\s*\(\s*[\"'].*%s", "sql_injection", "CWE-89",
         "SQL query with string formatting - use parameterized queries"),
        (r"cursor\.execute\s*\(\s*f[\"']", "sql_injection", "CWE-89",
         "SQL query with f-string - use parameterized queries"),
        (r"\.raw\s*\(\s*[\"'].*\{", "sql_injection", "CWE-89",
         "Django raw SQL with string formatting"),

        # Command Injection
        (r"os\.system\s*\(", "command_injection", "CWE-78",
         "os.system is vulnerable to injection - use subprocess with shell=False"),
        (r"subprocess\.call\s*\([^)]*shell\s*=\s*True", "command_injection", "CWE-78",
         "subprocess with shell=True - use shell=False and pass args as list"),
        (r"subprocess\.Popen\s*\([^)]*shell\s*=\s*True", "command_injection", "CWE-78",
         "Popen with shell=True - use shell=False"),
        (r"eval\s*\(", "code_injection", "CWE-94",
         "eval() executes arbitrary code - avoid if possible"),
        (r"exec\s*\(", "code_injection", "CWE-94",
         "exec() executes arbitrary code - validate input strictly"),
        (r"__import__\s*\(", "code_injection", "CWE-94",
         "__import__ with user input is dangerous"),
    ]

    # ─── XSS Patterns ────────────────────────────────────────────────────────
    XSS_PATTERNS = [
        (r"innerHTML\s*=", "xss", "CWE-79",
         "innerHTML can execute scripts - use textContent or sanitize"),
        (r"document\.write\s*\(", "xss", "CWE-79",
         "document.write can inject scripts - avoid or sanitize"),
        (r"\.html\s*\([^)]*\+", "xss", "CWE-79",
         "jQuery .html() with concatenation - sanitize input"),
        (r"dangerouslySetInnerHTML", "xss", "CWE-79",
         "React dangerouslySetInnerHTML - ensure content is sanitized"),
        (r"v-html\s*=", "xss", "CWE-79",
         "Vue v-html directive - sanitize content first"),
    ]

    # ─── Secrets Patterns ────────────────────────────────────────────────────
    SECRET_PATTERNS = [
        # API Keys (high entropy strings)
        (r"['\"]sk-[a-zA-Z0-9]{32,}['\"]", "hardcoded_secret", "CWE-798",
         "Potential OpenAI API key - use environment variables"),
        (r"['\"]ghp_[a-zA-Z0-9]{36}['\"]", "hardcoded_secret", "CWE-798",
         "GitHub Personal Access Token - use environment variables"),
        (r"['\"]gho_[a-zA-Z0-9]{36}['\"]", "hardcoded_secret", "CWE-798",
         "GitHub OAuth token - use environment variables"),
        (r"['\"]glpat-[a-zA-Z0-9-]{20}['\"]", "hardcoded_secret", "CWE-798",
         "GitLab token - use environment variables"),
        (r"AKIA[0-9A-Z]{16}", "hardcoded_secret", "CWE-798",
         "AWS Access Key ID - use environment variables"),

        # Passwords in code
        (r"password\s*=\s*['\"][^'\"]{4,}['\"]", "hardcoded_password", "CWE-798",
         "Hardcoded password - use environment variables or secrets manager"),
        (r"api_key\s*=\s*['\"][^'\"]{8,}['\"]", "hardcoded_secret", "CWE-798",
         "Hardcoded API key - use environment variables"),
        (r"secret\s*=\s*['\"][^'\"]{8,}['\"]", "hardcoded_secret", "CWE-798",
         "Hardcoded secret - use environment variables"),
        (r"token\s*=\s*['\"][a-zA-Z0-9_-]{20,}['\"]", "hardcoded_secret", "CWE-798",
         "Hardcoded token - use environment variables"),

        # Private keys
        (r"-----BEGIN (RSA |EC |DSA )?PRIVATE KEY-----", "private_key", "CWE-321",
         "Private key in source code - store securely outside repo"),
    ]

    # ─── Network Security ────────────────────────────────────────────────────
    NETWORK_PATTERNS = [
        (r"0\.0\.0\.0", "insecure_binding", "CWE-668",
         "Binding to 0.0.0.0 exposes service to network - use 127.0.0.1"),
        (r"host\s*=\s*['\"]0\.0\.0\.0['\"]", "insecure_binding", "CWE-668",
         "Explicit 0.0.0.0 binding - use 127.0.0.1 for local services"),
        (r"CORS.*\*", "cors_wildcard", "CWE-942",
         "CORS wildcard allows any origin - restrict to specific domains"),
        (r"verify\s*=\s*False", "ssl_verification_disabled", "CWE-295",
         "SSL verification disabled - enable for production"),
        (r"ssl\s*=\s*False", "ssl_disabled", "CWE-319",
         "SSL disabled - use encrypted connections"),
    ]

    # ─── Path Traversal ──────────────────────────────────────────────────────
    PATH_PATTERNS = [
        (r"open\s*\([^)]*\+", "path_traversal", "CWE-22",
         "File open with concatenation - validate/sanitize path"),
        (r"os\.path\.join\s*\([^)]*request", "path_traversal", "CWE-22",
         "Path join with user input - validate path is within allowed directory"),
        (r"send_file\s*\([^)]*\.\.", "path_traversal", "CWE-22",
         "send_file with .. - validate path strictly"),
    ]

    # ─── Deserialization ─────────────────────────────────────────────────────
    DESERIALIZATION_PATTERNS = [
        (r"pickle\.load", "insecure_deserialization", "CWE-502",
         "pickle.load can execute arbitrary code - use safe alternatives"),
        (r"yaml\.load\s*\([^)]*\)", "insecure_deserialization", "CWE-502",
         "yaml.load is unsafe - use yaml.safe_load"),
        (r"marshal\.load", "insecure_deserialization", "CWE-502",
         "marshal.load is unsafe - validate source"),
    ]

    # ─── Weak Cryptography ───────────────────────────────────────────────────
    CRYPTO_PATTERNS = [
        (r"hashlib\.md5\s*\(", "weak_hash", "CWE-328",
         "MD5 is cryptographically weak - use SHA-256 or better"),
        (r"hashlib\.sha1\s*\(", "weak_hash", "CWE-328",
         "SHA1 is deprecated - use SHA-256 or better"),
        (r"DES\s*\(|Blowfish\s*\(", "weak_cipher", "CWE-327",
         "DES/Blowfish are weak - use AES-256"),
        (r"random\.(random|randint|choice)\s*\(", "insecure_random", "CWE-330",
         "random module is not cryptographically secure - use secrets module for security"),
    ]

    # ─── Dangerous Functions ─────────────────────────────────────────────────
    DANGEROUS_PATTERNS = [
        (r"assert\s+[^,]+,", "assert_security", "CWE-617",
         "assert can be disabled with -O flag - use explicit checks"),
        (r"DEBUG\s*=\s*True", "debug_enabled", "CWE-489",
         "Debug mode enabled - disable for production"),
        (r"\.format\([^)]*request", "format_injection", "CWE-134",
         "Format string with user input - use safe string formatting"),
    ]

    # File extensions to scan
    SCANNABLE_EXTENSIONS = {
        ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".php",
        ".rb", ".go", ".java", ".cs", ".yaml", ".yml", ".json"
    }

    # Directories to skip
    SKIP_DIRS = {
        ".git", ".venv", "venv", "node_modules", "__pycache__",
        ".pytest_cache", "vendor", "dist", "build", ".slate_index"
    }

    # Files to skip (known safe or false positives)
    SKIP_FILES = {
        "slate_security_analyzer.py",  # This file
        "action_guard.py",  # Security definitions
    }

    def __init__(self, workspace_root: Optional[Path] = None):
        self.workspace_root = workspace_root or WORKSPACE_ROOT
        self.report = SecurityReport()

    @staticmethod
    def _is_pattern_definition(line: str, pattern: str) -> bool:
        """Check if a line is a security pattern definition rather than actual vulnerable code.

        Reduces false positives by detecting when a match occurs inside:
        - re.compile() calls (pattern definitions)
        - String literals in lists/tuples (block lists)
        - Test assertion strings
        - Documentation/docstring content
        - Comments that weren't caught by the # check (inline comments)
        """
        line_lower = line.lower()
        # Line is defining a regex pattern (security scanners defining their own rules)
        if "re.compile(" in line or "PATTERN" in line.upper():
            return True
        # Line is in a blocked/dangerous patterns list (e.g., BLOCKED_PACKAGES, TYPOSQUAT_PATTERNS)
        if any(kw in line_lower for kw in ["blocked", "banned", "dangerous", "malicious", "typosquat"]):
            return True
        # Line is an assertion in a test
        if line_lower.startswith("assert") or "expected=" in line_lower:
            return True
        # Line is a docstring or triple-quoted string content
        if line.startswith('"""') or line.startswith("'''") or line.startswith('"'):
            if any(kw in line_lower for kw in ["example", "e.g.", "usage", "fix:", "description"]):
                return True
        # Line contains "Blocked pattern:" indicating an ActionGuard definition
        if "blocked pattern" in line_lower or "block list" in line_lower:
            return True
        # Line is a test fixture / self-test tuple (test data containing example secrets)
        if any(kw in line_lower for kw in ["self-test", "self_test", "test_data", "expected_safe"]):
            return True
        # Line is a test case tuple: ("description", "type", "test content", True/False)
        stripped_nows = line.replace(" ", "")
        if stripped_nows.startswith('("') and stripped_nows.rstrip(",").endswith(("True)", "False)")):
            return True
        # Line contains well-known example/placeholder values (AWS example key, 'your-key', etc.)
        if any(kw in line for kw in ["EXAMPLE", "your-key", "your-token", "placeholder", "example.com"]):
            return True
        # Line is part of a user setup guide / documentation string in code
        if any(kw in line_lower for kw in ["set env var", "setup", "guide", "$env:"]):
            return True
        return False

    def scan_file(self, file_path: Path) -> list[SecurityIssue]:
        """Scan a single file for security issues."""
        issues = []

        # Skip this analyzer file to avoid false positives
        if file_path.name in self.SKIP_FILES:
            return []

        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            lines = content.split("\n")
        except Exception as e:
            return [SecurityIssue(
                file_path=str(file_path),
                line_number=0,
                issue_type="read_error",
                severity="info",
                description=f"Could not read file: {e}",
                snippet=""
            )]

        # Collect all patterns
        all_patterns = [
            ("injection", self.INJECTION_PATTERNS, "high"),
            ("xss", self.XSS_PATTERNS, "high"),
            ("secret", self.SECRET_PATTERNS, "critical"),
            ("network", self.NETWORK_PATTERNS, "medium"),
            ("path", self.PATH_PATTERNS, "medium"),
            ("deserialization", self.DESERIALIZATION_PATTERNS, "high"),
            ("crypto", self.CRYPTO_PATTERNS, "medium"),
            ("dangerous", self.DANGEROUS_PATTERNS, "low"),
        ]

        for category, patterns, default_severity in all_patterns:
            for pattern_tuple in patterns:
                pattern, issue_type, cwe_id, remediation = pattern_tuple
                for line_num, line in enumerate(lines, 1):
                    # Skip comments
                    stripped = line.strip()
                    if stripped.startswith("#") or stripped.startswith("//"):
                        continue

                    if re.search(pattern, line, re.IGNORECASE):
                        # Context-aware filtering: skip patterns in string
                        # literals that are clearly security definitions
                        # (e.g., ActionGuard's own block list, test assertions)
                        if self._is_pattern_definition(stripped, pattern):
                            continue

                        # Determine severity
                        severity = default_severity
                        if "secret" in issue_type or "password" in issue_type:
                            severity = "critical"
                        elif "injection" in issue_type:
                            severity = "high"

                        issues.append(SecurityIssue(
                            file_path=str(file_path.relative_to(self.workspace_root)),
                            line_number=line_num,
                            issue_type=issue_type,
                            severity=severity,
                            description=f"{category.upper()}: {issue_type.replace('_', ' ').title()}",
                            snippet=line.strip()[:80],
                            cwe_id=cwe_id,
                            remediation=remediation
                        ))

        return issues

    def scan_directory(self, directory: Optional[Path] = None) -> SecurityReport:
        """Scan entire directory for security issues."""
        scan_dir = directory or self.workspace_root

        for file_path in scan_dir.rglob("*"):
            if file_path.is_dir():
                continue

            if any(skip in file_path.parts for skip in self.SKIP_DIRS):
                continue

            if file_path.suffix.lower() not in self.SCANNABLE_EXTENSIONS:
                continue

            self.report.files_scanned += 1
            issues = self.scan_file(file_path)
            self.report.issues.extend(issues)

        # Generate summary
        self.report.summary = {
            "critical": sum(1 for i in self.report.issues if i.severity == "critical"),
            "high": sum(1 for i in self.report.issues if i.severity == "high"),
            "medium": sum(1 for i in self.report.issues if i.severity == "medium"),
            "low": sum(1 for i in self.report.issues if i.severity == "low"),
            "info": sum(1 for i in self.report.issues if i.severity == "info"),
        }

        # Determine status
        if self.report.summary["critical"] > 0:
            self.report.status = "critical"
        elif self.report.summary["high"] > 0:
            self.report.status = "high_risk"
        elif self.report.summary["medium"] > 0:
            self.report.status = "medium_risk"
        elif self.report.summary["low"] > 0:
            self.report.status = "low_risk"
        else:
            self.report.status = "secure"

        return self.report

    def generate_report(self, format: str = "text") -> str:
        """Generate human-readable or JSON report."""
        if format == "json":
            return json.dumps({
                "timestamp": self.report.timestamp,
                "files_scanned": self.report.files_scanned,
                "status": self.report.status,
                "summary": self.report.summary,
                "issues": [
                    {
                        "file": i.file_path,
                        "line": i.line_number,
                        "type": i.issue_type,
                        "severity": i.severity,
                        "description": i.description,
                        "cwe": i.cwe_id,
                        "remediation": i.remediation,
                        "snippet": i.snippet
                    }
                    for i in self.report.issues
                ]
            }, indent=2)

        # Text format
        lines = [
            "=" * 70,
            "SLATE Security Analysis Report",
            f"Generated: {self.report.timestamp}",
            "=" * 70,
            "",
            f"Files Scanned: {self.report.files_scanned}",
            f"Status: {self.report.status.upper()}",
            "",
            "Summary:",
            f"  Critical: {self.report.summary.get('critical', 0)}",
            f"  High:     {self.report.summary.get('high', 0)}",
            f"  Medium:   {self.report.summary.get('medium', 0)}",
            f"  Low:      {self.report.summary.get('low', 0)}",
            f"  Info:     {self.report.summary.get('info', 0)}",
            "",
        ]

        if self.report.issues:
            lines.append("-" * 70)
            lines.append("SECURITY ISSUES:")
            lines.append("-" * 70)

            for severity in ["critical", "high", "medium", "low", "info"]:
                sev_issues = [i for i in self.report.issues if i.severity == severity]
                if sev_issues:
                    lines.append(f"\n[{severity.upper()}] ({len(sev_issues)} issues)")
                    for issue in sev_issues:
                        lines.append(f"  {issue.file_path}:{issue.line_number}")
                        lines.append(f"    Type: {issue.issue_type} ({issue.cwe_id})")
                        lines.append(f"    Description: {issue.description}")
                        lines.append(f"    Snippet: {issue.snippet}")
                        lines.append(f"    Fix: {issue.remediation}")
                        lines.append("")
        else:
            lines.append("-" * 70)
            lines.append("No security issues found.")
            lines.append("-" * 70)

        lines.append("")
        lines.append("=" * 70)
        lines.append("End of Security Report")
        lines.append("=" * 70)

        return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="SLATE Security Analyzer - Scan for vulnerabilities"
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
        help="CI mode - exit with error code based on severity"
    )
    parser.add_argument(
        "--fail-on",
        choices=["critical", "high", "medium", "low"],
        default="high",
        help="Minimum severity to fail CI (default: high)"
    )

    args = parser.parse_args()

    analyzer = SecurityAnalyzer(args.path)
    report = analyzer.scan_directory()
    output = analyzer.generate_report(args.format)

    if args.output:
        args.output.write_text(output, encoding="utf-8")
        print(f"Report written to: {args.output}")
    else:
        # Handle Unicode characters in output on Windows (cp1252 can't encode all chars)
        try:
            print(output)
        except UnicodeEncodeError:
            sys.stdout.buffer.write(output.encode("utf-8", errors="replace"))
            sys.stdout.buffer.write(b"\n")

    # CI mode
    if args.ci:
        severity_levels = {"critical": 4, "high": 3, "medium": 2, "low": 1}
        fail_level = severity_levels.get(args.fail_on, 3)

        for severity, level in severity_levels.items():
            if level >= fail_level and report.summary.get(severity, 0) > 0:
                sys.exit(level)

    return 0


if __name__ == "__main__":
    sys.exit(main())
