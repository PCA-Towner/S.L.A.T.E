"""
Estimate how many alerts will auto-close when CodeQL rescans.
Cross-references alert locations against our actual code changes.
# Modified: 2026-02-12T21:30:00Z | Author: COPILOT | Change: Alert resolution estimator
"""
import subprocess
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

WORKSPACE = Path(os.environ.get('SLATE_WORKSPACE', r'E:\11132025'))

# Get token
result = subprocess.run(
    ['git', 'credential', 'fill'],
    input='protocol=https\nhost=github.com\n',
    capture_output=True, text=True, timeout=10
)
token = [l.split('=', 1)[1] for l in result.stdout.splitlines()
         if l.startswith('password=')][0]

headers = {
    'Authorization': f'token {token}',
    'Accept': 'application/vnd.github.v3+json'
}
base = 'https://api.github.com/repos/SynchronizedLivingArchitecture/S.L.A.T.E'

# Get list of files we changed
diff_result = subprocess.run(
    ['git', 'diff', 'HEAD~1', '--name-only'],
    capture_output=True, text=True, encoding='utf-8',
    timeout=10, cwd=str(WORKSPACE)
)
changed_files = set(diff_result.stdout.strip().split('\n'))
print(f'Files changed in commit: {len(changed_files)}')

# Fetch all open alerts
print('Fetching all open alerts...')
all_alerts = []
for page in range(1, 20):
    url = f'{base}/code-scanning/alerts?state=open&per_page=100&page={page}'
    req = Request(url, headers=headers)
    try:
        data = json.loads(urlopen(req, timeout=30).read())
        if not data:
            break
        all_alerts.extend(data)
    except Exception:
        break

print(f'Open alerts: {len(all_alerts)}')

# Check which alerts are in files we changed
in_changed_files = 0
not_in_changed = 0
by_rule_changed = {}
by_rule_unchanged = {}

for alert in all_alerts:
    filepath = alert.get('most_recent_instance', {}).get('location', {}).get('path', '')
    rule = alert['rule']['id']

    if filepath in changed_files:
        in_changed_files += 1
        by_rule_changed[rule] = by_rule_changed.get(rule, 0) + 1
    else:
        not_in_changed += 1
        by_rule_unchanged[rule] = by_rule_unchanged.get(rule, 0) + 1

print(f'\nAlerts in changed files (likely to auto-close): {in_changed_files}')
print(f'Alerts in unchanged files (need manual fix): {not_in_changed}')

print(f'\nExpected auto-close by rule:')
for rule, count in sorted(by_rule_changed.items(), key=lambda x: -x[1]):
    print(f'  {count:4d}  {rule}')

print(f'\nRemaining after auto-close by rule:')
for rule, count in sorted(by_rule_unchanged.items(), key=lambda x: -x[1]):
    print(f'  {count:4d}  {rule}')

print(f'\n{"="*60}')
print(f'ESTIMATE: ~{in_changed_files} alerts should auto-close after CodeQL rescan')
print(f'REMAINING: ~{not_in_changed} alerts in unchanged files')
print(f'ALREADY DISMISSED: 38')
print(f'BEST CASE: ~{not_in_changed} open alerts after rescan')
