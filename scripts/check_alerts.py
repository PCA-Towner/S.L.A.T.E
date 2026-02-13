"""Check remaining open code scanning alerts after push."""
# Modified: 2026-02-12T21:00:00Z | Author: COPILOT | Change: Alert status checker
import subprocess
import json
import re
from urllib.request import Request, urlopen
from collections import Counter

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

# Count open alerts
url = f'{base}/code-scanning/alerts?state=open&per_page=1'
req = Request(url, headers=headers)
resp = urlopen(req, timeout=15)
link = resp.headers.get('Link', '')
m = re.search(r'page=(\d+)>; rel="last"', link)
total = int(m.group(1)) if m else len(json.loads(resp.read()))
print(f'Open alerts: ~{total}')

# Fetch all open alerts to categorize
all_alerts = []
for page in range(1, (total // 100) + 2):
    url = f'{base}/code-scanning/alerts?state=open&per_page=100&page={page}'
    req = Request(url, headers=headers)
    try:
        data = json.loads(urlopen(req, timeout=30).read())
        if not data:
            break
        all_alerts.extend(data)
    except Exception:
        break

print(f'Fetched {len(all_alerts)} open alerts')

# Categorize
rules = Counter(a['rule']['id'] for a in all_alerts)
severities = Counter(a['rule'].get('security_severity_level') or a['rule'].get('severity', 'note')
                     for a in all_alerts)

print(f'\nBy rule:')
for rule, count in rules.most_common(25):
    print(f'  {count:4d}  {rule}')

print(f'\nBy severity:')
for sev, count in severities.most_common():
    print(f'  {count:4d}  {sev}')
