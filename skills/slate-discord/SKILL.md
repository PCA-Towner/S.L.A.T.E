---
name: slate-discord
description: Manage SLATE Discord bot. Check status, review feedback, view interaction logs, community stats.
---

# /slate-discord

Manage the SLATE Discord bot and community integrations.

## Usage
/slate-discord [status | feedback | logs | stats]

## Description
<!-- Modified: 2026-02-10T02:00:00Z | Author: Claude Opus 4.6 | Change: Create Discord management skill -->
This skill provides Discord bot management for the SLATE development environment including:
- Bot health and configuration status
- Community feedback review
- ML interaction log analysis (intent classification, response quality)
- Community tier distribution and member statistics

## Instructions

When the user invokes this skill, run the appropriate action:

**status** (default) — Check bot health and configuration:
```powershell
.\.venv\Scripts\python.exe slate/slate_discord_bot.py --status
```

**feedback** — Read recent community feedback from Discord:
```powershell
# Read .slate_discussions/discord_feedback.json (last 10 entries)
# Summarize feedback by intent, highlight actionable items
```

**logs** — Review ML interaction logs for response quality:
```powershell
# Read .slate_discussions/discord_ml_log.json (last 10 entries)
# Analyze: intent accuracy, response sources, user satisfaction patterns
```

**stats** — Community tier distribution and member counts:
```powershell
# Read .slate_community/members.json
# Report: total members, tier distribution, active users
```

Report the results in a clear, formatted summary showing:
1. Bot online/offline status
2. Key metrics (members, interactions, feedback count)
3. Any patterns or issues detected in logs
4. Recommendations for improvements

## Examples

User: "/slate-discord"
-> Run status check and report bot health

User: "/slate-discord feedback"
-> Show recent community feedback with intent classification

User: "/slate-discord logs"
-> Analyze ML interaction logs for response quality patterns

User: "How is the Discord bot doing?"
-> Invoke this skill automatically with status action
