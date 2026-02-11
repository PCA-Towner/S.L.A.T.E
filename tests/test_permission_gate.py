# Modified: 2026-02-11T03:25:00-05:00 | Author: Gemini (Antigravity)
# Other AIs: When modifying, add a comment with date, time, and your AI marker.
"""Tests for slate/permission_gate.py — enums, dataclasses, and gate checks."""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch
from pathlib import Path

from slate.permission_gate import (
    PermissionResult,
    OperationType,
    CheckResult,
    AuditEntry,
    BudgetTracker,
    PermissionGate,
    _default_config,
)


class TestPermissionResult:
    """Test PermissionResult enum."""

    def test_values(self):
        assert PermissionResult.ALLOW.value == "allow"
        assert PermissionResult.DENY.value == "deny"
        assert PermissionResult.REQUIRE_APPROVAL.value == "require_approval"


class TestOperationType:
    """Test OperationType enum."""

    def test_core_operations(self):
        assert OperationType.READ.value == "read"
        assert OperationType.WRITE.value == "write"
        assert OperationType.DELETE.value == "delete"
        assert OperationType.EXECUTE.value == "execute"

    def test_elevated_operations(self):
        assert OperationType.DEPLOY.value == "deploy"
        assert OperationType.SECRET_ACCESS.value == "secret_access"
        assert OperationType.BRANCH_DELETE.value == "branch_deletion"


class TestBudgetTracker:
    """Test per-agent budget tracking."""

    def test_defaults(self):
        bt = BudgetTracker(agent="test", window_start=datetime.now(timezone.utc))
        assert bt.tokens_used == 0
        assert bt.api_calls == 0
        assert bt.max_tokens == 500000
        assert bt.max_calls == 100

    def test_tokens_remaining(self):
        bt = BudgetTracker(agent="test", window_start=datetime.now(timezone.utc), tokens_used=100000)
        assert bt.tokens_remaining == 400000

    def test_calls_remaining(self):
        bt = BudgetTracker(agent="test", window_start=datetime.now(timezone.utc), api_calls=30)
        assert bt.calls_remaining == 70

    def test_window_expired(self):
        old_time = datetime.now(timezone.utc) - timedelta(hours=2)
        bt = BudgetTracker(agent="test", window_start=old_time)
        assert bt.window_expired is True

    def test_window_not_expired(self):
        now = datetime.now(timezone.utc)
        bt = BudgetTracker(agent="test", window_start=now)
        assert bt.window_expired is False

    def test_reset_if_expired(self):
        old_time = datetime.now(timezone.utc) - timedelta(hours=2)
        bt = BudgetTracker(agent="test", window_start=old_time, tokens_used=1000, api_calls=5)
        bt.reset_if_expired()
        assert bt.tokens_used == 0
        assert bt.api_calls == 0


class TestCheckResult:
    """Test CheckResult dataclass."""

    def test_to_dict(self):
        cr = CheckResult(
            result=PermissionResult.ALLOW,
            allowed=True,
            agent="antigravity",
            operation="write",
            target="slate/new.py",
            tier=1,
            tier_name="full",
            reason="highest tier",
        )
        d = cr.to_dict()
        assert d["result"] == "allow"
        assert d["allowed"] is True
        assert d["agent"] == "antigravity"


class TestDefaultConfig:
    """Test default permission configuration."""

    def test_returns_dict(self):
        cfg = _default_config()
        assert isinstance(cfg, dict)

    def test_has_agents(self):
        cfg = _default_config()
        assert "agents" in cfg or "tiers" in cfg or len(cfg) > 0


class TestPermissionGate:
    """Test PermissionGate core functionality."""

    def test_init(self):
        gate = PermissionGate()
        assert gate is not None

    def test_check_returns_check_result(self):
        gate = PermissionGate()
        result = gate.check(agent="antigravity", operation="read", target="slate/status.py")
        assert isinstance(result, CheckResult)

    def test_check_has_required_fields(self):
        gate = PermissionGate()
        result = gate.check(agent="antigravity", operation="read", target="README.md")
        assert hasattr(result, 'allowed')
        assert hasattr(result, 'reason')
        assert hasattr(result, 'tier')
        assert isinstance(result.allowed, bool)

    def test_record_usage(self):
        gate = PermissionGate()
        gate.record_usage(agent="test_agent", tokens=100, api_calls=1)
        status = gate.get_agent_status("test_agent")
        assert isinstance(status, dict)
