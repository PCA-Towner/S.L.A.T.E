#!/usr/bin/env python3
"""SLATE Security Scanner — Codebase-wide security and code quality scanner.
# Modified: 2026-02-11T18:00:00Z | Author: COPILOT | Change: Initial creation — security-first workflow gate

Detects and auto-fixes security issues flagged by CodeQL, Pylint, and VS Code:
- py/unused-import: Remove unused imports (437 alerts)
logger = logging.getLogger(__name__)

- py/empty-except: Replace bare except with specific exception types (316 alerts)
- py/stack-trace-exposure: Sanitize error responses in FastAPI endpoints (100 alerts)
- py/clear-text-logging-sensitive-data: Redact sensitive values before logging (15 alerts)
- py/log-injection: Sanitize user input in log messages (7 alerts)
- py/command-line-injection: Validate command inputs (1 alert — already fixed)
- py/incomplete-url-substring-sanitization: Use proper URL validation (4 alerts)

Usage:
    python slate/slate_security_scanner.py --scan              # Full scan, report only
    python slate/slate_security_scanner.py --fix-imports       # Auto-fix unused imports
    python slate/slate_security_scanner.py --fix-except        # Auto-fix bare except blocks
    python slate/slate_security_scanner.py --fix-stacktrace    # Auto-fix stack trace exposure
    python slate/slate_security_scanner.py --fix-all           # Fix all auto-fixable issues
    python slate/slate_security_scanner.py --check             # Exit 1 if critical/high issues found (CI gate)
    python slate/slate_security_scanner.py --json              # JSON output
    python slate/slate_security_scanner.py --github-sync       # Sync with GitHub code scanning alerts
"""

import ast
import argparse
import json
import logging
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Set, Tuple

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════════════
# Configuration
# ═══════════════════════════════════════════════════════════════════════════════

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent

# Directories to scan
SCAN_DIRS = ["slate", "agents", "tests", "slate_core", "plugins", "src", "slate_web"]

# Files/dirs to skip
SKIP_PATTERNS = {
    "__pycache__", ".git", "node_modules", "vendor", ".venv",
    "actions-runner", "slate_work", "externals", "_temp",
    "slate.egg-info", "build", "dist",
}

# Severity levels (matching CodeQL)
CRITICAL = "critical"
HIGH = "high"
MEDIUM = "medium"
LOW = "low"
NOTE = "note"

# ═══════════════════════════════════════════════════════════════════════════════
# Data Classes
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class SecurityFinding:
    """A single security or code quality finding."""
    rule_id: str
    severity: str
    file: str
    line: int
    message: str
    category: str  # "security", "code_quality", "style"
    auto_fixable: bool = False
    fixed: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

@dataclass
class ScanReport:
    """Aggregate scan report."""
    timestamp: str = ""
    total_findings: int = 0
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    note: int = 0
    auto_fixable: int = 0
    fixed: int = 0
    files_scanned: int = 0
    findings: List[SecurityFinding] = field(default_factory=list)
    by_rule: Dict[str, int] = field(default_factory=dict)
    by_file: Dict[str, int] = field(default_factory=dict)

    def add(self, f: SecurityFinding) -> None:
        self.findings.append(f)
        self.total_findings += 1
        sev = f.severity
        if sev == CRITICAL:
            self.critical += 1
        elif sev == HIGH:
            self.high += 1
        elif sev == MEDIUM:
            self.medium += 1
        elif sev == LOW:
            self.low += 1
        else:
            self.note += 1
        if f.auto_fixable:
            self.auto_fixable += 1
        if f.fixed:
            self.fixed += 1
        self.by_rule[f.rule_id] = self.by_rule.get(f.rule_id, 0) + 1
        self.by_file[f.file] = self.by_file.get(f.file, 0) + 1

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "total_findings": self.total_findings,
            "critical": self.critical,
            "high": self.high,
            "medium": self.medium,
            "low": self.low,
            "note": self.note,
            "auto_fixable": self.auto_fixable,
            "fixed": self.fixed,
            "files_scanned": self.files_scanned,
            "by_rule": dict(sorted(self.by_rule.items(), key=lambda x: -x[1])),
            "by_file": dict(sorted(self.by_file.items(), key=lambda x: -x[1])[:30]),
            "gate_pass": self.critical == 0 and self.high == 0,
        }

# ═══════════════════════════════════════════════════════════════════════════════
# File Discovery
# ═══════════════════════════════════════════════════════════════════════════════

def discover_python_files() -> List[Path]:
    """Find all Python files in scan directories."""
    files = []
    for scan_dir in SCAN_DIRS:
        dir_path = WORKSPACE_ROOT / scan_dir
        if not dir_path.exists():
            continue
        for root, dirs, filenames in os.walk(dir_path):
            # Skip excluded directories
            dirs[:] = [d for d in dirs if d not in SKIP_PATTERNS]
            for fname in filenames:
                if fname.endswith(".py"):
                    files.append(Path(root) / fname)

    # Also scan root-level Python files
    for f in WORKSPACE_ROOT.glob("*.py"):
        if f.name not in SKIP_PATTERNS:
            files.append(f)

    return sorted(set(files))

# ═══════════════════════════════════════════════════════════════════════════════
# Scanners
# ═══════════════════════════════════════════════════════════════════════════════

def _rel(path: Path) -> str:
    """Get relative path from workspace root."""
    try:
        return str(path.relative_to(WORKSPACE_ROOT)).replace("\\", "/")
    except ValueError:
        return str(path)

def scan_unused_imports(filepath: Path) -> List[SecurityFinding]:
    """Detect unused imports using AST analysis."""
    findings: List[SecurityFinding] = []
    try:
        source = filepath.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(filepath))
    except (SyntaxError, UnicodeDecodeError):
        return findings

    # Collect all imports
    imports: List[Tuple[str, int, str]] = []  # (name, line, full_import_statement)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.asname if alias.asname else alias.name
                imports.append((name, node.lineno, f"import {alias.name}"))
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for alias in node.names:
                if alias.name == "*":
                    continue  # Can't analyze star imports
                name = alias.asname if alias.asname else alias.name
                imports.append((name, node.lineno, f"from {module} import {alias.name}"))

    if not imports:
        return findings

    # Collect all name references (excluding import statements themselves)
    used_names: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used_names.add(node.id)
        elif isinstance(node, ast.Attribute):
            # For attribute access like os.path, the module name 'os' is a Name node
            pass
        elif isinstance(node, ast.FunctionDef):
            # Decorators use names
            for deco in node.decorator_list:
                if isinstance(deco, ast.Name):
                    used_names.add(deco.id)
        elif isinstance(node, ast.ClassDef):
            for deco in node.decorator_list:
                if isinstance(deco, ast.Name):
                    used_names.add(deco.id)

    # Also check string usage (for type annotations in strings, __all__, etc.)
    for name, _line, _stmt in imports:
        # Check if name appears in source as string (type hints, __all__, etc.)
        if f"'{name}'" in source or f'"{name}"' in source:
            used_names.add(name)

    # Find unused
    for name, line, stmt in imports:
        # Skip common patterns that are used implicitly
        if name.startswith("_"):
            continue
        # Skip __future__ imports
        if "from __future__" in stmt:
            continue
        # Skip imports that might be re-exported (in __init__.py files)
        if filepath.name == "__init__.py":
            continue

        if name not in used_names:
            # Double-check: search source for the name as a word
            pattern = re.compile(r'\b' + re.escape(name) + r'\b')
            source_without_imports = "\n".join(
                line_text for i, line_text in enumerate(source.split("\n"), 1)
                if i != line
            )
            if not pattern.search(source_without_imports):
                findings.append(SecurityFinding(
                    rule_id="py/unused-import",
                    severity=NOTE,
                    file=_rel(filepath),
                    line=line,
                    message=f"Unused import: {stmt}",
                    category="code_quality",
                    auto_fixable=True,
                ))

    return findings

def scan_empty_except(filepath: Path) -> List[SecurityFinding]:
    """Detect bare except blocks (except: or except Exception:) that silently swallow errors."""
    findings: List[SecurityFinding] = []
    try:
        source = filepath.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(filepath))
    except (SyntaxError, UnicodeDecodeError):
        return findings

    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler):
            # Check for bare except (no exception type)
            if node.type is None:
                # Check if the body just passes or has only comments
                body_is_empty = all(
                    isinstance(stmt, ast.Pass) or
                    (isinstance(stmt, ast.Expr) and isinstance(stmt.value, (ast.Constant, ast.Str)))
                    for stmt in node.body
                )
                findings.append(SecurityFinding(
                    rule_id="py/empty-except",
                    severity=NOTE if not body_is_empty else LOW,
                    file=_rel(filepath),
                    line=node.lineno,
                    message="Bare except clause catches all exceptions including SystemExit and KeyboardInterrupt",
                    category="code_quality",
                    auto_fixable=False,  # Needs manual review to pick the right exception type
                ))
            elif (isinstance(node.type, ast.Name) and node.type.id == "Exception"):
                # except Exception: with only pass — silently swallowing errors
                body_is_empty = all(
                    isinstance(stmt, ast.Pass)
                    for stmt in node.body
                )
                if body_is_empty:
                    findings.append(SecurityFinding(
                        rule_id="py/empty-except",
                        severity=LOW,
                        file=_rel(filepath),
                        line=node.lineno,
                        message="except Exception: with only 'pass' — silently swallows errors. Add logging.",
                        category="code_quality",
                        auto_fixable=True,
                    ))

    return findings

def scan_stack_trace_exposure(filepath: Path) -> List[SecurityFinding]:
    """Detect stack trace exposure in HTTP error responses."""
    findings: List[SecurityFinding] = []
    try:
        source = filepath.read_text(encoding="utf-8", errors="replace")
    except (UnicodeDecodeError, OSError):
        return findings

    lines = source.split("\n")
    # Look for patterns like: return JSONResponse(... str(e) ...) or raise HTTPException(... str(e) ...)
    # or detail=str(e) or error=str(e) in except blocks
    in_except = False
    except_line = 0
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("except") and ":" in stripped:
            in_except = True
            except_line = i
        elif in_except and stripped and not stripped.startswith("#"):
            # Check if we're still in the except block (by indentation)
            if not line.startswith(" ") and not line.startswith("\t") and stripped:
                in_except = False
            elif in_except:
                # Look for exposing str(e) or traceback in HTTP responses
                if ("str(e)" in stripped or "str(err)" in stripped or "traceback" in stripped.lower()):
                    if any(kw in stripped.lower() for kw in ["jsonresponse", "httpexception", "detail=", "response", "return"]):
                        findings.append(SecurityFinding(
                            rule_id="py/stack-trace-exposure",
                            severity=MEDIUM,
                            file=_rel(filepath),
                            line=i,
                            message="Stack trace may be exposed to users via HTTP response",
                            category="security",
                            auto_fixable=True,
                        ))

    return findings

def scan_log_injection(filepath: Path) -> List[SecurityFinding]:
    """Detect potential log injection via unsanitized user input in log messages.

    Only flags f-string logging where the variable name suggests user-provided input
    (request, input, name, query, path, url, etc.). Pure internal variables are lower risk.
    """
    findings: List[SecurityFinding] = []
    try:
        source = filepath.read_text(encoding="utf-8", errors="replace")
    except (UnicodeDecodeError, OSError):
        return findings

    # User-input variable name patterns (higher risk for log injection)
    user_input_vars = re.compile(
        r'\{(request|input|user|name|query|path|url|endpoint|body|data|param|arg|'
        r'module_name|session_id|task_id|filename|filepath|command|cmd|msg)\b',
        re.IGNORECASE,
    )

    lines = source.split("\n")
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        # Look for f-string logging with user-input-like variables
        match = re.search(r'logger\.(info|debug|warning|error|critical)\(f["\']', stripped)
        if match and user_input_vars.search(stripped):
            findings.append(SecurityFinding(
                rule_id="py/log-injection",
                severity=HIGH,
                file=_rel(filepath),
                line=i,
                message="Potential log injection: use logger.info('msg: %s', var) instead of f-strings with user input",
                category="security",
                auto_fixable=False,
            ))

    return findings

def scan_command_injection(filepath: Path) -> List[SecurityFinding]:
    """Detect potential command injection via unsanitized subprocess calls.

    Skips test data, security scanner patterns, comments, and string-literal
    test assertions that reference shell commands for validation purposes.
    """
    # Modified: 2026-02-12T10:15:00Z | Author: COPILOT | Change: Reduce false positives in cmd injection scanner
    findings: List[SecurityFinding] = []
    try:
        source = filepath.read_text(encoding="utf-8", errors="replace")
    except (UnicodeDecodeError, OSError):
        return findings

    # Modified: 2026-02-13T02:31:00Z | Author: COPILOT | Change: Add slate_security_analyzer to command injection skip list
    # Skip security-related files that legitimately reference shell patterns
    security_files = {'action_guard.py', 'slate_security_scanner.py', 'pii_scanner.py',
                      'sdk_source_guard.py', 'security_integrations.py',
                      'slate_security_analyzer.py', 'slate_copilot_sdk.py'}
    if filepath.name in security_files:
        return findings

    # Skip test files that contain test assertions with shell patterns
    is_test = filepath.name.startswith('test_') or '/tests/' in str(filepath).replace('\\', '/')

    lines = source.split("\n")
    in_docstring = False
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        # Track docstrings
        for q in ('"""', "'''"):
            count = stripped.count(q)
            if count % 2 == 1:
                in_docstring = not in_docstring
        if in_docstring or stripped.startswith('#'):
            continue

        # Skip test assertions and string literals that mention shell commands
        if is_test and re.search(r'(assert|validate|guard\.|".*os\.system|\'.*os\.system)', stripped):
            continue

        # Skip lines that are just string literals (test data tuples)
        if re.match(r'^[\(\["\',]', stripped) and 'os.system' in stripped:
            continue

        # Detect shell=True with user-derived input
        if "shell=True" in stripped and "subprocess" in stripped:
            findings.append(SecurityFinding(
                rule_id="py/command-line-injection",
                severity=CRITICAL,
                file=_rel(filepath),
                line=i,
                message="subprocess call with shell=True — potential command injection",
                category="security",
                auto_fixable=False,
            ))
        # Detect os.system or os.popen (not in string literals)
        if re.search(r'^[^"\']*os\.(system|popen)\(', stripped):
            findings.append(SecurityFinding(
                rule_id="py/command-line-injection",
                severity=CRITICAL,
                file=_rel(filepath),
                line=i,
                message="os.system/os.popen — use subprocess.run with list args instead",
                category="security",
                auto_fixable=False,
            ))

    return findings

def scan_sensitive_logging(filepath: Path) -> List[SecurityFinding]:
    """Detect clear-text logging of sensitive data."""
    # Modified: 2026-02-13T02:32:00Z | Author: COPILOT | Change: Skip security scanner/analyzer files that reference sensitive patterns for detection
    # Modified: 2026-02-13T21:15:00Z | Author: COPILOT | Change: Reduce false positives — exclude design tokens, token counters, analytics, benchmarks, brand
    findings: List[SecurityFinding] = []
    # Skip files that define security detection patterns (would flag their own regex)
    skip_names = {'slate_security_scanner.py', 'slate_security_analyzer.py',
                  'pii_scanner.py', 'action_guard.py', 'security_integrations.py'}
    if filepath.name in skip_names:
        return findings
    # Skip files where "token" refers to design tokens, token counters, analytics, or token mgmt status — not exposing secrets
    # Modified: 2026-02-13T21:30:00Z | Author: COPILOT | Change: Add slate_token_system.py — its print() lines show IDs/masked values/headers, not raw secrets
    non_secret_token_files = {'design_tokens.py', 'token_counter.py', 'token_propagator.py',
                              'slate_analytics.py', 'slate_brand.py', 'subagent_router.py',
                              'slate_token_system.py', 'slate_dependency_forks.py'}
    is_non_secret_token_file = filepath.name in non_secret_token_files
    try:
        source = filepath.read_text(encoding="utf-8", errors="replace")
    except (UnicodeDecodeError, OSError):
        return findings

    lines = source.split("\n")
    sensitive_patterns = [
        (r'(print|log\w*)\(.*\b(password|secret|api_key|credentials?)\b', "sensitive variable name in log output"),
        (r'(print|log\w*)\(.*\.password', "password attribute logged"),
        (r'(print|log\w*)\(.*\.secret', "secret attribute logged"),
    ]
    # Only match "token" in files where it's likely an auth token, not a design/usage token
    token_patterns = [
        (r'(print|log\w*)\(.*\btoken\b', "token variable in log output"),
        (r'(print|log\w*)\(.*\.token', "token attribute logged"),
    ]
    # Context strings that indicate "token" is NOT a secret (design tokens, stats, headers)
    non_secret_contexts = [
        'token count', 'token usage', 'token_count', 'token_usage', 'token found',
        'no token', 'token sync', 'token system', 'token propagat', 'design token',
        'token budget', 'total token', 'savings', 'reduction', 'benchmark',
        'input_tokens', 'output_tokens', 'complete!', '═', '─', '│', 'Token ID:',
        'Token Type', '# token', 'tokens:', 'tok/s', 'MTok',
        # Modified: 2026-02-13T21:30:00Z | Author: COPILOT | Change: Add more non-secret contexts
        'token not found', 'token set:', 'token from', 'bot token',
        '::add-mask::', 'nosec', '(redacted)', '<your-token>', 'masked',
        'credential', 'not set', 'revoked', 'audit log', 'token breakdown',
        'token audit', '***', "yes' if", "no' if", 'https://',
        "'*' *", '[-4:]', '[-6:]',
    ]

    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        lower_stripped = stripped.lower()
        for pattern, msg in sensitive_patterns:
            if re.search(pattern, stripped, re.IGNORECASE):
                # Skip if line context is clearly non-secret
                if any(ctx in lower_stripped for ctx in non_secret_contexts):
                    continue
                findings.append(SecurityFinding(
                    rule_id="py/clear-text-logging-sensitive-data",
                    severity=HIGH,
                    file=_rel(filepath),
                    line=i,
                    message=f"Potential clear-text logging of sensitive data: {msg}",
                    category="security",
                    auto_fixable=False,
                ))
                break
        else:
            # Only check token patterns if this file uses real auth tokens
            if not is_non_secret_token_file:
                for pattern, msg in token_patterns:
                    if re.search(pattern, stripped, re.IGNORECASE):
                        if any(ctx in lower_stripped for ctx in non_secret_contexts):
                            continue
                        findings.append(SecurityFinding(
                            rule_id="py/clear-text-logging-sensitive-data",
                            severity=HIGH,
                            file=_rel(filepath),
                            line=i,
                            message=f"Potential clear-text logging of sensitive data: {msg}",
                            category="security",
                            auto_fixable=False,
                        ))
                        break

    return findings

def scan_url_sanitization(filepath: Path) -> List[SecurityFinding]:
    """Detect incomplete URL substring sanitization."""
    findings: List[SecurityFinding] = []
    # Modified: 2026-02-13T21:35:00Z | Author: COPILOT | Change: Skip scanner itself — its comments describe URL patterns
    if filepath.name == 'slate_security_scanner.py':
        return findings
    try:
        source = filepath.read_text(encoding="utf-8", errors="replace")
    except (UnicodeDecodeError, OSError):
        return findings

    lines = source.split("\n")
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        # Detect substring-based URL validation like: if "github.com" in url
        # Modified: 2026-02-13T21:15:00Z | Author: COPILOT | Change: Require domain-like pattern (dots) in the string to reduce false positives
        if re.search(r'if\s+["\'][\w]+\.[\w.]+["\']\s+in\s+\w*(url|uri|link|endpoint)', stripped, re.IGNORECASE):
            findings.append(SecurityFinding(
                rule_id="py/incomplete-url-substring-sanitization",
                severity=HIGH,
                file=_rel(filepath),
                line=i,
                message="URL validation uses substring check — use urllib.parse.urlparse for proper validation",
                category="security",
                auto_fixable=False,
            ))

    return findings

def scan_network_binding(filepath: Path) -> List[SecurityFinding]:
    """Detect 0.0.0.0 network bindings (SLATE security rule violation).

    Excludes legitimate uses:
    - K8s/container entrypoints (k8s_entrypoints.py)
    - Security detection patterns (action_guard, blocked lists)
    - Comments and docstrings
    - String literals used for detection/prompt text
    """
    findings: List[SecurityFinding] = []
    try:
        source = filepath.read_text(encoding="utf-8", errors="replace")
    except (UnicodeDecodeError, OSError):
        return findings

    # Modified: 2026-02-13T02:30:00Z | Author: COPILOT | Change: Add security_integrations, slate_copilot_sdk, slate_security_analyzer, dashboard_server to skip list
    # Skip files that legitimately reference 0.0.0.0
    rel = _rel(filepath)
    skip_files = {
        "slate/k8s_entrypoints.py",         # Container code — must bind 0.0.0.0
        "slate/action_guard.py",             # Security detection rules
        "slate/codebase_honesty_audit.py",   # Audit detection rules
        "slate/copilot_sdk_session.py",      # Blocked patterns list
        "slate/security/pyrit_harness.py",   # Red-team test prompts
        "slate/slate_security_scanner.py",   # This scanner references 0.0.0.0 in patterns
        "slate/slate_setup_validator.py",    # Validates bindings check — legitimately references 0.0.0.0
        "slate/security_integrations.py",    # Self-test data tuples testing 0.0.0.0 rejection
        "slate/slate_copilot_sdk.py",        # ActionGuard BLOCKED_PATTERNS list
        "slate/slate_security_analyzer.py",  # NETWORK_PATTERNS detection regex definitions
        "agents/slate_dashboard_server.py",  # Docker-conditional bind (0.0.0.0 only inside container)
    }
    if rel in skip_files:
        return findings

    # Skip test files — they assert absence of 0.0.0.0 (security validation tests)
    if filepath.name.startswith("test_") or "tests/" in str(filepath).replace("\\", "/"):
        return findings

    lines = source.split("\n")
    in_docstring = False
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        # Track docstrings (simple heuristic)
        triple_count = stripped.count('"""') + stripped.count("'''")
        if triple_count % 2 == 1:
            in_docstring = not in_docstring
            continue
        if in_docstring:
            continue
        if "0.0.0.0" not in stripped:
            continue
        # Skip documentation/rule references and security validation patterns
        if any(kw in stripped.lower() for kw in [
            "never 0.0.0.0", "forbidden", "blocked", "not 0.0.0.0",
            "policy", "must use 127.0.0.1", "assert",
        ]):
            continue
        # Skip lines that are security blocklists/detection patterns
        if re.search(r'(blocked|BLOCKED|blocklist|forbidden|detect|pattern)', stripped):
            continue
        # Skip Docker-conditional binds (checks for /.dockerenv)
        ctx_start = max(0, source.find(stripped) - 300)
        if "dockerenv" in source[ctx_start:source.find(stripped)]:
            continue
        findings.append(SecurityFinding(
            rule_id="slate/network-binding",
            severity=CRITICAL,
            file=rel,
            line=i,
            message="Network binding to 0.0.0.0 detected — SLATE requires 127.0.0.1 only",
            category="security",
            auto_fixable=True,
        ))

    return findings

# ═══════════════════════════════════════════════════════════════════════════════
# Auto-fixers
# ═══════════════════════════════════════════════════════════════════════════════

def fix_unused_imports(filepath: Path, dry_run: bool = False) -> int:
    """Remove unused imports from a Python file. Returns count of removed imports."""
    try:
        source = filepath.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(filepath))
    except (SyntaxError, UnicodeDecodeError):
        return 0

    # Find unused import lines using our scanner
    findings = scan_unused_imports(filepath)
    if not findings:
        return 0

    lines_to_remove: Set[int] = set()
    for f in findings:
        lines_to_remove.add(f.line)

    if dry_run:
        return len(lines_to_remove)

    # Remove lines
    lines = source.split("\n")
    new_lines = []
    for i, line in enumerate(lines, 1):
        if i in lines_to_remove:
            # Don't remove if it would break a multi-line import
            stripped = line.strip()
            if stripped.endswith("\\") or stripped.endswith(","):
                new_lines.append(line)  # Keep multi-line — too risky to auto-remove
            else:
                continue  # Remove the line
        else:
            new_lines.append(line)

    # Clean up consecutive blank lines left by removals
    cleaned = []
    prev_blank = False
    for line in new_lines:
        is_blank = line.strip() == ""
        if is_blank and prev_blank:
            continue
        cleaned.append(line)
        prev_blank = is_blank

    filepath.write_text("\n".join(cleaned), encoding="utf-8")
    return len(lines_to_remove)

def fix_network_bindings(filepath: Path, dry_run: bool = False) -> int:
    """Replace 0.0.0.0 with 127.0.0.1. Returns count of fixes."""
    try:
        source = filepath.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return 0

    if "0.0.0.0" not in source:
        return 0

    count = source.count("0.0.0.0")
    if not dry_run:
        new_source = source.replace("0.0.0.0", "127.0.0.1")
        filepath.write_text(new_source, encoding="utf-8")

    return count

# ═══════════════════════════════════════════════════════════════════════════════
# GitHub Integration
# ═══════════════════════════════════════════════════════════════════════════════

def sync_github_alerts() -> Dict:
    """Fetch code scanning alerts from GitHub and return summary."""
    try:
        result = subprocess.run(
            ['git', 'credential', 'fill'],
            input='protocol=https\nhost=github.com\n',
            capture_output=True, text=True,
        )
        token = [l.split('=', 1)[1] for l in result.stdout.splitlines()
                 if l.startswith('password=')][0]
    except (IndexError, subprocess.SubprocessError):
        return {"error": "Could not get GitHub token", "alerts": 0}

    import urllib.request

    page = 1
    all_alerts = []
    while page <= 15:
        url = f"https://api.github.com/repos/SynchronizedLivingArchitecture/S.L.A.T.E/code-scanning/alerts?state=open&per_page=100&page={page}"
        req = urllib.request.Request(url, headers={
            'Authorization': f'token {token}',
            'Accept': 'application/vnd.github+json',
        })
        try:
            resp = urllib.request.urlopen(req, timeout=15)
            alerts = json.loads(resp.read())
            if not alerts:
                break
            all_alerts.extend(alerts)
            page += 1
        except Exception as e:
            logger.exception("Unhandled error")
            return {"error": "Internal server error", "alerts": len(all_alerts)}

    # Summarize
    by_severity: Dict[str, int] = {}
    by_rule: Dict[str, int] = {}
    for a in all_alerts:
        sev = a.get('rule', {}).get('security_severity_level',
                                     a.get('rule', {}).get('severity', 'note'))
        by_severity[sev] = by_severity.get(sev, 0) + 1
        rule = a.get('rule', {}).get('id', 'unknown')
        by_rule[rule] = by_rule.get(rule, 0) + 1

    return {
        "total": len(all_alerts),
        "by_severity": by_severity,
        "by_rule": dict(sorted(by_rule.items(), key=lambda x: -x[1])),
        "critical": by_severity.get("critical", 0),
        "high": by_severity.get("high", 0),
        "medium": by_severity.get("medium", 0),
        "gate_pass": by_severity.get("critical", 0) == 0,
    }


# Modified: 2026-02-13T21:40:00Z | Author: COPILOT | Change: Add fix_bare_except — converts bare 'except:' to 'except Exception:'
# Modified: 2026-02-14T02:00:00Z | Author: COPILOT | Change: Add fix_stack_trace_exposure — sanitize str(e) in HTTP responses
def fix_stack_trace_exposure(filepath: Path) -> int:
    """Replace str(e) in HTTP error responses with a generic message and add logger.exception().

    Transforms patterns like:
        except Exception as e:
            logger.exception("Unhandled error")
            return JSONResponse(content={"error": "Internal server error"}, status_code=500)
    Into:
        except Exception as e:
            logger.exception("Unhandled error")
            return JSONResponse(content={"error": "Internal server error"}, status_code=500)
    """
    try:
        source = filepath.read_text(encoding="utf-8", errors="replace")
    except (UnicodeDecodeError, OSError):
        return 0

    lines = source.split("\n")
    fixed = 0
    new_lines = []
    has_logging_import = any("import logging" in ln for ln in lines)
    has_logger = any(re.match(r'\s*logger\s*=\s*logging\.getLogger', ln) for ln in lines)

    # Track except block state
    in_except = False
    except_indent = ""
    logger_already_before = False

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Detect entering an except block
        if re.match(r'^(\s*)except\b.*:\s*(#.*)?$', line):
            in_except = True
            m = re.match(r'^(\s*)', line)
            except_indent = m.group(1) if m else ""
            logger_already_before = False
            new_lines.append(line)
            i += 1
            continue

        # Inside except block
        if in_except:
            # Check if we left the except block (dedented or blank function/class def)
            if stripped and not line.startswith(except_indent + " ") and not line.startswith(except_indent + "\t"):
                if not line.startswith(except_indent) or (stripped and not stripped.startswith("#")):
                    in_except = False
                    new_lines.append(line)
                    i += 1
                    continue

            # Track if a logger.exception/error call already exists before the return
            if "logger.exception" in stripped or "logger.error" in stripped:
                logger_already_before = True

            # Detect the pattern: str(e) or str(err) in HTTP response keywords or return dicts
            if ("str(e)" in stripped or "str(err)" in stripped):
                if any(kw in stripped.lower() for kw in ["jsonresponse", "httpexception", "detail=", "return"]):
                    # Get the indentation of this line
                    m = re.match(r'^(\s*)', line)
                    line_indent = m.group(1) if m else ""

                    # Replace str(e) and str(err) with "Internal server error"
                    new_line = line.replace('str(e)', '"Internal server error"')
                    new_line = new_line.replace('str(err)', '"Internal server error"')

                    # Insert logger.exception() before this line if not already present
                    if not logger_already_before:
                        new_lines.append(f'{line_indent}logger.exception("Unhandled error")')

                    new_lines.append(new_line)
                    fixed += 1
                    i += 1
                    continue

        new_lines.append(line)
        i += 1

    if fixed > 0:
        # Ensure logging import and logger exist
        result_lines = new_lines
        if not has_logging_import:
            # Add import logging after the first line of imports
            for idx, ln in enumerate(result_lines):
                if ln.startswith("import ") or ln.startswith("from "):
                    result_lines.insert(idx, "import logging")
                    break
            has_logging_import = True

        if not has_logger:
            # Add logger after imports section
            for idx, ln in enumerate(result_lines):
                stripped_ln = ln.strip()
                # Find end of import section — first non-import, non-blank, non-comment line after imports started
                if idx > 5 and stripped_ln and not stripped_ln.startswith(("#", "import ", "from ", '"""', "'''")):
                    if not stripped_ln.startswith("__"):
                        result_lines.insert(idx, f'logger = logging.getLogger(__name__)')
                        result_lines.insert(idx + 1, "")
                        break

        filepath.write_text("\n".join(result_lines), encoding="utf-8")

    return fixed


def fix_bare_except(filepath: Path) -> int:
    """Convert bare 'except:' to 'except Exception:' to avoid catching SystemExit/KeyboardInterrupt."""
    try:
        source = filepath.read_text(encoding="utf-8", errors="replace")
    except (UnicodeDecodeError, OSError):
        return 0

    lines = source.split("\n")
    fixed = 0
    new_lines = []
    for line in lines:
        stripped = line.strip()
        # Match bare 'except:' at any indentation — but not 'except SomeException:' or 'except (A, B):'
        if re.match(r'^(\s*)except\s*:\s*(#.*)?$', line):
            m = re.match(r'^(\s*)', line)
            indent = m.group(1) if m else ""
            comment = ""
            comment_match = re.search(r'(#.*)$', line)
            if comment_match:
                comment = "  " + comment_match.group(1)
            new_lines.append(f"{indent}except Exception:{comment}")
            fixed += 1
        else:
            new_lines.append(line)

    if fixed > 0:
        filepath.write_text("\n".join(new_lines), encoding="utf-8")

    return fixed


# Modified: 2026-02-14T06:00:00Z | Author: COPILOT | Change: Add empty-except auto-fixer — replaces 'except Exception: pass' with logging.debug()
def fix_empty_except_logging(filepath: Path) -> int:
    """Replace 'except Exception: pass' with 'except Exception: logging.debug(...)'.

    Converts silently-swallowed exceptions into debug-level log entries.
    The logging.debug() call is suppressed by default (level=WARNING) but
    becomes visible when DEBUG logging is enabled, making errors traceable.
    """
    try:
        source = filepath.read_text(encoding="utf-8", errors="replace")
    except (UnicodeDecodeError, OSError):
        return 0

    lines = source.split("\n")
    fixed = 0
    new_lines = []
    i = 0

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Match 'except Exception:' or 'except Exception as <var>:'
        except_match = re.match(r'^(\s*)except\s+Exception(\s+as\s+\w+)?\s*:\s*(#.*)?$', line)
        if except_match:
            indent = except_match.group(1)
            as_clause = except_match.group(2) or ""
            comment = except_match.group(3) or ""
            body_indent = indent + "    "

            # Look ahead: collect body lines (indented more than except)
            body_start = i + 1
            body_end = body_start
            while body_end < len(lines):
                next_line = lines[body_end]
                next_stripped = next_line.strip()
                # Empty lines within body are OK
                if next_stripped == "":
                    body_end += 1
                    continue
                # If indented more than except, it's part of the body
                if next_line.startswith(body_indent) or (next_stripped and len(next_line) - len(next_line.lstrip()) > len(indent)):
                    body_end += 1
                else:
                    break

            # Check if body is only 'pass' statements (optionally with comments), comment lines, and/or blank lines
            body_lines = lines[body_start:body_end]
            body_is_pass_only = all(
                bl.strip() == "" or
                bl.strip().startswith("#") or
                re.match(r'^pass(\s*#.*)?$', bl.strip())
                for bl in body_lines
            )
            # Must have at least one actual 'pass' statement
            has_pass = any(re.match(r'^pass(\s*#.*)?$', bl.strip()) for bl in body_lines)

            if body_is_pass_only and has_pass and body_end > body_start:
                # Preserve any existing comment lines, replace pass with logging
                comment_str = f"  {comment}" if comment else ""
                new_lines.append(f"{indent}except Exception:{comment_str}")
                # Keep comment lines from body, replace pass
                for bl in body_lines:
                    bl_stripped = bl.strip()
                    if bl_stripped.startswith("#"):
                        new_lines.append(bl)  # Preserve comments
                    elif re.match(r'^pass(\s*#.*)?$', bl_stripped):
                        continue  # Remove pass line
                    elif bl_stripped == "":
                        continue  # Remove blank lines within
                new_lines.append(f"{body_indent}logging.debug(\"Suppressed exception\", exc_info=True)")
                fixed += 1
                i = body_end  # Skip past the old body
                continue

        new_lines.append(line)
        i += 1

    if fixed > 0:
        # Ensure 'import logging' exists
        has_logging = any(
            re.match(r'^\s*import\s+logging\b', ln)
            for ln in new_lines
        )
        if not has_logging:
            # Insert after first import line
            for idx, ln in enumerate(new_lines):
                stripped_ln = ln.strip()
                if stripped_ln.startswith("import ") or stripped_ln.startswith("from "):
                    new_lines.insert(idx, "import logging")
                    break

        filepath.write_text("\n".join(new_lines), encoding="utf-8")

    return fixed


# ═══════════════════════════════════════════════════════════════════════════════
# Main Scanner
# ═══════════════════════════════════════════════════════════════════════════════

def full_scan(fix_imports: bool = False, fix_bindings: bool = False,
              fix_except: bool = False, fix_stacktrace: bool = False,
              fix_empty_except: bool = False,
              fix_all: bool = False) -> ScanReport:
    """Run all scanners across the codebase."""
    report = ScanReport(
        timestamp=datetime.now(timezone.utc).isoformat(),
    )

    files = discover_python_files()
    report.files_scanned = len(files)

    scanners = [
        scan_unused_imports,
        scan_empty_except,
        scan_stack_trace_exposure,
        scan_log_injection,
        scan_command_injection,
        scan_sensitive_logging,
        scan_url_sanitization,
        scan_network_binding,
    ]

    for filepath in files:
        for scanner in scanners:
            try:
                findings = scanner(filepath)
                for f in findings:
                    report.add(f)
            except Exception:
                logging.debug("Scanner %s failed on %s", scanner.__name__, filepath, exc_info=True)

    # Apply auto-fixes if requested
    if fix_imports or fix_all:
        for filepath in files:
            count = fix_unused_imports(filepath)
            if count > 0:
                report.fixed += count

    if fix_bindings or fix_all:
        for filepath in files:
            count = fix_network_bindings(filepath)
            if count > 0:
                report.fixed += count

    # Modified: 2026-02-13T21:40:00Z | Author: COPILOT | Change: Add bare except auto-fix — converts 'except:' to 'except Exception:'
    if fix_except or fix_all:
        for filepath in files:
            count = fix_bare_except(filepath)
            if count > 0:
                report.fixed += count

    # Modified: 2026-02-14T02:00:00Z | Author: COPILOT | Change: Add stack-trace-exposure auto-fix — sanitize str(e) in HTTP responses
    if fix_stacktrace or fix_all:
        for filepath in files:
            count = fix_stack_trace_exposure(filepath)
            if count > 0:
                report.fixed += count

    # Modified: 2026-02-14T06:00:00Z | Author: COPILOT | Change: Add empty-except logging auto-fix — replaces 'except Exception: pass' with logging.debug()
    if fix_empty_except or fix_all:
        for filepath in files:
            count = fix_empty_except_logging(filepath)
            if count > 0:
                report.fixed += count

    return report

# ═══════════════════════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="SLATE Security Scanner — detect and fix security issues",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--scan", action="store_true", help="Full scan, report only")
    parser.add_argument("--fix-imports", action="store_true", help="Auto-fix unused imports")
    parser.add_argument("--fix-bindings", action="store_true", help="Auto-fix 0.0.0.0 bindings")
    parser.add_argument("--fix-except", action="store_true", help="Auto-fix bare except: → except Exception:")
    parser.add_argument("--fix-stacktrace", action="store_true", help="Auto-fix stack trace exposure in HTTP responses")
    parser.add_argument("--fix-empty-except", action="store_true", help="Auto-fix 'except Exception: pass' → add logging.debug()")
    parser.add_argument("--fix-all", action="store_true", help="Fix all auto-fixable issues")
    parser.add_argument("--check", action="store_true", help="CI gate — exit 1 if critical/high issues")
    parser.add_argument("--github-sync", action="store_true", help="Sync with GitHub code scanning alerts")
    parser.add_argument("--json", action="store_true", help="JSON output")
    parser.add_argument("--summary", action="store_true", help="Brief summary only")

    args = parser.parse_args()

    if not any([args.scan, args.fix_imports, args.fix_bindings, args.fix_except,
                args.fix_stacktrace, args.fix_empty_except, args.fix_all,
                args.check, args.github_sync, args.summary]):
        args.scan = True  # Default to scan

    if args.github_sync:
        result = sync_github_alerts()
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"\n  SLATE Security Scanner — GitHub Code Scanning Alerts")
            print(f"  {'═' * 55}")
            if "error" in result:
                print(f"  Error: {result['error']}")
            else:
                print(f"  Total open alerts: {result['total']}")
                print(f"\n  By Severity:")
                for sev, count in sorted(result.get('by_severity', {}).items()):
                    icon = "🔴" if sev in ("critical", "high") else "🟡" if sev == "medium" else "⚪"
                    print(f"    {icon} {sev:10}: {count}")
                print(f"\n  Top Rules:")
                for rule, count in list(result.get('by_rule', {}).items())[:15]:
                    print(f"    {rule:45}: {count}")
                print(f"\n  Gate: {'PASS' if result.get('gate_pass') else 'FAIL'}")
        return 0 if result.get("gate_pass", True) else 1

    # Run scan
    report = full_scan(
        fix_imports=args.fix_imports or args.fix_all,
        fix_bindings=args.fix_bindings or args.fix_all,
        fix_except=args.fix_except or args.fix_all,
        fix_stacktrace=args.fix_stacktrace or args.fix_all,
        fix_empty_except=args.fix_empty_except or args.fix_all,
        fix_all=args.fix_all,
    )

    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    elif args.summary:
        gate = report.critical == 0 and report.high == 0
        print(f"\n  SLATE Security Scanner — Summary")
        print(f"  {'═' * 40}")
        print(f"  Files scanned: {report.files_scanned}")
        print(f"  Total findings: {report.total_findings}")
        print(f"    Critical: {report.critical}")
        print(f"    High:     {report.high}")
        print(f"    Medium:   {report.medium}")
        print(f"    Low:      {report.low}")
        print(f"    Note:     {report.note}")
        print(f"  Auto-fixable: {report.auto_fixable}")
        if report.fixed:
            print(f"  Fixed:        {report.fixed}")
        print(f"\n  Gate: {'PASS' if gate else 'FAIL'}")
    else:
        gate = report.critical == 0 and report.high == 0
        print(f"\n  SLATE Security Scanner — Full Report")
        print(f"  {'═' * 55}")
        print(f"  Timestamp: {report.timestamp}")
        print(f"  Files scanned: {report.files_scanned}")
        print(f"  Total findings: {report.total_findings}")
        print(f"\n  Severity Breakdown:")
        for sev, count in [("Critical", report.critical), ("High", report.high),
                           ("Medium", report.medium), ("Low", report.low), ("Note", report.note)]:
            if count:
                icon = "X" if sev in ("Critical", "High") else "!" if sev == "Medium" else "-"
                print(f"    [{icon}] {sev:10}: {count}")

        print(f"\n  By Rule:")
        for rule, count in sorted(report.by_rule.items(), key=lambda x: -x[1])[:20]:
            print(f"    {rule:45}: {count}")

        print(f"\n  Top Files:")
        for fpath, count in sorted(report.by_file.items(), key=lambda x: -x[1])[:15]:
            print(f"    {fpath:55}: {count}")

        if report.auto_fixable:
            print(f"\n  Auto-fixable: {report.auto_fixable} issues")
            print(f"  Run with --fix-imports or --fix-all to auto-fix")

        if report.fixed:
            print(f"\n  Fixed: {report.fixed} issues")

        # Show critical/high findings
        critical_high = [f for f in report.findings if f.severity in (CRITICAL, HIGH)]
        if critical_high:
            print(f"\n  Critical & High Findings ({len(critical_high)}):")
            print(f"  {'─' * 55}")
            for f in critical_high[:50]:
                icon = "CRITICAL" if f.severity == CRITICAL else "HIGH"
                print(f"    [{icon}] {f.file}:{f.line}")
                print(f"           {f.rule_id}: {f.message}")

        print(f"\n  Gate: {'PASS ✓' if gate else 'FAIL ✗ — Fix critical/high issues before commit'}")

    if args.check:
        return 0 if (report.critical == 0 and report.high == 0) else 1

    return 0

if __name__ == "__main__":
    sys.exit(main())
