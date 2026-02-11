# Modified: 2026-02-11T00:00:00Z | Author: GPU (slate-fast) + Claude Opus 4.6
# Change: GPU-generated skeleton, rewritten by Claude (wrong mock usage)
"""Tests for slate/design_tokens_generated.py."""

import pytest
from pathlib import Path
import py_compile

MODULE_PATH = Path(__file__).parent.parent / "slate" / "design_tokens_generated.py"


def test_module_exists():
    assert MODULE_PATH.exists()


def test_syntax_valid():
    py_compile.compile(str(MODULE_PATH), doraise=True)


def test_has_design_tokens():
    content = MODULE_PATH.read_text(encoding="utf-8")
    assert "SLATE" in content or "token" in content.lower() or "color" in content.lower()
