#!/usr/bin/env python3
# Modified: 2026-02-12T01:00:00Z | Author: COPILOT | Change: Spec 041 Phase 1 — EventWriter / EventReader tests
"""
Tests for the event-sourced security core: EventWriter, EventReader, chain hashing.

Covers:
  - FR-001: Append-only JSONL format
  - FR-002: Chain hashing and tamper detection
  - FR-003: Event dataclass serialization/deserialization
  - FR-014: Malformed line resilience
  - SC-001: All security decisions persisted
  - SC-003: Chain hash tamper detection
"""

import json
import os
import shutil
import tempfile
import uuid

import pytest

# Ensure workspace root on sys.path
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from slate.security.events import (
    GENESIS_HASH,
    SCHEMA_VERSION,
    EventReader,
    EventWriter,
    SecurityDecisionEvent,
    SecurityEvent,
    TaskStateChangedEvent,
    DiscordSecurityEvent,
    PipelineScanEvent,
    SnapshotEvent,
    _EVENT_REGISTRY,
)


@pytest.fixture
def tmp_event_dir(tmp_path):
    """Return a clean temporary directory for event storage."""
    d = tmp_path / ".slate_events"
    d.mkdir()
    return str(d)


# -----------------------------------------------------------------------
# SecurityEvent dataclass tests
# -----------------------------------------------------------------------


class TestSecurityEvent:
    def test_default_fields(self):
        e = SecurityEvent()
        assert e.schema_version == SCHEMA_VERSION
        assert e.event_type == "SecurityEvent"
        assert e.chain_hash == ""
        assert e.source_module == ""
        assert e.event_id  # UUID auto-generated
        assert e.timestamp  # ISO timestamp auto-generated

    def test_to_dict_roundtrip(self):
        e = SecurityEvent(source_module="test")
        d = e.to_dict()
        assert isinstance(d, dict)
        assert d["source_module"] == "test"
        assert d["event_type"] == "SecurityEvent"

    def test_from_dict_routes_to_subclass(self):
        d = {
            "event_type": "SecurityDecision",
            "event_id": str(uuid.uuid4()),
            "timestamp": "2026-01-01T00:00:00+00:00",
            "schema_version": 1,
            "chain_hash": "",
            "source_module": "action_guard",
            "action_type": "command",
            "content_hash": "abc",
            "decision": "allow",
            "rule_matched": "",
            "context": "",
            "rate_limit_remaining": -1,
        }
        event = SecurityEvent.from_dict(d)
        assert isinstance(event, SecurityDecisionEvent)
        assert event.decision == "allow"

    def test_from_dict_unknown_type_falls_back(self):
        d = {"event_type": "FutureEventType", "event_id": "x", "timestamp": "t"}
        event = SecurityEvent.from_dict(d)
        assert isinstance(event, SecurityEvent)
        assert event.event_id == "x"


class TestSecurityDecisionEvent:
    def test_defaults(self):
        e = SecurityDecisionEvent()
        assert e.event_type == "SecurityDecision"
        assert e.source_module == "action_guard"
        assert e.decision == ""

    def test_full_construction(self):
        e = SecurityDecisionEvent(
            action_type="command",
            content_hash="sha256:abc",
            decision="deny",
            rule_matched="destructive_pattern",
            context="rm -rf /",
        )
        assert e.decision == "deny"
        assert e.rule_matched == "destructive_pattern"


class TestTaskStateChangedEvent:
    def test_defaults(self):
        e = TaskStateChangedEvent()
        assert e.event_type == "TaskStateChanged"
        assert e.source_module == "workflow_manager"

    def test_full_construction(self):
        e = TaskStateChangedEvent(
            task_id="task-42",
            previous_status="in-progress",
            new_status="pending",
            reason="stale_auto_reset",
            actor="workflow_manager",
        )
        d = e.to_dict()
        assert d["task_id"] == "task-42"
        assert d["previous_status"] == "in-progress"
        assert d["new_status"] == "pending"


class TestEventRegistry:
    def test_all_types_registered(self):
        expected = {
            "SecurityEvent",
            "SecurityDecision",
            "TaskStateChanged",
            "DiscordSecurity",
            "PipelineScan",
            "Snapshot",
        }
        assert set(_EVENT_REGISTRY.keys()) == expected

    def test_registry_values_are_dataclasses(self):
        import dataclasses
        for cls in _EVENT_REGISTRY.values():
            assert dataclasses.is_dataclass(cls), f"{cls} is not a dataclass"


# -----------------------------------------------------------------------
# EventWriter tests
# -----------------------------------------------------------------------


class TestEventWriter:
    def test_creates_directory_structure(self, tmp_event_dir):
        writer = EventWriter(event_dir=tmp_event_dir)
        assert Path(tmp_event_dir).exists()
        assert (Path(tmp_event_dir) / "snapshots").exists()
        assert (Path(tmp_event_dir) / "archive").exists()

    def test_append_creates_file(self, tmp_event_dir):
        writer = EventWriter(event_dir=tmp_event_dir)
        e = SecurityEvent(source_module="test")
        writer.append(e)
        assert writer.event_path.exists()

    def test_append_sets_chain_hash(self, tmp_event_dir):
        writer = EventWriter(event_dir=tmp_event_dir)
        e = SecurityEvent(source_module="test")
        result = writer.append(e)
        assert result.chain_hash.startswith("sha256:")
        assert len(result.chain_hash) > 10

    def test_jsonl_format(self, tmp_event_dir):
        """FR-001: Each event is one JSON line."""
        writer = EventWriter(event_dir=tmp_event_dir)
        writer.append(SecurityEvent(source_module="a"))
        writer.append(SecurityEvent(source_module="b"))

        lines = writer.event_path.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 2
        for line in lines:
            data = json.loads(line)
            assert "event_id" in data
            assert "chain_hash" in data

    def test_chain_hash_links(self, tmp_event_dir):
        """FR-002: Each event's chain_hash depends on the previous one."""
        writer = EventWriter(event_dir=tmp_event_dir)
        e1 = writer.append(SecurityEvent(source_module="a"))
        e2 = writer.append(SecurityEvent(source_module="b"))
        # Chain hashes must differ (different events + different previous hash)
        assert e1.chain_hash != e2.chain_hash

    def test_sequence_increments(self, tmp_event_dir):
        writer = EventWriter(event_dir=tmp_event_dir)
        assert writer.sequence == 0
        writer.append(SecurityEvent())
        assert writer.sequence == 1
        writer.append(SecurityEvent())
        assert writer.sequence == 2

    def test_chain_recovery_on_reopen(self, tmp_event_dir):
        """Verify writer recovers chain state when reopened."""
        writer1 = EventWriter(event_dir=tmp_event_dir)
        e1 = writer1.append(SecurityEvent(source_module="first"))
        hash_after_first = writer1._last_hash

        # Open a new writer on the same file
        writer2 = EventWriter(event_dir=tmp_event_dir)
        assert writer2._last_hash == hash_after_first
        assert writer2.sequence == 1

    def test_genesis_hash_on_empty(self, tmp_event_dir):
        writer = EventWriter(event_dir=tmp_event_dir)
        assert writer._last_hash == GENESIS_HASH


# -----------------------------------------------------------------------
# EventReader tests
# -----------------------------------------------------------------------


class TestEventReader:
    def _write_events(self, tmp_event_dir, events):
        writer = EventWriter(event_dir=tmp_event_dir)
        for e in events:
            writer.append(e)
        return writer

    def test_replay_empty(self, tmp_event_dir):
        reader = EventReader(event_dir=tmp_event_dir)
        assert list(reader.replay()) == []

    def test_replay_returns_events(self, tmp_event_dir):
        self._write_events(tmp_event_dir, [
            SecurityDecisionEvent(decision="allow", action_type="cmd"),
            SecurityDecisionEvent(decision="deny", action_type="file"),
        ])
        reader = EventReader(event_dir=tmp_event_dir)
        events = list(reader.replay())
        assert len(events) == 2
        assert isinstance(events[0], SecurityDecisionEvent)
        assert events[0].decision == "allow"
        assert events[1].decision == "deny"

    def test_query_by_event_type(self, tmp_event_dir):
        self._write_events(tmp_event_dir, [
            SecurityDecisionEvent(decision="allow"),
            TaskStateChangedEvent(task_id="t1", new_status="pending"),
            SecurityDecisionEvent(decision="deny"),
        ])
        reader = EventReader(event_dir=tmp_event_dir)
        results = reader.query(event_type="TaskStateChanged")
        assert len(results) == 1
        assert results[0].task_id == "t1"

    def test_query_by_task_id(self, tmp_event_dir):
        self._write_events(tmp_event_dir, [
            TaskStateChangedEvent(task_id="t1", new_status="pending"),
            TaskStateChangedEvent(task_id="t2", new_status="completed"),
            TaskStateChangedEvent(task_id="t1", new_status="in-progress"),
        ])
        reader = EventReader(event_dir=tmp_event_dir)
        results = reader.query(task_id="t1")
        assert len(results) == 2
        assert all(e.task_id == "t1" for e in results)

    def test_query_with_limit(self, tmp_event_dir):
        self._write_events(tmp_event_dir, [
            SecurityDecisionEvent(decision="allow") for _ in range(10)
        ])
        reader = EventReader(event_dir=tmp_event_dir)
        results = reader.query(limit=3)
        assert len(results) == 3

    def test_count(self, tmp_event_dir):
        self._write_events(tmp_event_dir, [
            SecurityEvent() for _ in range(5)
        ])
        reader = EventReader(event_dir=tmp_event_dir)
        assert reader.count() == 5

    def test_count_empty(self, tmp_event_dir):
        reader = EventReader(event_dir=tmp_event_dir)
        assert reader.count() == 0


# -----------------------------------------------------------------------
# Tamper detection tests
# -----------------------------------------------------------------------


class TestTamperDetection:
    def _write_events(self, tmp_event_dir, events):
        writer = EventWriter(event_dir=tmp_event_dir)
        for e in events:
            writer.append(e)
        return writer

    def test_verify_chain_valid(self, tmp_event_dir):
        """SC-003: Valid chain passes verification."""
        self._write_events(tmp_event_dir, [
            SecurityDecisionEvent(decision="allow"),
            SecurityDecisionEvent(decision="deny"),
            TaskStateChangedEvent(task_id="t1", new_status="pending"),
        ])
        reader = EventReader(event_dir=tmp_event_dir)
        valid, count, error = reader.verify_chain()
        assert valid is True
        assert count == 3
        assert error == ""

    def test_verify_chain_detects_tampering(self, tmp_event_dir):
        """SC-003: Tampered event breaks chain verification."""
        self._write_events(tmp_event_dir, [
            SecurityDecisionEvent(decision="allow"),
            SecurityDecisionEvent(decision="deny"),
        ])
        reader = EventReader(event_dir=tmp_event_dir)

        # Tamper with the file: modify second line
        path = reader.event_path
        lines = path.read_text(encoding="utf-8").strip().split("\n")
        data = json.loads(lines[1])
        data["decision"] = "allow"  # Change deny → allow
        lines[1] = json.dumps(data, separators=(",", ":"))
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        valid, count, error = reader.verify_chain()
        assert valid is False
        assert "mismatch" in error.lower()

    def test_verify_chain_empty_log(self, tmp_event_dir):
        reader = EventReader(event_dir=tmp_event_dir)
        valid, count, error = reader.verify_chain()
        assert valid is True
        assert count == 0

    def test_verify_chain_detects_deleted_event(self, tmp_event_dir):
        """Removing an event from the middle breaks the chain."""
        self._write_events(tmp_event_dir, [
            SecurityEvent(source_module="a"),
            SecurityEvent(source_module="b"),
            SecurityEvent(source_module="c"),
        ])
        reader = EventReader(event_dir=tmp_event_dir)

        # Remove the second line
        path = reader.event_path
        lines = path.read_text(encoding="utf-8").strip().split("\n")
        del lines[1]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        valid, count, error = reader.verify_chain()
        assert valid is False

    def test_malformed_line_resilience(self, tmp_event_dir):
        """FR-014: Malformed lines are skipped during replay, not crash."""
        writer = EventWriter(event_dir=tmp_event_dir)
        writer.append(SecurityEvent(source_module="good1"))

        # Inject a malformed line
        path = writer.event_path
        with open(path, "a", encoding="utf-8") as f:
            f.write("NOT VALID JSON\n")

        writer.append(SecurityEvent(source_module="good2"))

        reader = EventReader(event_dir=tmp_event_dir)
        import warnings
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            events = list(reader.replay())
            # Should get 2 valid events + 1 warning for malformed line
            assert len(events) >= 2
            warned = any("Malformed" in str(warning.message) for warning in w)
            assert warned


# -----------------------------------------------------------------------
# Mixed event type tests
# -----------------------------------------------------------------------


class TestMixedEvents:
    def test_all_event_types_serialize_deserialize(self, tmp_event_dir):
        """All 6 event types can round-trip through JSONL."""
        events = [
            SecurityEvent(source_module="test"),
            SecurityDecisionEvent(decision="allow", action_type="cmd"),
            TaskStateChangedEvent(task_id="t1", new_status="pending", reason="init"),
            DiscordSecurityEvent(user_hash="u1", event_subtype="input_validated"),
            PipelineScanEvent(scan_direction="input", safe=True, risk_score=0.1),
            SnapshotEvent(snapshot_file="snap.json", event_sequence_number=42),
        ]
        writer = EventWriter(event_dir=tmp_event_dir)
        for e in events:
            writer.append(e)

        reader = EventReader(event_dir=tmp_event_dir)
        replayed = list(reader.replay())
        assert len(replayed) == 6

        # Verify correct types
        assert isinstance(replayed[0], SecurityEvent)
        assert isinstance(replayed[1], SecurityDecisionEvent)
        assert isinstance(replayed[2], TaskStateChangedEvent)
        assert isinstance(replayed[3], DiscordSecurityEvent)
        assert isinstance(replayed[4], PipelineScanEvent)
        assert isinstance(replayed[5], SnapshotEvent)

        # Verify field preservation
        assert replayed[2].task_id == "t1"
        assert replayed[3].user_hash == "u1"
        assert replayed[4].risk_score == 0.1
        assert replayed[5].event_sequence_number == 42

    def test_chain_integrity_across_types(self, tmp_event_dir):
        """Chain hash is valid across mixed event types."""
        events = [
            SecurityDecisionEvent(decision="allow"),
            TaskStateChangedEvent(task_id="t1", new_status="pending"),
            PipelineScanEvent(scan_direction="output", safe=False),
        ]
        writer = EventWriter(event_dir=tmp_event_dir)
        for e in events:
            writer.append(e)

        reader = EventReader(event_dir=tmp_event_dir)
        valid, count, error = reader.verify_chain()
        assert valid is True
        assert count == 3
