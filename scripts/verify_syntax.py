"""
Verify all modified Python files compile without syntax errors.
# Modified: 2026-02-12T20:30:00Z | Author: COPILOT | Change: Syntax validation script
"""
import subprocess
import os
from pathlib import Path

WORKSPACE = Path(os.environ.get('SLATE_WORKSPACE', r'E:\11132025'))
os.chdir(WORKSPACE)

# Get all modified Python files from git
result = subprocess.run(
    ['git', 'diff', '--name-only'],
    capture_output=True, text=True, encoding='utf-8', timeout=30
)
modified_files = [f for f in result.stdout.strip().split('\n') if f.endswith('.py')]

errors = []
checked = 0

for filepath in modified_files:
    full_path = WORKSPACE / filepath
    if not full_path.exists():
        continue
    try:
        compile(open(full_path, 'r', encoding='utf-8').read(), filepath, 'exec')
        checked += 1
    except SyntaxError as e:
        errors.append((filepath, e.lineno, str(e)))

print(f"Checked {checked} modified Python files")
if errors:
    print(f"\n{len(errors)} SYNTAX ERRORS:")
    for path, line, msg in sorted(errors):
        print(f"  {path}:{line}: {msg}")
else:
    print("ALL CLEAR — 0 syntax errors")
