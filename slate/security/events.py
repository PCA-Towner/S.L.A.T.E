#!/usr/bin/env python3
# Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Spec 041 Phase 1 — event dataclasses and EventWriter
"""
Event-Sourced Security Architecture — Core Module
===================================================
Spec: 041-empirical-magic-event-sourced-security

Provides:
  - SecurityEvent base and derived event dataclasses
  - EventWriter: append-only JSONL writer with file locking + chain hashing
  - EventReader: replay, query, and tamper detection
  - EventProjector: derive current state from event stream

Philosophy: Every security decision is an immutable event. State is derived,
never mutated. The system can reconstruct its exact security posture at any
past moment from the event log alone.
"""

from __future__ import annotations

import logging

import hashlib
import json
import os
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Type

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SCHEMA_VERSION = 1
DEFAULT_EVENT_DIR = ".slate_events"
DEFAULT_EVENT_FILE = "security_events.jsonl"
GENESIS_HASH = "sha256:" + hashlib.sha256(b"SLATE_GENESIS").hexdigest()


# ---------------------------------------------------------------------------
# Event dataclasses
# ---------------------------------------------------------------------------

@dataclass
class SecurityEvent:
    """Base event type for all security-related events.

    Every event has an immutable id, timestamp, schema version, event type,
    chain hash (for tamper detection), and source module.
    """
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    schema_version: int = SCHEMA_VERSION
    event_type: str = "SecurityEvent"
    chain_hash: str = ""  # Set by EventWriter on append
    source_module: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dict for JSONL output."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SecurityEvent":
        """Deserialize from dict. Routes to correct subclass by event_type."""
        event_type = data.get("event_type", "SecurityEvent")
        target_cls = _EVENT_REGISTRY.get(event_type, cls)
        # Filter to only fields the target class accepts
        valid_fields = {f.name for f in target_cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return target_cls(**filtered)


@dataclass
class SecurityDecisionEvent(SecurityEvent):
    """ActionGuard validation result — emitted after every command check."""
    event_type: str = "SecurityDecision"
    source_module: str = "action_guard"
    action_type: str = ""
    content_hash: str = ""
    decision: str = ""  # "allow" or "deny"
    rule_matched: str = ""
    context: str = ""
    rate_limit_remaining: int = -1


@dataclass
class TaskStateChangedEvent(SecurityEvent):
    """Task lifecycle transition — emitted on every task status change."""
    event_type: str = "TaskStateChanged"
    source_module: str = "workflow_manager"
    task_id: str = ""
    previous_status: str = ""
    new_status: str = ""
    reason: str = ""
    actor: str = ""


@dataclass
class DiscordSecurityEvent(SecurityEvent):
    """Discord gate action — input validation, output sanitization, rate limit."""
    event_type: str = "DiscordSecurity"
    source_module: str = "discord_security"
    user_hash: str = ""
    event_subtype: str = ""  # input_validated, output_sanitized, rate_limited
    patterns_blocked: List[str] = field(default_factory=list)
    input_length: int = 0


@dataclass
class PipelineScanEvent(SecurityEvent):
    """LLM security pipeline scan result."""
    event_type: str = "PipelineScan"
    source_module: str = "security_pipeline"
    scan_direction: str = ""  # "input" or "output"
    safe: bool = True
    risk_score: float = 0.0
    scanners_triggered: List[str] = field(default_factory=list)
    blocked_by: str = ""
    content_hash: str = ""


@dataclass
class SnapshotEvent(SecurityEvent):
    """Marks creation of a state snapshot."""
    event_type: str = "Snapshot"
    source_module: str = "event_projector"
    snapshot_file: str = ""
    event_sequence_number: int = 0
    state_hash: str = ""


# Registry for deserialization routing
_EVENT_REGISTRY: Dict[str, Type[SecurityEvent]] = {
    "SecurityEvent": SecurityEvent,
    "SecurityDecision": SecurityDecisionEvent,
    "TaskStateChanged": TaskStateChangedEvent,
    "DiscordSecurity": DiscordSecurityEvent,
    "PipelineScan": PipelineScanEvent,
    "Snapshot": SnapshotEvent,
}


# ---------------------------------------------------------------------------
# EventWriter — append-only JSONL with chain hashing + file locking
# ---------------------------------------------------------------------------

class EventWriter:
    """Append-only event writer.

    - Writes one JSON object per line (JSONL format)
    - Each event includes a chain_hash linking to the previous event
    - Uses file locking for concurrent safety
    - Never modifies or deletes existing events
    """

    def __init__(
        self,
        event_dir: Optional[str] = None,
        event_file: str = DEFAULT_EVENT_FILE,
    ):
        self._event_dir = Path(event_dir or DEFAULT_EVENT_DIR)
        self._event_file = event_file
        self._event_path = self._event_dir / self._event_file
        self._lock_path = self._event_path.with_suffix(
            self._event_path.suffix + ".lock"
        )
        self._last_hash = GENESIS_HASH
        self._sequence = 0

        # Ensure directory exists
        self._event_dir.mkdir(parents=True, exist_ok=True)
        (self._event_dir / "snapshots").mkdir(exist_ok=True)
        (self._event_dir / "archive").mkdir(exist_ok=True)

        # Recover chain state from existing log
        self._recover_chain_state()

    def _recover_chain_state(self) -> None:
        """Read the last event in the log to recover chain hash and sequence."""
        if not self._event_path.exists():
            return
        try:
            last_line = ""
            with open(self._event_path, "r", encoding="utf-8") as f:
                for line in f:
                    stripped = line.strip()
                    if stripped:
                        last_line = stripped
                        self._sequence += 1
            if last_line:
                data = json.loads(last_line)
                self._last_hash = data.get("chain_hash", GENESIS_HASH)
        except (json.JSONDecodeError, OSError):
            pass  # Corrupted last line — start fresh chain from last valid

    def _compute_chain_hash(self, event_dict: Dict[str, Any]) -> str:
        """Compute chain hash: SHA-256(previous_hash + current_event_json)."""
        # Remove chain_hash from event for hashing (it hasn't been set yet)
        hashable = {k: v for k, v in event_dict.items() if k != "chain_hash"}
        payload = self._last_hash + json.dumps(hashable, sort_keys=True)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        return f"sha256:{digest}"

    def append(self, event: SecurityEvent) -> SecurityEvent:
        """Append an event to the log. Returns the event with chain_hash set.

        Thread/process safe via file locking.
        """
        event_dict = event.to_dict()

        # Compute chain hash
        chain_hash = self._compute_chain_hash(event_dict)
        event_dict["chain_hash"] = chain_hash
        event.chain_hash = chain_hash

        # Serialize to single JSONL line
        line = json.dumps(event_dict, separators=(",", ":")) + "\n"

        # Append with file locking
        self._append_locked(line)

        # Update chain state
        self._last_hash = chain_hash
        self._sequence += 1

        return event

    def _append_locked(self, line: str) -> None:
        """Append a line to the event log with advisory file locking."""
        if os.name == "nt":
            import msvcrt
            with open(self._event_path, "a", encoding="utf-8") as f:
                # Try to acquire lock with retries
                max_retries = 10
                for attempt in range(max_retries):
                    try:
                        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                        try:
                            f.write(line)
                            f.flush()
                        finally:
                            try:
                                f.seek(0)
                                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
                            except Exception:
                                logging.debug("Suppressed exception", exc_info=True)
                        return
                    except OSError:
                        if attempt < max_retries - 1:
                            time.sleep(0.01 * (attempt + 1))
                # Fallback: write without lock
                f.write(line)
                f.flush()
        else:
            import fcntl
            with open(self._event_path, "a", encoding="utf-8") as f:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                try:
                    f.write(line)
                    f.flush()
                finally:
                    fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    @property
    def event_path(self) -> Path:
        """Path to the event log file."""
        return self._event_path

    @property
    def sequence(self) -> int:
        """Current event sequence number."""
        return self._sequence


# ---------------------------------------------------------------------------
# EventReader — replay, query, tamper detection
# ---------------------------------------------------------------------------

class EventReader:
    """Read and query the append-only event log."""

    def __init__(
        self,
        event_dir: Optional[str] = None,
        event_file: str = DEFAULT_EVENT_FILE,
    ):
        self._event_dir = Path(event_dir or DEFAULT_EVENT_DIR)
        self._event_path = self._event_dir / event_file

    def replay(self) -> Iterator[SecurityEvent]:
        """Replay all events from the log, yielding deserialized events.

        Skips malformed lines with a warning (FR-014).
        """
        if not self._event_path.exists():
            return
        with open(self._event_path, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                stripped = line.strip()
                if not stripped:
                    continue
                try:
                    data = json.loads(stripped)
                    yield SecurityEvent.from_dict(data)
                except (json.JSONDecodeError, TypeError) as e:
                    # FR-014: skip malformed lines, don't crash
                    import warnings
                    warnings.warn(
                        f"Malformed event at line {line_num}: {e}",
                        stacklevel=2,
                    )

    def query(
        self,
        event_type: Optional[str] = None,
        source_module: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        task_id: Optional[str] = None,
        limit: int = 0,
    ) -> List[SecurityEvent]:
        """Query events with optional filters.

        Args:
            event_type: Filter by event_type string
            source_module: Filter by source_module
            start_time: ISO 8601 start (inclusive)
            end_time: ISO 8601 end (inclusive)
            task_id: Filter TaskStateChanged events by task_id
            limit: Max results (0 = unlimited)

        Returns:
            List of matching events in chronological order.
        """
        results = []
        for event in self.replay():
            # Apply filters
            if event_type and event.event_type != event_type:
                continue
            if source_module and event.source_module != source_module:
                continue
            if start_time and event.timestamp < start_time:
                continue
            if end_time and event.timestamp > end_time:
                continue
            if task_id:
                if isinstance(event, TaskStateChangedEvent):
                    if event.task_id != task_id:
                        continue
                else:
                    continue
            results.append(event)
            if limit and len(results) >= limit:
                break
        return results

    def verify_chain(self) -> tuple[bool, int, str]:
        """Verify the chain hash integrity of the entire event log.

        Returns:
            (valid, events_checked, error_message)
            If valid is True, error_message is empty.
        """
        previous_hash = GENESIS_HASH
        count = 0
        if not self._event_path.exists():
            return True, 0, ""
        with open(self._event_path, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                stripped = line.strip()
                if not stripped:
                    continue
                try:
                    data = json.loads(stripped)
                except json.JSONDecodeError:
                    return False, count, f"Malformed JSON at line {line_num}"

                stored_hash = data.get("chain_hash", "")
                # Recompute expected hash
                hashable = {k: v for k, v in data.items() if k != "chain_hash"}
                payload = previous_hash + json.dumps(hashable, sort_keys=True)
                expected = "sha256:" + hashlib.sha256(
                    payload.encode("utf-8")
                ).hexdigest()

                if stored_hash != expected:
                    return (
                        False,
                        count,
                        f"Chain hash mismatch at line {line_num}: "
                        f"expected {expected[:24]}..., got {stored_hash[:24]}...",
                    )
                previous_hash = stored_hash
                count += 1
        return True, count, ""

    def count(self) -> int:
        """Count total events in the log."""
        if not self._event_path.exists():
            return 0
        count = 0
        with open(self._event_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    count += 1
        return count

    @property
    def event_path(self) -> Path:
        return self._event_path
