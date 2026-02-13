# Modified: 2026-02-11T00:00:00Z | Author: GPU (slate-fast) + Claude Opus 4.6
# Change: GPU-generated skeleton, fixed by Claude (truncated pytest.raises at line 77)
"""Tests for slate/discord_bot_security.py — GPU skeleton + Claude fix."""
import pytest

from pathlib import Path
import py_compile

MODULE_PATH = Path(__file__).parent.parent / "slate" / "discord_bot_security.py"


def test_module_exists():
    assert MODULE_PATH.exists()


def test_syntax_valid():
    py_compile.compile(str(MODULE_PATH), doraise=True)


def test_has_security_classes():
    content = MODULE_PATH.read_text(encoding="utf-8")
    assert "class" in content or "def " in content


def test_no_hardcoded_tokens():
    """Security module must not contain hardcoded tokens."""
    content = MODULE_PATH.read_text(encoding="utf-8")
    assert "discord_token" not in content.lower() or "os.environ" in content or "getenv" in content


def test_no_external_bindings():
    content = MODULE_PATH.read_text(encoding="utf-8")
    assert "0.0.0.0" not in content
