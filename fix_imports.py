#!/usr/bin/env python3
# SLATE Import Fixer
# ==================
# Fixes the systemic Copilot bug where imports are trapped inside docstrings.
# Scans all .py files in slate/ and tests/
# Detects imports/logger/sys.path inside triple-quote docstrings
# Ensures all files have the imports they actually use
# Modified: 2026-02-13T03:30:00Z | Author: Claude Opus 4.6 | Change: Fix systemic Copilot import-in-docstring bug

import os
import re
import sys
from pathlib import Path

WORKSPACE = Path(__file__).parent

# Standard library modules commonly missing
STDLIB_IMPORTS = {
    'sys': r'\bsys\.',
    'os': r'\bos\.',
    'subprocess': r'\bsubprocess\.',
    'logging': r'\blogging\.',
    'threading': r'\bthreading\.',
    'time': r'\btime\.',
    're': r'\bre\.',
    'json': r'\bjson\.',
    'pathlib': r'\bPath\b',
}

# Test-specific imports
TEST_IMPORTS = {
    'pytest': r'\bpytest\.',
    'unittest': r'\bunittest\.',
}

def find_docstring_trapped_imports(content: str) -> dict:
    """Find imports that are trapped inside docstrings."""
    results = {
        'has_trapped_imports': False,
        'trapped_lines': [],
        'docstring_start': -1,
        'docstring_end': -1,
    }

    lines = content.split('\n')
    in_docstring = False
    docstring_char = None
    docstring_start = -1
    first_docstring = True

    for i, line in enumerate(lines):
        stripped = line.strip()

        if not in_docstring:
            # Look for docstring start (only check the FIRST docstring, which is the module docstring)
            if stripped.startswith('"""') or stripped.startswith("'''"):
                if first_docstring:
                    docstring_char = stripped[:3]
                    if stripped.count(docstring_char) >= 2 and len(stripped) > 3:
                        # Single-line docstring, skip
                        first_docstring = False
                        continue
                    in_docstring = True
                    docstring_start = i
                    results['docstring_start'] = i
        else:
            # Inside the first docstring - look for import-like lines
            if stripped.startswith('import ') or stripped.startswith('from '):
                results['has_trapped_imports'] = True
                results['trapped_lines'].append((i, line))
            elif re.match(r'^logger\s*=', stripped):
                results['has_trapped_imports'] = True
                results['trapped_lines'].append((i, line))
            elif re.match(r'^sys\.path\.(insert|append)', stripped):
                results['has_trapped_imports'] = True
                results['trapped_lines'].append((i, line))
            elif re.match(r'^logging\.(basicConfig|getLogger)', stripped):
                results['has_trapped_imports'] = True
                results['trapped_lines'].append((i, line))

            # Check for docstring end
            if docstring_char and docstring_char in stripped and i != docstring_start:
                in_docstring = False
                first_docstring = False
                results['docstring_end'] = i

    return results


def find_missing_imports(content: str, filepath: str) -> list:
    """Find stdlib imports that are used but not imported."""
    missing = []

    # Check which modules are used in the code
    imports_to_check = dict(STDLIB_IMPORTS)
    if 'test' in filepath.lower():
        imports_to_check.update(TEST_IMPORTS)

    for module, pattern in imports_to_check.items():
        if re.search(pattern, content):
            # Check if it's actually imported (outside docstrings)
            # Simple check: look for 'import <module>' as a standalone line
            import_pattern = rf'^(?:import\s+{module}|from\s+{module}\s+import)'
            if not re.search(import_pattern, content, re.MULTILINE):
                missing.append(module)

    return missing


def fix_file(filepath: Path, dry_run: bool = True) -> dict:
    """Fix a single Python file."""
    result = {
        'file': str(filepath),
        'had_trapped_imports': False,
        'had_missing_imports': False,
        'trapped_count': 0,
        'missing_imports': [],
        'fixed': False,
    }

    try:
        content = filepath.read_text(encoding='utf-8')
    except (UnicodeDecodeError, PermissionError):
        return result

    # Check for trapped imports
    trapped = find_docstring_trapped_imports(content)
    if trapped['has_trapped_imports']:
        result['had_trapped_imports'] = True
        result['trapped_count'] = len(trapped['trapped_lines'])

    # Check for missing imports
    missing = find_missing_imports(content, str(filepath))
    if missing:
        result['had_missing_imports'] = True
        result['missing_imports'] = missing

    if not result['had_trapped_imports'] and not result['had_missing_imports']:
        return result

    if dry_run:
        return result

    # --- APPLY FIXES ---
    lines = content.split('\n')

    # Fix 1: Remove trapped imports from docstring
    if trapped['has_trapped_imports'] and trapped['docstring_end'] > 0:
        trapped_indices = {idx for idx, _ in trapped['trapped_lines']}
        extracted_lines = [line for _, line in trapped['trapped_lines']]

        # Remove trapped lines from within docstring
        new_lines = []
        for i, line in enumerate(lines):
            if i not in trapped_indices:
                new_lines.append(line)
        lines = new_lines

    # Fix 2: Add missing imports after the docstring/shebang/existing imports
    if missing:
        # Find the right insertion point - after existing imports
        insert_at = 0
        in_docstring = False
        in_multi_import = False
        past_docstring = False
        found_first_import = False

        for i, line in enumerate(lines):
            stripped = line.strip()

            # Track docstring state
            if '"""' in stripped or "'''" in stripped:
                if in_docstring:
                    in_docstring = False
                    past_docstring = True
                    continue
                else:
                    in_docstring = True
                    continue

            if in_docstring:
                continue

            # After docstring, find the last import line
            # Track multi-line from...import() blocks
            if stripped.startswith('from ') and stripped.endswith('('):
                # Multi-line import - skip until closing paren
                in_multi_import = True
                found_first_import = True
                continue
            if in_multi_import:
                if ')' in stripped:
                    in_multi_import = False
                    insert_at = i + 1
                continue
            if stripped.startswith('import ') or stripped.startswith('from '):
                insert_at = i + 1
                found_first_import = True
            elif found_first_import and stripped and not stripped.startswith('#'):
                # First non-import, non-comment, non-blank line after imports
                break

        # If we never found imports, insert after docstring
        if not found_first_import:
            for i, line in enumerate(lines):
                if line.strip().startswith('#!'):
                    insert_at = i + 1
                elif '"""' in line.strip() and past_docstring:
                    insert_at = i + 1
                    break

        # Insert missing imports
        import_lines = [f'import {m}' for m in sorted(missing)]
        for j, imp_line in enumerate(import_lines):
            # Don't add if already there (could have been extracted from docstring)
            if imp_line not in '\n'.join(lines):
                lines.insert(insert_at + j, imp_line)

    new_content = '\n'.join(lines)
    filepath.write_text(new_content, encoding='utf-8')
    result['fixed'] = True

    return result


def main():
    dry_run = '--fix' not in sys.argv

    if dry_run:
        print("=== DRY RUN MODE (use --fix to apply changes) ===\n")
    else:
        print("=== APPLYING FIXES ===\n")

    dirs_to_scan = [
        WORKSPACE / 'slate',
        WORKSPACE / 'tests',
        WORKSPACE / 'slate_core',
    ]

    total_files = 0
    trapped_count = 0
    missing_count = 0
    fixed_count = 0

    for scan_dir in dirs_to_scan:
        if not scan_dir.exists():
            continue

        print(f"Scanning {scan_dir.relative_to(WORKSPACE)}/...")

        for py_file in sorted(scan_dir.rglob('*.py')):
            total_files += 1
            result = fix_file(py_file, dry_run=dry_run)

            if result['had_trapped_imports'] or result['had_missing_imports']:
                rel_path = py_file.relative_to(WORKSPACE)
                issues = []
                if result['had_trapped_imports']:
                    issues.append(f"{result['trapped_count']} trapped imports")
                    trapped_count += 1
                if result['had_missing_imports']:
                    issues.append(f"missing: {', '.join(result['missing_imports'])}")
                    missing_count += 1
                if result['fixed']:
                    fixed_count += 1

                status = "[FIXED]" if result['fixed'] else "[ISSUE]"
                print(f"  {status} {rel_path}: {'; '.join(issues)}")

    print(f"\n{'='*60}")
    print(f"  Total files scanned: {total_files}")
    print(f"  Files with trapped imports: {trapped_count}")
    print(f"  Files with missing imports: {missing_count}")
    print(f"  Files fixed: {fixed_count}")
    print(f"{'='*60}")

    if dry_run and (trapped_count > 0 or missing_count > 0):
        print(f"\nRun with --fix to apply changes to {trapped_count + missing_count} files")


if __name__ == '__main__':
    main()
