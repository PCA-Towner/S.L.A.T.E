#!/usr/bin/env python3
# Modified: 2026-02-12T01:00:00Z | Author: COPILOT | Change: Spec 041 Phase 1 — ActionGuard event emission integration tests
"""
Tests verifying ActionGuard emits SecurityDecisionEvent on every validation.

Covers:
  - SC-001: Every security decision persisted to JSONL
  - SC-002: Audit log + event log consistency
  - ActionGuard._emit_security_event round-trip
"""

import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from slate.action_guard import ActionGuard
from slate.security.events import EventReader, EventWriter, SecurityDecisionEvent


@pytest.fixture
def tmp_event_dir(tmp_path):
    d = tmp_path / ".slate_events"
    d.mkdir()
    return str(d)


@pytest.fixture
def guard_with_events(tmp_event_dir):
    """ActionGuard that writes events to a temp directory."""
    guard = ActionGuard()
    # Inject a writer pointing at the temp dir
    guard._event_writer = EventWriter(event_dir=tmp_event_dir)
    return guard, tmp_event_dir


class TestActionGuardEventEmission:
    def test_allowed_action_emits_event(self, guard_with_events):
        guard, event_dir = guard_with_events
        result = guard.validate_action("command", "echo hello")
        assert result.allowed is True

        reader = EventReader(event_dir=event_dir)
        events = list(reader.replay())
        assert len(events) >= 1
        # Last event should be the security decision
        decision_events = [e for e in events if isinstance(e, SecurityDecisionEvent)]
        assert len(decision_events) >= 1
        last = decision_events[-1]
        assert last.decision == "allow"
        assert last.event_type == "SecurityDecision"

    def test_denied_action_emits_event(self, guard_with_events):
        guard, event_dir = guard_with_events
        # rm -rf / is a blocked pattern
        result = guard.validate_action("command", "rm -rf /")
        assert result.allowed is False

        reader = EventReader(event_dir=event_dir)
        events = list(reader.replay())
        decision_events = [e for e in events if isinstance(e, SecurityDecisionEvent)]
        assert len(decision_events) >= 1
        last = decision_events[-1]
        assert last.decision == "deny"
        assert last.rule_matched != ""

    def test_multiple_validations_appended(self, guard_with_events):
        guard, event_dir = guard_with_events
        guard.validate_action("command", "echo safe")
        guard.validate_action("command", "ls")
        guard.validate_action("command", "rm -rf /")  # denied
        guard.validate_action("command", "echo ok")

        reader = EventReader(event_dir=event_dir)
        events = list(reader.replay())
        decision_events = [e for e in events if isinstance(e, SecurityDecisionEvent)]
        assert len(decision_events) == 4
        # Verify chain integrity
        valid, count, error = reader.verify_chain()
        assert valid is True
        assert count == 4

    def test_event_has_content_hash(self, guard_with_events):
        guard, event_dir = guard_with_events
        guard.validate_action("command", "echo hello world")

        reader = EventReader(event_dir=event_dir)
        events = list(reader.replay())
        assert len(events) >= 1
        last = events[-1]
        assert isinstance(last, SecurityDecisionEvent)
        assert last.content_hash.startswith("sha256:")

    def test_audit_log_and_event_log_consistent(self, guard_with_events):
        """SC-002: In-memory audit log and persistent event log must agree."""
        guard, event_dir = guard_with_events
        guard.validate_action("command", "echo hello")
        guard.validate_action("command", "rm -rf /")

        # In-memory audit
        audit = guard.get_audit_log()
        assert len(audit) >= 2

        # Persistent events
        reader = EventReader(event_dir=event_dir)
        events = [e for e in reader.replay() if isinstance(e, SecurityDecisionEvent)]
        assert len(events) >= 2

        # Decisions must match
        for audit_entry, event in zip(audit[-2:], events[-2:]):
            expected = "allow" if audit_entry.allowed else "deny"
            assert event.decision == expected

    def test_event_emission_failure_does_not_break_guard(self, tmp_path):
        """Event emission is fire-and-forget — broken writer must not affect validation."""
        guard = ActionGuard()
        # Give it an un-writable path
        bad_dir = str(tmp_path / "no_exist" / "deep" / "path")
        try:
            guard._event_writer = EventWriter(event_dir=bad_dir)
        except Exception:
            # EventWriter might fail to create dirs on some platforms
            guard._event_writer = None

        # Validate should still work even if event writing fails
        result = guard.validate_action("command", "echo safe")
        assert result.allowed is True
