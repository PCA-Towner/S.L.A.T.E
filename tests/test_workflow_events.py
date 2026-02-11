#!/usr/bin/env python3
# Modified: 2026-02-12T01:00:00Z | Author: COPILOT | Change: Spec 041 Phase 1 — WorkflowManager event emission tests
"""
Tests verifying SlateWorkflowManager emits TaskStateChangedEvent on state mutations.

Covers:
  - SC-004: Task state changes reconstructable from events
  - SC-010: current_tasks.json is a derived projection (events are source of truth)
  - Stale-task reset → event emission
  - Task archival → event emission
"""

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from slate.security.events import EventReader, EventWriter, TaskStateChangedEvent
from slate.slate_workflow_manager import SlateWorkflowManager


@pytest.fixture
def manager_with_events(tmp_path):
    """Create a WorkflowManager that uses temp dirs for tasks and events."""
    mgr = SlateWorkflowManager()
    # Override file paths to temp
    mgr.TASK_FILE = tmp_path / "current_tasks.json"
    mgr.ARCHIVE_FILE = tmp_path / "archive" / "archived_tasks.json"
    mgr.ARCHIVE_FILE.parent.mkdir(parents=True, exist_ok=True)
    mgr.ARCHIVE_FILE.write_text('{"archived": [], "last_archive": null}', encoding="utf-8")

    # Wire event writer to temp dir
    event_dir = str(tmp_path / ".slate_events")
    mgr._event_writer = EventWriter(event_dir=event_dir)
    return mgr, event_dir


def _make_tasks(tasks_data, task_file):
    """Write a current_tasks.json for testing."""
    data = {
        "tasks": tasks_data,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    task_file.write_text(json.dumps(data, indent=2), encoding="utf-8")


class TestWorkflowManagerEventEmission:
    def test_stale_task_reset_emits_event(self, manager_with_events):
        """Stale tasks reset to 'pending' should emit TaskStateChangedEvent."""
        mgr, event_dir = manager_with_events
        stale_time = (datetime.now(timezone.utc) - timedelta(hours=5)).isoformat()
        _make_tasks([
            {
                "id": "task-1",
                "title": "Stale work item",
                "status": "in-progress",
                "picked_up_at": stale_time,
            }
        ], mgr.TASK_FILE)

        result = mgr.cleanup()
        assert len(result["reset"]) == 1

        reader = EventReader(event_dir=event_dir)
        events = [e for e in reader.replay() if isinstance(e, TaskStateChangedEvent)]
        assert len(events) == 1
        ev = events[0]
        assert ev.task_id == "task-1"
        assert ev.previous_status == "in-progress"
        assert ev.new_status == "pending"
        assert ev.reason == "stale_auto_reset"

    def test_test_task_removal_emits_event(self, manager_with_events):
        """Test tasks removed during cleanup emit TaskStateChangedEvent with archived status."""
        mgr, event_dir = manager_with_events
        _make_tasks([
            {
                "id": "task-2",
                "title": "Test Task for validation",
                "status": "pending",
            }
        ], mgr.TASK_FILE)

        result = mgr.cleanup()
        assert len(result["removed"]) == 1

        reader = EventReader(event_dir=event_dir)
        events = [e for e in reader.replay() if isinstance(e, TaskStateChangedEvent)]
        assert len(events) == 1
        ev = events[0]
        assert ev.task_id == "task-2"
        assert ev.new_status == "archived"
        assert "test_task" in ev.reason

    def test_deprecated_task_removal_emits_event(self, manager_with_events):
        """Deprecated tasks emit TaskStateChangedEvent with cleanup:deprecated reason."""
        mgr, event_dir = manager_with_events
        _make_tasks([
            {
                "id": "task-3",
                "title": "Fix aurora_core module",
                "status": "pending",
            }
        ], mgr.TASK_FILE)

        result = mgr.cleanup()
        assert len(result["removed"]) == 1

        reader = EventReader(event_dir=event_dir)
        events = [e for e in reader.replay() if isinstance(e, TaskStateChangedEvent)]
        assert len(events) == 1
        ev = events[0]
        assert ev.task_id == "task-3"
        assert ev.new_status == "archived"
        assert "deprecated" in ev.reason

    def test_mixed_cleanup_emits_multiple_events(self, manager_with_events):
        """Multiple tasks cleaned up should emit corresponding events."""
        mgr, event_dir = manager_with_events
        stale_time = (datetime.now(timezone.utc) - timedelta(hours=5)).isoformat()
        _make_tasks([
            {
                "id": "task-a",
                "title": "Healthy task",
                "status": "pending",
            },
            {
                "id": "task-b",
                "title": "Test Task temporary",
                "status": "completed",
            },
            {
                "id": "task-c",
                "title": "Stale work",
                "status": "in-progress",
                "picked_up_at": stale_time,
            },
        ], mgr.TASK_FILE)

        result = mgr.cleanup()
        # task-a kept, task-b removed (test), task-c reset (stale)
        assert len(result["kept"]) == 1
        assert len(result["removed"]) == 1
        assert len(result["reset"]) == 1

        reader = EventReader(event_dir=event_dir)
        events = [e for e in reader.replay() if isinstance(e, TaskStateChangedEvent)]
        assert len(events) == 2  # 1 archived + 1 reset

        # Check specific events
        archived = [e for e in events if e.new_status == "archived"]
        reset = [e for e in events if e.new_status == "pending"]
        assert len(archived) == 1
        assert len(reset) == 1
        assert archived[0].task_id == "task-b"
        assert reset[0].task_id == "task-c"

    def test_dry_run_does_not_emit_events(self, manager_with_events):
        """Dry-run cleanup should NOT emit any events."""
        mgr, event_dir = manager_with_events
        _make_tasks([
            {
                "id": "task-dry",
                "title": "Test Task dry run",
                "status": "pending",
            }
        ], mgr.TASK_FILE)

        result = mgr.cleanup(dry_run=True)
        assert len(result["removed"]) == 1  # Would remove

        reader = EventReader(event_dir=event_dir)
        events = list(reader.replay())
        assert len(events) == 0  # But no events emitted

    def test_chain_integrity_after_cleanup(self, manager_with_events):
        """Chain hash must be valid after cleanup events."""
        mgr, event_dir = manager_with_events
        stale_time = (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat()
        _make_tasks([
            {
                "id": "t1",
                "title": "Test Task 1",
                "status": "pending",
            },
            {
                "id": "t2",
                "title": "Stale item",
                "status": "in-progress",
                "picked_up_at": stale_time,
            },
            {
                "id": "t3",
                "title": "Fix aurora_core thing",
                "status": "pending",
            },
        ], mgr.TASK_FILE)

        mgr.cleanup()

        reader = EventReader(event_dir=event_dir)
        valid, count, error = reader.verify_chain()
        assert valid is True
        assert count >= 2  # At least test_task removal + stale reset + deprecated
        assert error == ""

    def test_healthy_tasks_produce_no_events(self, manager_with_events):
        """Cleanup with only healthy tasks should emit zero events."""
        mgr, event_dir = manager_with_events
        _make_tasks([
            {
                "id": "task-ok",
                "title": "Normal healthy task",
                "status": "pending",
            }
        ], mgr.TASK_FILE)

        result = mgr.cleanup()
        assert len(result["kept"]) == 1
        assert len(result["removed"]) == 0
        assert len(result["reset"]) == 0

        reader = EventReader(event_dir=event_dir)
        events = list(reader.replay())
        assert len(events) == 0
