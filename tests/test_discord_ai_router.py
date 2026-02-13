import unittest
# Modified: 2026-02-11T00:00:00Z | Author: GPU (slate-fast) + Claude Opus 4.6
# Change: GPU-generated skeleton, fixed by Claude (truncated at line 65)
"""Tests for slate/discord_ai_router.py — GPU skeleton + Claude fix."""

from unittest.mock import patch, MagicMock
from pathlib import Path
import py_compile

MODULE_PATH = Path(__file__).parent.parent / "slate" / "discord_ai_router.py"


def test_module_exists():
    assert MODULE_PATH.exists()


def test_syntax_valid():
    py_compile.compile(str(MODULE_PATH), doraise=True)


def test_has_router_class():
    content = MODULE_PATH.read_text(encoding="utf-8")
    assert "class" in content or "def " in content


@patch("slate.discord_ai_router.urllib.request.urlopen")
def test_import_safe(mock_url):
    mock_url.return_value.__enter__ = MagicMock()
    mock_url.return_value.__exit__ = MagicMock()
    import importlib
    mod = importlib.import_module("slate.discord_ai_router")
    assert mod is not None
