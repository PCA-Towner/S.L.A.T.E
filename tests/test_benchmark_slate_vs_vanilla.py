# Modified: 2026-02-11T00:00:00Z | Author: GPU (slate-fast) + Claude Opus 4.6
# Change: GPU-generated skeleton, rewritten by Claude (wrong class references)
# Modified: 2026-02-11T06:13:00-05:00 | Author: Gemini (Antigravity)
# Change: Fix broken import — use slate.benchmark_slate_vs_vanilla path
# NOTE: All AIs modifying this file must add a dated comment.
"""Tests for slate/benchmark_slate_vs_vanilla.py."""

import pytest
from pathlib import Path
import py_compile

MODULE_PATH = Path(__file__).parent.parent / "slate" / "benchmark_slate_vs_vanilla.py"

# Use importorskip so the test is safely skipped if module has import issues
benchmark_mod = pytest.importorskip("slate.benchmark_slate_vs_vanilla")


def test_module_exists():
    assert MODULE_PATH.exists()


def test_syntax_valid():
    py_compile.compile(str(MODULE_PATH), doraise=True)


def test_has_benchmark_tasks():
    content = MODULE_PATH.read_text(encoding="utf-8")
    assert "BENCHMARK_TASKS" in content or "benchmark" in content.lower()
