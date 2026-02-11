# Modified: 2026-02-07T13:40:00Z | Author: COPILOT | Change: Add test coverage for slate_runtime module
"""
Tests for slate/slate_runtime.py — integration checks, check_all results,
check_integration helper.
"""

import pytest
from unittest.mock import patch, MagicMock

from slate.slate_runtime import (
    check_integration,
    check_python,
    check_venv,
    check_all,
    INTEGRATIONS,
)


class TestCheckIntegration:
    """Tests for the check_integration helper."""

    def test_active_integration(self):
        result = check_integration("test", lambda: True)
        assert result["name"] == "test"
        assert result["status"] == "active"

    def test_inactive_integration(self):
        result = check_integration("test", lambda: False)
        assert result["status"] == "inactive"

    def test_error_integration(self):
        def boom():
            raise RuntimeError("fail")
        result = check_integration("test", boom)
        assert result["status"] == "error"
        assert "fail" in result["error"]

    def test_details_function(self):
        result = check_integration("python", lambda: True, lambda: "3.11.9")
        assert result["details"] == "3.11.9"

    def test_details_skipped_when_inactive(self):
        result = check_integration("python", lambda: False, lambda: "3.11.9")
        assert result["details"] is None


class TestCheckPython:
    """Tests for Python version check."""

    def test_python_version_ok(self):
        # We're running 3.11+ so this should pass
        assert check_python() is True


class TestCheckVenv:
    """Tests for venv check."""

    def test_venv_exists(self):
        # In workspace root, .venv exists
        assert check_venv() is True


# Modified: 2026-02-11T03:25:00-05:00 | Author: Gemini (Antigravity)
# Mock INTEGRATIONS for check_all tests — real checks import PyTorch which
# hangs on Windows (torch.distributed.tensor realpath issue)
_MOCK_INTEGRATIONS = [
    ("MockA", lambda: True, lambda: "ok"),
    ("MockB", lambda: False, None),
    ("MockC", lambda: True, lambda: "v1"),
]


class TestCheckAll:
    """Tests for check_all function."""

    @patch("slate.slate_runtime.INTEGRATIONS", _MOCK_INTEGRATIONS)
    def test_returns_integrations(self):
        results = check_all()
        assert "integrations" in results
        assert "summary" in results
        assert len(results["integrations"]) == len(_MOCK_INTEGRATIONS)

    @patch("slate.slate_runtime.INTEGRATIONS", _MOCK_INTEGRATIONS)
    def test_summary_counts(self):
        results = check_all()
        summary = results["summary"]
        assert summary["total"] == len(_MOCK_INTEGRATIONS)
        assert 0 <= summary["active"] <= summary["total"]

    @patch("slate.slate_runtime.INTEGRATIONS", _MOCK_INTEGRATIONS)
    def test_has_timestamp(self):
        results = check_all()
        assert "timestamp" in results


class TestIntegrationsList:
    """Tests for the INTEGRATIONS constant."""

    def test_twelve_integrations(self):
        # 12 integrations: Python, Venv, GPU, PyTorch, Transformers, Ollama,
        # LM Studio, ChromaDB, Copilot SDK, Semantic Kernel, GitHub Models, Kubernetes
        assert len(INTEGRATIONS) >= 12

    def test_integration_names(self):
        names = [i[0] for i in INTEGRATIONS]
        assert "Python 3.11+" in names
        assert "Virtual Env" in names
        assert "NVIDIA GPU" in names
        assert "PyTorch" in names
        assert "Ollama" in names
        assert "ChromaDB" in names
