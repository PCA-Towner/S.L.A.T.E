# Feature Specification: Empirical Magic — Event-Sourced Security Architecture

**Feature Branch**: `041-empirical-magic-event-sourced-security`
**Created**: 2026-02-11
**Status**: Draft
**Input**: User description: "Ensure empirical magic has safety layers — convert SLATE security from mutable-state to event-sourced architecture with append-only audit trails, immutable event logs, and full state reconstruction capability."

## Philosophy

**Empirical Magic** = the emergent safety behavior that arises when individually tested, measured, and proven security layers compose into defense-in-depth that exceeds the sum of its parts.

This specification converts SLATE's security architecture from **metaphysical programming** (mutable entities with identity, destructive state updates, read-modify-write patterns) to **empirical programming** (append-only event streams, immutable facts, state derived from event replay).

### Core Principle

> Every security decision is an immutable event. State is derived, never mutated. The system can reconstruct its exact security posture at any past moment from the event log alone.

### Why This Matters

SLATE currently has 7 security layers across 5,482 lines of code. The layers work. But they operate on mutable state:

| Current Problem | Impact |
|----------------|--------|
| `current_tasks.json` mutated in place via read-modify-write | Can't answer "what was the task list at 3pm yesterday?" |
| ActionGuard audit log is in-memory only, lost on restart | No persistent security audit trail |
| Discord audit log uses destructive truncation at 10K entries | Old security events permanently deleted |
| Stale task reset deletes timestamps (`task.pop("picked_up_at")`) | History of task state transitions lost |
| Security pipeline results not persisted | Can't audit past scan decisions |
| No file locking on Discord audit writes | Race condition on concurrent writes |

**The empirical approach**: every state change becomes an appended event. Current state is a projection of all events. Nothing is deleted. Everything is auditable.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Security Audit Trail (Priority: P1)

A SLATE operator investigates a security incident. They need to know exactly what ActionGuard blocked, when, why, and what the system state was at that moment. Currently this information is lost on process restart.

**Why this priority**: Without persistent, immutable audit trails, SLATE's security is unverifiable. The constitution (Section III-C) mandates transparency and auditability. This is the foundation everything else builds on.

**Independent Test**: Run ActionGuard validation on 100 commands (mix of allowed and blocked), restart the process, then query the event log. All 100 decisions must be recoverable with timestamps, reasons, and context.

**Acceptance Scenarios**:

1. **Given** ActionGuard validates a Bash command, **When** the validation completes, **Then** an immutable `SecurityDecision` event is appended to the event log with: timestamp, action_type, content_hash, decision (allow/deny), rule_matched, and context.
2. **Given** the SLATE process restarts, **When** the operator queries the audit trail, **Then** all previous security decisions are available from the persistent event log.
3. **Given** 50,000 events exist in the log, **When** the operator queries events for a specific time range, **Then** results return in under 200ms.
4. **Given** an event has been written to the log, **When** any process attempts to modify or delete it, **Then** the operation fails — events are append-only and immutable.

---

### User Story 2 — Task State Reconstruction (Priority: P1)

A workflow manager needs to understand why a task transitioned from "in-progress" to "pending." Currently, the stale task cleanup performs destructive mutations (`task.pop("picked_up_at")`) and the history is lost.

**Why this priority**: Task state transitions are core to SLATE's workflow system. Without event history, debugging workflow issues requires guesswork instead of evidence.

**Independent Test**: Create a task, transition it through all states (pending -> in-progress -> stale-reset -> pending -> in-progress -> completed), then reconstruct the full state history from the event log alone. Every transition must be recoverable with timestamp and reason.

**Acceptance Scenarios**:

1. **Given** a task exists in `current_tasks.json`, **When** its status changes, **Then** a `TaskStateChanged` event is appended with: task_id, previous_status, new_status, timestamp, reason, and actor (human/workflow/stale-cleanup).
2. **Given** a task has been through 5 state transitions, **When** the operator queries the event log for that task_id, **Then** all 5 transitions are returned in chronological order.
3. **Given** a stale cleanup resets a task, **When** the event is recorded, **Then** the reason field contains "stale_cleanup: in-progress > 4h" and the original timestamps are preserved in the event (not deleted).
4. **Given** the event log, **When** the system replays events up to timestamp T, **Then** the reconstructed task list matches what `current_tasks.json` contained at time T.

---

### User Story 3 — Discord Security Event Stream (Priority: P2)

The Discord security gate processes thousands of inputs/outputs. Currently, the audit log uses a read-modify-write pattern on a JSON array with destructive truncation at 10K entries and no file locking.

**Why this priority**: The Discord bot is the public-facing attack surface. Its security events must be reliably recorded without data loss, race conditions, or truncation.

**Independent Test**: Simulate 100 concurrent Discord commands writing audit events simultaneously. Verify zero events are lost, no file corruption occurs, and all events are recoverable.

**Acceptance Scenarios**:

1. **Given** the Discord security gate processes an input, **When** it validates and sanitizes, **Then** a `DiscordSecurityEvent` is appended to an append-only log file (JSONL format, one event per line).
2. **Given** two processes write Discord audit events concurrently, **When** both writes complete, **Then** both events are present in the log with no corruption or interleaving.
3. **Given** the event log contains 100K+ events, **When** the system needs current rate-limit state, **Then** it derives the state from a windowed event query (last 60 seconds) instead of maintaining mutable counters.
4. **Given** old events exist beyond a retention period, **When** the system compacts, **Then** it writes a snapshot and archives old events to a separate file — never deletes them.

---

### User Story 4 — Security Pipeline Persistence (Priority: P2)

The `SecurityPipeline` in `security_integrations.py` scans all LLM inputs/outputs for prompt injection, harmful content, and PII. Currently, individual scan results are not persisted — only in-memory counters.

**Why this priority**: If a prompt injection attempt occurs, there's no record of it after the process ends. This blindspot makes threat analysis impossible.

**Independent Test**: Run 50 LLM requests through the security pipeline (including 10 adversarial prompts), restart the process, then query the event log for all blocked requests. All 10 blocks must be recoverable.

**Acceptance Scenarios**:

1. **Given** the security pipeline scans an LLM input, **When** the scan completes, **Then** a `PipelineScanEvent` is appended with: timestamp, scan_type (input/output), safe (bool), risk_score, scanners_triggered, and content_hash (not content — no PII in logs).
2. **Given** a prompt injection is detected, **When** the event is recorded, **Then** the event includes: injection_type, matched_pattern, blocked_by scanner name, and severity.
3. **Given** the operator queries "show all blocked requests in the last 24 hours", **When** the query executes, **Then** results include all blocked events with reasons, sorted by timestamp.

---

### User Story 5 — State Projection & Snapshots (Priority: P3)

As event logs grow, replaying from the beginning becomes expensive. The system needs periodic snapshots to enable fast state reconstruction without sacrificing the full event history.

**Why this priority**: Event sourcing without snapshots becomes a performance liability at scale. This ensures the architecture remains practical as SLATE matures.

**Independent Test**: Generate 100K events, create a snapshot, then verify that state reconstruction from snapshot + subsequent events produces identical results to full replay.

**Acceptance Scenarios**:

1. **Given** the event log contains N events, **When** a snapshot is triggered (manual or automatic at configurable threshold), **Then** the current derived state is written as a snapshot file with the event sequence number it was derived from.
2. **Given** a snapshot exists at sequence number S, **When** the system reconstructs state, **Then** it loads the snapshot and replays only events after S (not the full history).
3. **Given** a snapshot and full event history, **When** both reconstruction methods run, **Then** they produce identical state (snapshot correctness verification).

---

### Edge Cases

- **What happens when the event log file is corrupted mid-write?** Each event is a single JSONL line. Partial writes result in one corrupt line; all other events remain valid. The system detects and skips malformed lines on replay, logging a warning.
- **What happens when disk space runs out?** The event writer detects write failure and raises a critical alert. The system continues operating with in-memory state but marks the audit trail as "degraded" until disk space is restored.
- **What happens during concurrent writes from multiple processes?** File-level advisory locking (via `slate_core/file_lock.py`) ensures serialized appends. JSONL format means each append is a single atomic line write.
- **What happens when the event schema changes?** Events include a `schema_version` field. The replay engine uses versioned deserializers to handle schema evolution. Old events remain valid.
- **What happens when someone tries to tamper with the event log?** Events include a chained hash (each event's hash includes the previous event's hash). Tampering breaks the chain and is detectable on replay.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST provide an append-only event log for all security decisions (ActionGuard, PII Scanner, Security Pipeline, Discord Gate).
- **FR-002**: System MUST use JSONL (JSON Lines) format for event storage — one JSON object per line, no array wrapper, enabling streaming appends without full-file rewrites.
- **FR-003**: System MUST include a `schema_version` field in every event for forward-compatible schema evolution.
- **FR-004**: System MUST include a `chain_hash` field in every event (SHA-256 of current event + previous event hash) for tamper detection.
- **FR-005**: System MUST provide a state projection engine that derives current state from event replay.
- **FR-006**: System MUST support periodic snapshots to avoid replaying the full event history on every state reconstruction.
- **FR-007**: System MUST use `slate_core/file_lock.py` advisory locking for all event log writes to prevent corruption from concurrent access.
- **FR-008**: System MUST never delete events. Compaction archives old events to separate files but preserves them.
- **FR-009**: System MUST replace mutable rate-limit counters with windowed event queries (derive rate from event stream).
- **FR-010**: System MUST replace destructive task state mutations with event emission (`TaskStateChanged` events instead of `task.pop()`).
- **FR-011**: System MUST provide CLI query capability: filter events by time range, event type, severity, and source module.
- **FR-012**: System MUST maintain backward compatibility — existing `current_tasks.json` format remains as a derived projection, not removed.
- **FR-013**: System MUST log content hashes (not raw content) for security events to avoid storing PII or sensitive data in the audit trail.
- **FR-014**: System MUST handle malformed event lines gracefully during replay (skip + warn, don't crash).
- **FR-015**: System MUST emit events for ActionGuard decisions, PII Scanner detections, Discord Security Gate actions, Security Pipeline scans, and task state transitions.

### Key Entities

- **SecurityEvent**: Base event type. Fields: `event_id` (UUID), `timestamp` (ISO 8601), `schema_version` (int), `event_type` (string), `chain_hash` (SHA-256), `source_module` (string).
- **SecurityDecisionEvent** (extends SecurityEvent): ActionGuard validation result. Fields: `action_type`, `content_hash`, `decision` (allow/deny), `rule_matched`, `rate_limit_remaining`.
- **TaskStateChangedEvent** (extends SecurityEvent): Task lifecycle transition. Fields: `task_id`, `previous_status`, `new_status`, `reason`, `actor`.
- **DiscordSecurityEvent** (extends SecurityEvent): Discord gate action. Fields: `user_hash`, `event_subtype` (input_validated/output_sanitized/rate_limited), `patterns_blocked`, `input_length`.
- **PipelineScanEvent** (extends SecurityEvent): LLM security scan result. Fields: `scan_direction` (input/output), `safe` (bool), `risk_score`, `scanners_triggered`, `blocked_by`.
- **SnapshotEvent** (extends SecurityEvent): Marks a snapshot creation. Fields: `snapshot_file`, `event_sequence_number`, `state_hash`.
- **EventLog**: The append-only JSONL file. Default path: `.slate_events/security_events.jsonl`.
- **Snapshot**: A point-in-time derived state. Default path: `.slate_events/snapshots/snapshot_{sequence}.json`.

---

## Architecture

### Event Flow

```
ActionGuard.validate()  ─────┐
PII Scanner.scan()      ─────┤
Discord Gate.validate() ─────┤──→ EventWriter ──→ .slate_events/security_events.jsonl
Security Pipeline.scan()─────┤                         │
Workflow Manager.update()────┘                         │
                                                       ▼
                                              EventProjector
                                                       │
                              ┌─────────────────┬──────┴──────────┐
                              ▼                 ▼                  ▼
                    current_tasks.json    rate_limit_state    audit_queries
                    (derived projection)  (windowed count)   (CLI/API)
```

### File Structure

```
.slate_events/
  security_events.jsonl          # Append-only event log (primary)
  security_events.jsonl.lock     # Advisory lock file
  snapshots/
    snapshot_00001000.json       # State at event #1000
    snapshot_00002000.json       # State at event #2000
  archive/
    security_events_2026-02.jsonl  # Archived old events (monthly)
```

### Event Format (JSONL)

```json
{"event_id":"a1b2c3","timestamp":"2026-02-11T14:32:07.123Z","schema_version":1,"event_type":"SecurityDecision","chain_hash":"sha256:abc123...","source_module":"action_guard","action_type":"command_exec","content_hash":"sha256:def456...","decision":"deny","rule_matched":"destructive_command"}
{"event_id":"d4e5f6","timestamp":"2026-02-11T14:32:08.456Z","schema_version":1,"event_type":"TaskStateChanged","chain_hash":"sha256:ghi789...","source_module":"workflow_manager","task_id":"task-042","previous_status":"in_progress","new_status":"pending","reason":"stale_cleanup: in-progress > 4h","actor":"workflow_cleanup"}
```

### Integration Points (Non-Breaking)

The existing security modules are NOT rewritten. Instead, each module gains an `EventWriter` mixin that emits events alongside existing behavior:

1. **ActionGuard**: After `validate_action()` returns, emit `SecurityDecisionEvent`. Existing `_audit_log` in-memory list preserved for backward compat.
2. **Discord Security Gate**: Replace `_write_audit_entry()` internals with JSONL append. Existing `AuditEntry` format preserved as event payload.
3. **Security Pipeline**: After each `scan_input()`/`scan_output()`, emit `PipelineScanEvent`. Existing counters preserved.
4. **Workflow Manager**: After each task state change, emit `TaskStateChangedEvent`. `current_tasks.json` becomes a derived projection rebuilt from events.
5. **PII Scanner**: After each scan, emit event with content_hash (never raw content).

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of ActionGuard decisions are recoverable from the event log after process restart (currently: 0% — in-memory only).
- **SC-002**: 100% of task state transitions have a recorded event with timestamp, reason, and actor (currently: transitions destroy previous timestamps).
- **SC-003**: Discord audit events survive concurrent writes from 10+ simultaneous commands with zero data loss (currently: race condition, no file locking).
- **SC-004**: Event log query for time-range of 1 hour returns results in under 200ms with 100K total events.
- **SC-005**: State reconstruction from snapshot + events produces identical output to full replay (snapshot correctness).
- **SC-006**: Tamper detection catches any modified event via chain hash verification.
- **SC-007**: All existing tests pass without modification — the event system is additive, not destructive.
- **SC-008**: Zero PII or sensitive content stored in event log — only content hashes.
- **SC-009**: Event log file size grows linearly (not quadratically) — JSONL append is O(1) per event, not O(n) like current JSON array rewrite.
- **SC-010**: `current_tasks.json` continues to work as before — it becomes a derived projection but its format and consumers are unaffected.

---

## Testing Strategy

### Required Test Files

| Test File | What It Validates |
|-----------|-------------------|
| `tests/test_event_writer.py` | Append-only writes, JSONL format, file locking, concurrent access, chain hashing |
| `tests/test_event_projector.py` | State reconstruction, snapshot creation, snapshot + replay correctness |
| `tests/test_event_query.py` | Time-range queries, event type filtering, performance benchmarks |
| `tests/test_action_guard_events.py` | ActionGuard emits correct events, events persist across restart |
| `tests/test_workflow_events.py` | Task state transitions recorded, destructive mutations eliminated |
| `tests/test_discord_events.py` | Discord gate events, concurrent write safety, rate-limit derivation |
| `tests/test_pipeline_events.py` | Security pipeline scan events, content hash (not content) in logs |
| `tests/test_tamper_detection.py` | Chain hash verification, tampering detected on replay |

### Existing Tests That Must Continue Passing

- `tests/test_action_guard.py`
- `tests/test_sdk_source_guard.py`
- `tests/test_discord_security.py`
- `tests/test_discord_bot_security.py`

---

## Implementation Notes

### Why JSONL Over SQLite

| Factor | JSONL | SQLite |
|--------|-------|--------|
| Append performance | O(1) file append | O(log n) B-tree insert |
| Concurrent reads | Lock-free (readers don't block) | WAL mode needed |
| Portability | Plain text, zero dependencies | Binary, needs sqlite3 |
| Corruption recovery | Skip bad line, keep rest | Database-level recovery needed |
| Human readability | `cat` / `grep` / `jq` | Requires sqlite3 CLI |
| SLATE philosophy | Simple, transparent, auditable | Hidden binary format |

SQLite is the better database. JSONL is the better event log for SLATE's use case: transparency, auditability, zero dependencies, and alignment with the "empirical" philosophy where every fact is a visible, readable line.

### Migration Path

1. **Phase 1**: Add `EventWriter` to ActionGuard and Workflow Manager (P1 stories). Existing behavior unchanged — events are emitted in addition to current logging.
2. **Phase 2**: Migrate Discord Security Gate audit writing to JSONL append. Add Security Pipeline event emission.
3. **Phase 3**: Add `EventProjector` for state reconstruction. Make `current_tasks.json` a derived projection.
4. **Phase 4**: Add snapshots, compaction, and CLI query tools.
5. **Phase 5**: Add chain hashing and tamper detection.

Each phase is independently deployable and testable. No big-bang migration.

---

**Spec Author**: Claude Opus 4.6
**Constitutional Alignment**: Section III-C (Transparency and Auditability), Section IV-A (Test-Driven Development), Section IV-E (Radical Honesty)
**Philosophy**: Empirical Magic — build systems where every component is tested and measured, then compose them for emergent defense-in-depth. Chase down every surprise until it becomes understanding.
