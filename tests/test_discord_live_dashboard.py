# Modified: 2026-02-11T00:00:00Z | Author: GPU (slate-fast) + Claude Opus 4.6
# Change: GPU-generated skeleton, fixed by Claude (missing import)
"""Tests for slate/discord_live_dashboard.py — GPU skeleton + Claude fix."""

import pytest
from pathlib import Path
import py_compile

MODULE_PATH = Path(__file__).parent.parent / "slate" / "discord_live_dashboard.py"


def test_module_exists():
    assert MODULE_PATH.exists()


def test_syntax_valid():
    py_compile.compile(str(MODULE_PATH), doraise=True)


def test_has_dashboard_class():
    content = MODULE_PATH.read_text(encoding="utf-8")
    assert "class" in content
    assert "Dashboard" in content or "dashboard" in content


def test_no_external_bindings():
    content = MODULE_PATH.read_text(encoding="utf-8")
    assert "0.0.0.0" not in content
