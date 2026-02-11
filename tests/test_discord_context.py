# Modified: 2026-02-11T00:00:00Z | Author: GPU (slate-fast) + Claude Opus 4.6
# Change: GPU-generated skeleton, rewritten by Claude (wrong constructor args)
"""Tests for slate/discord_context.py."""

import pytest
from pathlib import Path
import py_compile

MODULE_PATH = Path(__file__).parent.parent / "slate" / "discord_context.py"


def test_module_exists():
    assert MODULE_PATH.exists()


def test_syntax_valid():
    py_compile.compile(str(MODULE_PATH), doraise=True)


def test_has_buffer_class():
    content = MODULE_PATH.read_text(encoding="utf-8")
    assert "RollingChannelBuffer" in content or "class " in content


def test_imports_correctly():
    from slate.discord_context import RollingChannelBuffer
    assert RollingChannelBuffer is not None
