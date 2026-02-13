#!/usr/bin/env python3
"""SLATE Test Efficiency Benchmark — Hard data for optimization decisions."""
import subprocess, sys, time, os, re
from pathlib import Path

tests = sorted(Path('tests').glob('test_*.py'))
timing = []
for t in tests:
    start = time.time()
    try:
        r = subprocess.run([sys.executable, '-m', 'pytest', str(t), '-q', '--tb=no'],
                           capture_output=True, text=True, timeout=60, cwd=os.getcwd())
        elapsed = time.time() - start
        m = re.search(r'(\d+) passed', r.stdout or '')
        p = int(m.group(1)) if m else 0
        if p > 0:
            timing.append({
                'file': t.name, 'time': round(elapsed, 2),
                'tests': p, 'per_test': round(elapsed / p, 3)
            })
    except subprocess.TimeoutExpired:
        timing.append({'file': t.name, 'time': 60.0, 'tests': 0, 'per_test': 60.0})

timing.sort(key=lambda x: -x['time'])
total_time = sum(t['time'] for t in timing)
total_tests = sum(t['tests'] for t in timing)

# print(f"Total: {total_tests} tests in {total_time:.1f}s ({total_tests/max(total_time,1):.1f} tests/sec)")
# print()
# print("Top 10 slowest files (optimization targets):")
for t in timing[:10]:
    pct = (t['time'] / total_time) * 100
    fname = t['file']
    print(f"  {fname:<50s} {t['time']:6.1f}s  {t['tests']:3d} tests  {t['per_test']:6.3f}s/test  {pct:4.1f}%")
# print()
# print("Top 10 fastest (ideal pattern):")
for t in timing[-10:]:
    fname = t['file']
    print(f"  {fname:<50s} {t['time']:6.1f}s  {t['tests']:3d} tests  {t['per_test']:6.3f}s/test")

slow_total = sum(t['time'] for t in timing[:10])
fast_total = sum(t['time'] for t in timing[-10:])
# print()
# print(f"Efficiency gap: Top 10 slow = {slow_total:.1f}s ({slow_total/total_time*100:.0f}% of total)")
# print(f"Bottom 10 fast = {fast_total:.1f}s")
# print(f"Potential savings if top 10 mocked to <1s average: ~{slow_total - 10:.0f}s")
