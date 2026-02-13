#!/usr/bin/env python3
"""Find subprocess calls with f-strings (command injection candidates)."""
# Modified: 2026-02-12T10:00:00Z | Author: COPILOT | Change: Temporary analysis script for command injection findings
import re
import pathlib

ws = pathlib.Path(r'e:\11132025')
SKIP = {'.venv', 'node_modules', 'vendor', '__pycache__', 'actions-runner'}

# Pattern: subprocess call with f-string
pat_fstring = re.compile(r'subprocess\.(run|call|Popen|check_output|check_call)\(.*f[\'"]')
# Pattern: subprocess call with string concatenation
pat_concat = re.compile(r'subprocess\.(run|call|Popen|check_output|check_call)\(.*\+')
# Pattern: subprocess call with shell=True
pat_shell = re.compile(r'subprocess\.(run|call|Popen|check_output|check_call)\(.*shell\s*=\s*True')
# Pattern: os.system
pat_os = re.compile(r'os\.(system|popen)\(')

# print("=== Command Injection Analysis ===\n")

for py in sorted(ws.rglob('*.py')):
    rel = str(py.relative_to(ws))
    if any(skip in rel for skip in SKIP):
        continue
    try:
        src = py.read_text(encoding='utf-8', errors='replace')
    except Exception:
        continue
    lines = src.split('\n')
    for i, line in enumerate(lines, 1):
        s = line.strip()
        if s.startswith('#'):
            continue
        found = []
        if pat_fstring.search(s):
            found.append('f-string')
        if pat_shell.search(s):
            found.append('shell=True')
        if pat_os.search(s):
            found.append('os.system/popen')
        if found:
            print(f"[{','.join(found)}] {rel}:{i}")
            print(f"  {s[:200]}")
            print()

# Also check network binding findings
# print("\n=== Network Binding (0.0.0.0) Analysis ===\n")
pat_bind = re.compile(r'["\']0\.0\.0\.0["\']')
SECURITY_FILES = {'action_guard.py', 'slate_security_scanner.py', 'pii_scanner.py', 'sdk_source_guard.py'}
for py in sorted(ws.rglob('*.py')):
    rel = str(py.relative_to(ws))
    if any(skip in rel for skip in SKIP):
        continue
    if py.name in SECURITY_FILES:
        continue
    try:
        src = py.read_text(encoding='utf-8', errors='replace')
    except Exception:
        continue
    lines = src.split('\n')
    in_docstring = False
    for i, line in enumerate(lines, 1):
        s = line.strip()
        if '"""' in s or "'''" in s:
            count = s.count('"""') + s.count("'''")
            if count % 2 == 1:
                in_docstring = not in_docstring
        if in_docstring:
            continue
        if s.startswith('#'):
            continue
        if pat_bind.search(s):
            # Skip if it's in a comment at end of line
            code_part = s.split('#')[0] if '#' in s else s
            if pat_bind.search(code_part):
                print(f"{rel}:{i}")
                print(f"  {s[:200]}")
                print()
