# Modified: 2026-02-11T02:20:00-05:00 | Author: Gemini (Antigravity) | Change: Fix mocks to target actual API
# Other AIs: include your own timestamp when modifying this file.

import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path
from slate.slate_uv import (
    get_uv_version,
    get_lock_package_count,
    get_status,
    UVStatus,
)


def test_get_lock_package_count_no_file():
    """When uv.lock doesn't exist, returns 0."""
    with patch("slate.slate_uv.UV_LOCK", Path("/nonexistent/uv.lock")):
        assert get_lock_package_count() == 0


def test_get_lock_package_count_with_file(tmp_path):
    """Count [[package]] entries in uv.lock."""
    lock_file = tmp_path / "uv.lock"
    lock_file.write_text('[[package]]\nname = "foo"\n\n[[package]]\nname = "bar"\n')
    with patch("slate.slate_uv.UV_LOCK", lock_file):
        count = get_lock_package_count()
        assert count == 2


def test_get_uv_version_installed():
    """When uv is installed, returns version string."""
    with patch("slate.slate_uv._run", return_value=(0, "uv 0.6.3")):
        version = get_uv_version()
        assert version == "uv 0.6.3"


def test_get_uv_version_not_installed():
    """When uv is not installed, returns empty string."""
    with patch("slate.slate_uv._run", return_value=(-1, "Command not found: uv")):
        version = get_uv_version()
        assert version == ""


def test_get_status_returns_uv_status():
    """get_status returns a UVStatus dataclass."""
    status = get_status()
    assert isinstance(status, UVStatus)
    assert isinstance(status.uv_installed, bool)
    assert isinstance(status.lock_packages, int)