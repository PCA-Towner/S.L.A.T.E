---
name: slate-install
description: Install or reinstall the complete SLATE ecosystem with dashboard progress tracking.
---
<!-- Modified: 2026-02-10T19:05:00-05:00 | Author: Claude Opus 4.6 | Change: Initial skill creation — wire /install to Claude Code -->

# /slate-install

Install the complete SLATE ecosystem with real-time dashboard progress tracking.

## Usage

/slate-install [--full | --check | --resume | --dev | --no-dashboard | --no-scan | --skip-gpu | --beta]

## Description

This skill runs the SLATE installation pipeline (29 steps) with automatic hardware detection, dependency scanning, GPU configuration, and service setup. The install dashboard launches first at http://127.0.0.1:8080 so every step is visible in the browser.

Installation follows the **scan-first ethos**: before installing ANY dependency, SLATE scans all drives for existing compatible packages and creates symlinks instead of duplicating.

## Instructions

When the user invokes this skill, determine the appropriate install mode and run:

### Full Install (default)

```powershell
.\.venv\Scripts\python.exe install_slate.py
```

### Check Only (no changes)

```powershell
.\.venv\Scripts\python.exe install_slate.py --check
```

### Resume Failed Install

```powershell
.\.venv\Scripts\python.exe install_slate.py --resume
```

### Developer Mode

```powershell
.\.venv\Scripts\python.exe install_slate.py --dev
```

### From SLATE-BETA Fork

```powershell
.\.venv\Scripts\python.exe install_slate.py --beta
```

After running, report:
1. How many steps completed successfully
2. Any warnings or failures
3. GPU detection results
4. Services that started
5. Next steps for the user

If the install fails at a specific step, suggest using `--resume` to continue from where it left off.

## Examples

User: "/slate-install"
-> Run full ecosystem install with dashboard

User: "/slate-install --check"
-> Check all dependencies without making changes

User: "install slate" or "set up the environment"
-> Detect intent and run appropriate install mode
