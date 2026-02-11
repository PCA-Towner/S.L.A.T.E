---
name: slate-update
description: Update SLATE to latest version — pull changes, re-validate deps, sync forks, verify services.
---
<!-- Modified: 2026-02-10T19:05:00-05:00 | Author: Claude Opus 4.6 | Change: Initial skill creation — wire /update to Claude Code -->

# /slate-update

Update SLATE to the latest version and verify nothing broke.

## Usage

/slate-update [--force | --check-only]

## Description

This skill pulls the latest changes, re-validates dependencies, syncs forks with upstream, and verifies all services still work. It uses the SLATE updater which performs a non-destructive update pipeline.

## Instructions

When the user invokes this skill, run the update pipeline:

### Step 1: Pull latest and update

```powershell
.\.venv\Scripts\python.exe install_slate.py --update
```

### Step 2: Check fork sync status

```powershell
.\.venv\Scripts\python.exe slate/slate_fork_sync.py --status
```

### Step 3: Verify runtime

```powershell
.\.venv\Scripts\python.exe slate/slate_status.py --quick
```

Report:
1. What changed (git pull summary)
2. Dependencies updated or added
3. Fork sync status (any upstream changes)
4. Service health after update
5. Any breaking changes or required manual steps

If the update fails, suggest:
- `install_slate.py --resume` to retry
- `install_slate.py --check` to diagnose

## Examples

User: "/slate-update"
-> Pull latest, update deps, verify services

User: "update slate" or "pull latest changes"
-> Detect intent and run update pipeline
