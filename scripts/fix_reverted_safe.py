"""
Re-apply safe fixes (repeated imports, str(e) exposures) to previously-reverted files.
Does NOT touch implicit string concatenation — that fixer was too aggressive.
# Modified: 2026-02-12T20:00:00Z | Author: COPILOT | Change: Safe-only fixer for reverted files
"""
import re
import os
from pathlib import Path

WORKSPACE = Path(os.environ.get('SLATE_WORKSPACE', r'E:\11132025'))

REVERTED_FILES = [
    'docs/report/live_benchmark.py',
    'slate/benchmark_suite.py',
    'slate/deep_magic_integrator.py',
    'slate/dmi_config.py',
    'slate/dmi_patterns.py',
    'slate/empirical_magic_benchmark.py',
    'slate/schematic_sdk/layout.py',
    'slate/slate_media_generator.py',
    'slate/slate_orchestrator.py',
    'slate/unified_ai_backend.py',
    'slate_core/plugins/agents/copilot_chat_agent.py',
    'tests/generated/test_slate_dashboard_server.py',
    'tests/test_emhl_chroma_mcp.py',
    'tests/test_hallucination_validator.py',
    'tests/test_slate_ai_production.py',
    'tests/test_slate_ai_tracing.py',
    'tests/test_slate_oneshot_benchmark.py',
    'tests/test_unified_ai_backend.py',
]

total = 0

for filepath in REVERTED_FILES:
    full_path = WORKSPACE / filepath
    if not full_path.exists():
        continue

    with open(full_path, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content
    fixes = 0

    # Fix 1: Remove duplicate import lines
    lines = content.split('\n')
    seen_imports = set()
    new_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(('import ', 'from ')) and stripped:
            if stripped in seen_imports:
                fixes += 1
                continue  # Skip duplicate
            seen_imports.add(stripped)
        new_lines.append(line)
    content = '\n'.join(new_lines)

    # Fix 2: Replace str(e) in error responses with safe messages
    patterns = [
        # JSONResponse with str(e)
        (r'JSONResponse\(\s*\{([^}]*)"error"\s*:\s*str\((e|ex|err|error)\)',
         lambda m: m.group(0).replace(f'str({m.group(2)})', '"Internal server error"')),
        # f-string error messages with {e} or {ex}
        (r'(detail|message|error|msg)\s*=\s*f"([^"]*)\{(e|ex|err)\}([^"]*)"',
         lambda m: f'{m.group(1)}="Internal server error"'),
        (r"(detail|message|error|msg)\s*=\s*f'([^']*)\{(e|ex|err)\}([^']*)'",
         lambda m: f'{m.group(1)}="Internal server error"'),
        # HTTPException detail=str(e)
        (r'detail\s*=\s*str\((e|ex|err|error)\)',
         lambda m: 'detail="Internal server error"'),
        # "error": str(e) in dicts
        (r'"error"\s*:\s*str\((e|ex|err|error)\)',
         lambda m: '"error": "Internal server error"'),
    ]

    for pattern, replacement in patterns:
        new_content = re.sub(pattern, replacement, content)
        if new_content != content:
            fixes += re.subn(pattern, replacement, content)[1]
            content = new_content

    # Fix 3: Replace bare except: with except Exception:
    content_new = re.sub(r'^(\s*)except\s*:\s*$', r'\1except Exception:', content, flags=re.MULTILINE)
    if content_new != content:
        fixes += len(re.findall(r'^(\s*)except\s*:\s*$', content, flags=re.MULTILINE))
        content = content_new

    if content != original:
        with open(full_path, 'w', encoding='utf-8', newline='') as f:
            f.write(content)
        print(f"  Fixed {fixes:3d} in {filepath}")
        total += fixes

print(f"\nTotal safe fixes on reverted files: {total}")
