#!/usr/bin/env python3
# Modified: 2026-02-12T03:15:00Z | Author: COPILOT | Change: Validate prompt quality via slate-fast
"""Validate api-control-benchmark.prompt.md for quality, SLATE contamination, and completeness."""
import json
import urllib.request
from pathlib import Path

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "api-control-benchmark.prompt.md"
prompt_content = PROMPT_PATH.read_text(encoding="utf-8")

# Validation 1: Check for SLATE-specific contamination
SLATE_MARKERS = [
    "slate-coder", "slate-fast", "slate-planner", "SLATE",
    "slate_status", "slate_runtime", "slate_orchestrator",
    "RTX 5070", "Blackwell", "AGENTS.md", "CLAUDE.md",
    "slate.config.yaml", "ActionGuard", "copilot-instructions",
    "11132025", "SynchronizedLivingArchitecture", "unified_ai_backend",
    "slate_k8s_deploy", "SLATE_WORKSPACE", "slate-runner",
    "action_guard", "spec 025", "spec 026", "K8s", "kubernetes",
    "Antigravity", "FORGE.md", "copilot_agent_bridge",
]

print("=" * 60)
print("  PROMPT VALIDATION REPORT")
print("=" * 60)
print()

# Check contamination
contamination = []
for marker in SLATE_MARKERS:
    if marker.lower() in prompt_content.lower():
        # Find the line
        for i, line in enumerate(prompt_content.split("\n"), 1):
            if marker.lower() in line.lower():
                contamination.append((marker, i, line.strip()[:80]))
                break

print(f"  SLATE Contamination Check: {len(contamination)} markers found")
if contamination:
    for marker, line, context in contamination:
        print(f"    [WARN] '{marker}' at line {line}: {context}")
else:
    print("    [PASS] No SLATE-specific content detected")

# Validation 2: Check required sections
required_sections = [
    "Agent Turn Exhaustion",
    "Rate Limit",
    "Safety",
    "Circuit Breaker",
    "Phase Split",
    "Token Reduction",
    "Backoff",
    "Quick Reference",
]

print()
print(f"  Required Sections Check:")
missing = []
for section in required_sections:
    found = section.lower() in prompt_content.lower()
    status = "PASS" if found else "MISS"
    print(f"    [{status}] {section}")
    if not found:
        missing.append(section)

# Validation 3: Check for formulas and numbers
import re
formulas = len(re.findall(r'[a-zA-Z_]+\s*[=×÷*/]\s*[a-zA-Z_0-9]', prompt_content))
numbers = len(re.findall(r'\b\d+\.?\d*\b', prompt_content))
code_blocks = prompt_content.count("```")

print()
print(f"  Engineering Specificity:")
print(f"    Formulas/equations: {formulas}")
print(f"    Numeric values:    {numbers}")
print(f"    Code blocks:       {code_blocks // 2}")

# Validation 4: Token profile
words = len(prompt_content.split())
lines = len(prompt_content.split("\n"))
print()
print(f"  Token Profile:")
print(f"    Words:  {words:,}")
print(f"    Lines:  {lines}")
print(f"    Est. tokens: {int(words * 1.3):,}")

# Validation 5: Dispatch to slate-fast for content quality assessment
print()
print("  Dispatching to local AI for quality assessment...")

validation_prompt = f"""Rate this technical prompt on a scale of 1-10 for each criterion. Respond ONLY with JSON.

Criteria:
1. actionability: Are the fixes concrete and implementable?
2. specificity: Are there exact numbers, formulas, and thresholds?
3. framework_agnostic: Is it free of framework-specific setup instructions?
4. safety_coverage: Does it cover abort conditions, circuit breakers, cost ceilings?
5. completeness: Does it cover turn exhaustion, rate limiting, token reduction, phase splitting?

Prompt excerpt (first 2000 chars):
{prompt_content[:2000]}

Respond ONLY with JSON like: {{"actionability": 8, "specificity": 7, ...}}"""

payload = json.dumps({
    "model": "slate-fast",
    "prompt": validation_prompt,
    "stream": False,
    "options": {"temperature": 0.1, "num_predict": 100}
}).encode()

req = urllib.request.Request(
    "http://127.0.0.1:11434/api/generate",
    data=payload,
    headers={"Content-Type": "application/json"}
)

try:
    resp = urllib.request.urlopen(req, timeout=30)
    data = json.loads(resp.read().decode())
    ai_response = data.get("response", "")
    print(f"    AI Assessment: {ai_response.strip()}")
    eval_count = data.get("eval_count", 0)
    eval_dur = data.get("eval_duration", 1) / 1e9
    print(f"    ({eval_count} tokens, {eval_count / max(eval_dur, 0.01):.0f} tok/s)")
except Exception as e:
    print(f"    [SKIP] AI validation unavailable: {e}")

print()
print("=" * 60)
if contamination:
    print(f"  RESULT: {len(contamination)} contamination issues to fix")
else:
    print("  RESULT: PROMPT IS CLEAN")
print("=" * 60)
