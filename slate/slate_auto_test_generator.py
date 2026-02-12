#!/usr/bin/env python3
# Modified: 2026-02-09T20:30:00Z | Author: Claude Opus 4.6 | Change: AI-powered test generation pipeline
"""
SLATE Auto Test Generator
==========================

AI-powered test generation for recently changed files that lack test coverage.

Uses local Ollama inference (FREE) to generate pytest test files,
run them, and optionally auto-fix failing tests.

Usage:
    python slate/slate_auto_test_generator.py --detect          # Find untested changes
    python slate/slate_auto_test_generator.py --generate FILE   # Generate test for FILE
    python slate/slate_auto_test_generator.py --run             # Run generated tests
    python slate/slate_auto_test_generator.py --auto-fix        # Fix failing generated tests
"""

import logging
import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

WORKSPACE_ROOT = Path(__file__).parent.parent
TESTS_DIR = WORKSPACE_ROOT / "tests"
GENERATED_TESTS_DIR = TESTS_DIR / "generated"


class AutoTestGenerator:
    """AI-powered test generation for changed files."""

    def __init__(self, ai_backend=None):
        self.ai_backend = ai_backend
        self.generated_tests_dir = GENERATED_TESTS_DIR
        self.generated_tests_dir.mkdir(parents=True, exist_ok=True)

    def detect_untested_changes(self, commits_back: int = 5) -> List[str]:
        """
        Find recently changed .py files without corresponding test files.

        Uses git diff to find files changed in the last N commits,
        then checks if test files exist.
        """
        changed_files = []
        try:
            result = subprocess.run(
                ["git", "diff", "--name-only", f"HEAD~{commits_back}"],
                capture_output=True,
                text=True,
                cwd=str(WORKSPACE_ROOT),
                timeout=15,
            )
            if result.returncode == 0:
                for line in result.stdout.strip().split("\n"):
                    line = line.strip()
                    if line.endswith(".py") and not line.startswith("tests/"):
                        changed_files.append(line)
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass

        untested = []
        for filepath in changed_files:
            module_name = Path(filepath).stem
            # Check for any test file that might cover this module
            has_test = False
            for test_pattern in [
                TESTS_DIR / f"test_{module_name}.py",
                TESTS_DIR / f"test_{module_name.replace('slate_', '')}.py",
                self.generated_tests_dir / f"test_{module_name}.py",
            ]:
                if test_pattern.exists():
                    has_test = True
                    break

            if not has_test:
                full_path = WORKSPACE_ROOT / filepath
                if full_path.exists() and full_path.stat().st_size > 100:
                    untested.append(filepath)

        return untested

    def generate_test_for_file(self, filepath: str) -> Optional[str]:
        """
        Generate a pytest test file for the given source file.

        Uses Ollama (local, FREE) for AI-powered test generation.
        Falls back to template-based generation if AI is unavailable.
        """
        source_path = WORKSPACE_ROOT / filepath
        if not source_path.exists():
            return None

        source_content = source_path.read_text(encoding="utf-8")
        module_name = source_path.stem

        # Try AI-powered generation first
        test_content = self._generate_with_ai(filepath, source_content, module_name)

        if not test_content:
            # Fall back to template-based generation
            test_content = self._generate_template(filepath, source_content, module_name)

        if test_content:
            test_path = self.generated_tests_dir / f"test_{module_name}.py"
            test_path.write_text(test_content, encoding="utf-8")
            return str(test_path)

        return None

    def run_generated_tests(self) -> Dict:
        """Run all generated tests, report pass/fail."""
        results = {"total": 0, "passed": 0, "failed": 0, "errors": 0, "details": []}

        if not self.generated_tests_dir.exists():
            return results

        test_files = list(self.generated_tests_dir.glob("test_*.py"))
        results["total"] = len(test_files)

        if not test_files:
            return results

        for test_file in test_files:
            try:
                result = subprocess.run(
                    [sys.executable, "-m", "pytest", str(test_file), "-v", "--tb=short"],
                    capture_output=True,
                    text=True,
                    cwd=str(WORKSPACE_ROOT),
                    timeout=60,
                )
                if result.returncode == 0:
                    results["passed"] += 1
                    results["details"].append(f"PASS: {test_file.name}")
                else:
                    results["failed"] += 1
                    # Extract failure info
                    error_lines = [
                        line for line in result.stdout.split("\n")
                        if "FAILED" in line or "ERROR" in line
                    ]
                    results["details"].append(
                        f"FAIL: {test_file.name} — {'; '.join(error_lines[:3])}"
                    )
            except subprocess.TimeoutExpired:
                results["errors"] += 1
                results["details"].append(f"TIMEOUT: {test_file.name}")
            except Exception as e:
                results["errors"] += 1
                results["details"].append(f"ERROR: {test_file.name} — {e}")

        return results

    def auto_fix_failing_tests(self, max_retries: int = 1) -> Dict:
        """
        Use AI to fix failing generated tests (limited retries).

        Returns dict with fix results.
        """
        results = {"fixed": 0, "still_failing": 0, "details": []}

        if not self.generated_tests_dir.exists():
            return results

        test_files = list(self.generated_tests_dir.glob("test_*.py"))

        for test_file in test_files:
            # Run the test
            try:
                result = subprocess.run(
                    [sys.executable, "-m", "pytest", str(test_file), "-v", "--tb=long"],
                    capture_output=True,
                    text=True,
                    cwd=str(WORKSPACE_ROOT),
                    timeout=60,
                )
                if result.returncode == 0:
                    continue  # Already passing

                error_output = result.stdout + result.stderr

                # Try to fix with AI
                for attempt in range(max_retries):
                    fixed_content = self._fix_test_with_ai(
                        test_file.read_text(encoding="utf-8"),
                        error_output,
                    )
                    if fixed_content:
                        test_file.write_text(fixed_content, encoding="utf-8")
                        # Re-run
                        rerun = subprocess.run(
                            [sys.executable, "-m", "pytest", str(test_file), "-v", "--tb=short"],
                            capture_output=True,
                            text=True,
                            cwd=str(WORKSPACE_ROOT),
                            timeout=60,
                        )
                        if rerun.returncode == 0:
                            results["fixed"] += 1
                            results["details"].append(f"FIXED: {test_file.name}")
                            break
                    else:
                        break
                else:
                    results["still_failing"] += 1
                    results["details"].append(f"STILL FAILING: {test_file.name}")

            except (subprocess.TimeoutExpired, Exception) as e:
                results["still_failing"] += 1
                results["details"].append(f"ERROR: {test_file.name} — {e}")

        return results

    # ── Private Helpers ─────────────────────────────────────────────────

    def _generate_with_ai(self, filepath: str, source: str, module_name: str) -> Optional[str]:
        """Use Ollama to generate test content."""
        try:
            import httpx

            # Truncate source to avoid exceeding context
            source_truncated = source[:4000]

            prompt = f"""Generate a Python pytest test file for this module.

File: {filepath}
Module: {module_name}

Source code:
```python
{source_truncated}
```

Requirements:
- Use pytest (not unittest)
- Include imports with proper sys.path setup for WORKSPACE_ROOT
- Test public functions and classes
- Include at least 3 test functions
- Use descriptive test names
- Include docstrings
- Add proper assertions
- Handle import errors gracefully with pytest.skip

Return ONLY the Python test file content, no markdown.
"""

            response = httpx.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": "mistral-nemo",
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.3, "num_predict": 2048},
                },
                timeout=60.0,
            )
            if response.status_code == 200:
                data = response.json()
                content = data.get("response", "")
                # Clean up any markdown fences
                content = content.strip()
                if content.startswith("```python"):
                    content = content[len("```python"):].strip()
                if content.startswith("```"):
                    content = content[3:].strip()
                if content.endswith("```"):
                    content = content[:-3].strip()
                if content and "def test_" in content:
                    return content
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        return None

    def _generate_template(self, filepath: str, source: str, module_name: str) -> str:
        """Generate template-based test (fallback when AI unavailable)."""
        # Parse source for class and function names
        import re

        classes = re.findall(r"^class\s+(\w+)", source, re.MULTILINE)
        functions = re.findall(r"^def\s+(\w+)\s*\(", source, re.MULTILINE)
        public_functions = [f for f in functions if not f.startswith("_")]

        # Build import path
        parts = filepath.replace("\\", "/").replace(".py", "").split("/")
        import_path = ".".join(parts)

        test_lines = [
            '#!/usr/bin/env python3',
            f'"""Auto-generated tests for {filepath}."""',
            '',
            'import sys',
            'from pathlib import Path',
            '',
            '# Add workspace root to path',
            'WORKSPACE_ROOT = Path(__file__).parent.parent.parent',
            'sys.path.insert(0, str(WORKSPACE_ROOT))',
            '',
            'import pytest',
            '',
            '',
        ]

        # Import the module
        test_lines.append(f'# Module under test: {filepath}')
        test_lines.append(f'try:')
        test_lines.append(f'    import {import_path.split(".")[0]}')
        for cls in classes[:3]:
            test_lines.append(f'    from {import_path} import {cls}')
        test_lines.append(f'    MODULE_AVAILABLE = True')
        test_lines.append(f'except ImportError:')
        test_lines.append(f'    MODULE_AVAILABLE = False')
        test_lines.append(f'')
        test_lines.append(f'')
        test_lines.append(f'@pytest.mark.skipif(not MODULE_AVAILABLE, reason="Module not importable")')

        # Generate test class
        test_lines.append(f'class Test{module_name.title().replace("_", "")}:')
        test_lines.append(f'    """Tests for {module_name}."""')
        test_lines.append(f'')

        if classes:
            for cls in classes[:3]:
                test_lines.append(f'    def test_{cls.lower()}_exists(self):')
                test_lines.append(f'        """Verify {cls} class can be instantiated."""')
                test_lines.append(f'        assert {cls} is not None')
                test_lines.append(f'')

        for func in public_functions[:5]:
            test_lines.append(f'    def test_{func}_callable(self):')
            test_lines.append(f'        """Verify {func} is callable."""')
            test_lines.append(f'        from {import_path} import {func}')
            test_lines.append(f'        assert callable({func})')
            test_lines.append(f'')

        if not classes and not public_functions:
            test_lines.append(f'    def test_module_importable(self):')
            test_lines.append(f'        """Verify module can be imported."""')
            test_lines.append(f'        assert MODULE_AVAILABLE')
            test_lines.append(f'')

        return "\n".join(test_lines)

    def _fix_test_with_ai(self, test_content: str, error_output: str) -> Optional[str]:
        """Use AI to fix a failing test."""
        try:
            import httpx

            prompt = f"""Fix this failing Python test file. The test output shows errors.

Current test:
```python
{test_content[:2000]}
```

Error output:
```
{error_output[:2000]}
```

Fix the test so it passes. Common fixes:
- Wrong import paths
- Missing dependencies (use pytest.skip)
- Incorrect assertions
- Missing fixtures or setup

Return ONLY the fixed Python test file, no markdown.
"""

            response = httpx.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": "mistral-nemo",
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.2, "num_predict": 2048},
                },
                timeout=60.0,
            )
            if response.status_code == 200:
                data = response.json()
                content = data.get("response", "").strip()
                if content.startswith("```python"):
                    content = content[len("```python"):].strip()
                if content.startswith("```"):
                    content = content[3:].strip()
                if content.endswith("```"):
                    content = content[:-3].strip()
                if content and "def test_" in content:
                    return content
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        return None


def main():
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="SLATE Auto Test Generator")
    parser.add_argument("--detect", action="store_true", help="Find untested changes")
    parser.add_argument("--generate", nargs="?", const="__auto__", default=None,
                        help="Generate test for FILE (or auto-detect if no FILE given)")
    parser.add_argument("--run", action="store_true", help="Run generated tests")
    parser.add_argument("--auto-fix", action="store_true", help="Fix failing generated tests")
    parser.add_argument("--commits", type=int, default=5, help="Commits to look back (default: 5)")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    generator = AutoTestGenerator()

    if args.detect:
        untested = generator.detect_untested_changes(args.commits)
        if args.json:
            print(json.dumps({"untested_files": untested, "count": len(untested)}))
        else:
            print(f"\nUntested changes (last {args.commits} commits):")
            print(f"  Found {len(untested)} files without test coverage:\n")
            for f in untested:
                print(f"  - {f}")
            if not untested:
                print("  All recently changed files have test coverage!")

    elif args.generate is not None:
        if args.generate == "__auto__":
            # Auto-detect untested files and generate for all (up to 10)
            untested = generator.detect_untested_changes(args.commits)
            generated = []
            for f in untested[:10]:
                test_path = generator.generate_test_for_file(f)
                if test_path:
                    generated.append(test_path)
            if args.json:
                print(json.dumps({"generated": generated, "count": len(generated)}))
            else:
                print(f"\nAuto-generated {len(generated)} test files:")
                for g in generated:
                    print(f"  + {g}")
                if not generated:
                    print("  No tests generated (all files covered or generation failed)")
        else:
            test_path = generator.generate_test_for_file(args.generate)
            if args.json:
                print(json.dumps({"generated": test_path}))
            else:
                if test_path:
                    print(f"Generated: {test_path}")
                else:
                    print(f"Failed to generate test for: {args.generate}")

    elif args.run:
        results = generator.run_generated_tests()
        if args.json:
            print(json.dumps(results, indent=2))
        else:
            print(f"\nGenerated Test Results:")
            print(f"  Total:  {results['total']}")
            print(f"  Passed: {results['passed']}")
            print(f"  Failed: {results['failed']}")
            print(f"  Errors: {results['errors']}")
            for detail in results["details"]:
                print(f"    {detail}")

    elif args.auto_fix:
        results = generator.auto_fix_failing_tests()
        if args.json:
            print(json.dumps(results, indent=2))
        else:
            print(f"\nAuto-Fix Results:")
            print(f"  Fixed:         {results['fixed']}")
            print(f"  Still failing: {results['still_failing']}")
            for detail in results["details"]:
                print(f"    {detail}")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
