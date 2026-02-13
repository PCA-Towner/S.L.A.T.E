"""V2 fixer - deeper analysis of remaining patterns."""
# Modified: 2026-02-12T18:30:00Z | Author: COPILOT | Change: V2 fixer for remaining 674 alerts
import json
import os
from pathlib import Path
from collections import defaultdict

WORKSPACE = Path(os.environ.get('SLATE_WORKSPACE', r'E:\11132025'))

with open(WORKSPACE / '.code_scanning_alerts.json', 'r', encoding='utf-8') as f:
    alerts = json.load(f)

# Show actual code lines for stack-trace-exposure in dashboard
dash_ste = [a for a in alerts if a['file'] == 'agents/slate_dashboard_server.py' and a['rule'] == 'py/stack-trace-exposure']
with open(WORKSPACE / 'agents/slate_dashboard_server.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# print("=== STACK-TRACE-EXPOSURE patterns (dashboard) ===")
for a in dash_ste[:25]:
    ln = a['start_line'] - 1
    if ln < len(lines):
        print(f"L{a['start_line']:4d}: {lines[ln].rstrip()[:120]}")

# print("\n=== EMPTY-EXCEPT patterns (dashboard) ===")
dash_ee = [a for a in alerts if a['file'] == 'agents/slate_dashboard_server.py' and a['rule'] == 'py/empty-except']
for a in dash_ee[:15]:
    ln = a['start_line'] - 1
    if ln < len(lines):
        print(f"L{a['start_line']:4d}: {lines[ln].rstrip()[:120]}")
        if ln + 1 < len(lines):
            print(f"L{a['start_line']+1:4d}: {lines[ln+1].rstrip()[:120]}")
        print()

# Check remaining alert types globally
# print("\n=== REMAINING UNFIXED ALERTS BY RULE ===")
# Load the fixed files to see what's still unfixed
remaining_rules = defaultdict(int)
for a in alerts:
    remaining_rules[a['rule']] += 1
for rule, count in sorted(remaining_rules.items(), key=lambda x: -x[1]):
    print(f"  {count:4d}  {rule}")

# Show sample empty-except patterns from non-dashboard files
# print("\n=== EMPTY-EXCEPT samples (non-dashboard) ===")
ee_alerts = [a for a in alerts if a['rule'] == 'py/empty-except' and a['file'] != 'agents/slate_dashboard_server.py']
for a in ee_alerts[:10]:
    fpath = WORKSPACE / a['file']
    if fpath.exists():
        with open(fpath, 'r', encoding='utf-8') as f:
            flines = f.readlines()
        ln = a['start_line'] - 1
        if ln < len(flines):
            print(f"\n{a['file']}:L{a['start_line']}")
            # Show context
            for i in range(max(0, ln-1), min(len(flines), ln+4)):
                print(f"  {i+1:4d}: {flines[i].rstrip()[:100]}")
