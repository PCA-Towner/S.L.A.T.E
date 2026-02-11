# Modified: 2026-02-11T02:20:00-05:00 | Author: Gemini (Antigravity) | Change: Fix mocks to target actual API
# Expanded: 2026-02-11 | Author: Claude Opus 4.6 | Change: Add lock/sync/verify/benchmark and error path tests
# Other AIs: include your own timestamp when modifying this file.

import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path
from slate.slate_uv import (
    get_uv_version,
    get_lock_package_count,
    get_status,
    lock,
    sync,
    verify,
    benchmark,
    _run,
    UVStatus,
)


# ── Existing tests ────────────────────────────────────────────────────

def test_get_lock_package_count_no_file():
    with patch("slate.slate_uv.UV_LOCK", Path("/nonexistent/uv.lock")):
        assert get_lock_package_count() == 0

def test_get_lock_package_count_with_file(tmp_path):
    lock_file = tmp_path / "uv.lock"
    lock_file.write_text('[[package]]\nname = "foo"\n\n[[package]]\nname = "bar"\n')
    with patch("slate.slate_uv.UV_LOCK", lock_file):
        assert get_lock_package_count() == 2

def test_get_uv_version_installed():
    with patch("slate.slate_uv._run", return_value=(0, "uv 0.6.3")):
        assert get_uv_version() == "uv 0.6.3"

def test_get_uv_version_not_installed():
    with patch("slate.slate_uv._run", return_value=(-1, "Command not found: uv")):
        assert get_uv_version() == ""

def test_get_status_returns_uv_status():
    status = get_status()
    assert isinstance(status, UVStatus)
    assert isinstance(status.uv_installed, bool)

# ── _run error paths ──────────────────────────────────────────────────

def test_run_command_not_found():
    with patch("slate.slate_uv.subprocess.run", side_effect=FileNotFoundError("uv")):
        code, output = _run(["uv", "--version"])
    assert code == -1 and "not found" in output.lower()

def test_run_timeout():
    import subprocess
    with patch("slate.slate_uv.subprocess.run",
               side_effect=subprocess.TimeoutExpired(cmd=["uv"], timeout=60)):
        code, output = _run(["uv", "lock"], timeout=60)
    assert code == -2 and "timed out" in output.lower()

# ── lock() ────────────────────────────────────────────────────────────

def test_lock_success():
    with patch("slate.slate_uv._run", return_value=(0, "Resolved 42 packages")):
        ok, output = lock()
    assert ok is True and "42" in output

def test_lock_failure():
    with patch("slate.slate_uv._run", return_value=(1, "error: no pyproject.toml found")):
        ok, _ = lock()
    assert ok is False

def test_lock_prerelease_flag():
    with patch("slate.slate_uv._run", return_value=(0, "ok")) as m:
        lock(prerelease=True)
    assert "--prerelease=allow" in m.call_args[0][0]

def test_lock_no_prerelease():
    with patch("slate.slate_uv._run", return_value=(0, "ok")) as m:
        lock(prerelease=False)
    assert "--prerelease=allow" not in m.call_args[0][0]

# ── sync() ────────────────────────────────────────────────────────────

def test_sync_success():
    with patch("slate.slate_uv._run", return_value=(0, "Installed 20 packages")):
        ok, _ = sync()
    assert ok is True

def test_sync_dry_run():
    with patch("slate.slate_uv._run", return_value=(0, "Would install 5")) as m:
        sync(dry_run=True)
    assert "--dry-run" in m.call_args[0][0]

# ── verify() ──────────────────────────────────────────────────────────

def test_verify_no_lockfile():
    with patch("slate.slate_uv.UV_LOCK", Path("/nonexistent/uv.lock")):
        ok, msg = verify()
    assert ok is False and "not found" in msg.lower()

def test_verify_success():
    with patch("slate.slate_uv.UV_LOCK") as ml, \
         patch("slate.slate_uv._run", return_value=(0, "Resolved")):
        ml.exists.return_value = True
        ok, msg = verify()
    assert ok is True and "matches" in msg.lower()

def test_verify_mismatch():
    with patch("slate.slate_uv.UV_LOCK") as ml, \
         patch("slate.slate_uv._run", return_value=(1, "Lock file out of date")):
        ml.exists.return_value = True
        ok, msg = verify()
    assert ok is False

# ── benchmark() ───────────────────────────────────────────────────────

def test_benchmark_returns_timing_keys():
    with patch("slate.slate_uv._run", return_value=(0, "ok")):
        results = benchmark()
    assert all(k in results for k in ["uv_lock_ms", "uv_sync_ms", "pip_check_ms"])

# ── get_status mocked ────────────────────────────────────────────────

def test_get_status_all_missing():
    with patch("slate.slate_uv.get_uv_version", return_value=""), \
         patch("slate.slate_uv.UV_LOCK") as ml, \
         patch("slate.slate_uv.PYPROJECT") as mp, \
         patch("slate.slate_uv.VENV_DIR") as mv, \
         patch("slate.slate_uv.REQUIREMENTS_LOCK") as mr, \
         patch("slate.slate_uv.get_lock_package_count", return_value=0):
        ml.exists.return_value = False
        mp.exists.return_value = False
        mv.exists.return_value = False
        mr.exists.return_value = False
        status = get_status()
    assert status.uv_installed is False and status.lock_packages == 0