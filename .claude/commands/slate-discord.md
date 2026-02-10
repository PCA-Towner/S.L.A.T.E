# /slate-discord
<!-- Modified: 2026-02-10T02:00:00Z | Author: Claude Opus 4.6 | Change: Create Discord bot management command -->

Manage the SLATE Discord bot — check health, review community feedback, and analyze interaction logs.

## Usage
/slate-discord [status | feedback | logs | stats]

## Instructions

Run the appropriate command based on the action:

**status** (default): Check bot health and configuration
```powershell
.\.venv\Scripts\python.exe slate/slate_discord_bot.py --status
```

**feedback**: Review recent community feedback from Discord
```powershell
# Read and summarize .slate_discussions/discord_feedback.json
```

**logs**: Analyze ML interaction logs for response quality
```powershell
# Read and analyze .slate_discussions/discord_ml_log.json
```

**stats**: Community tier distribution and member counts
```powershell
# Read and summarize .slate_community/members.json
```

Report results showing:
1. Bot status (online/offline, version, guild lock state)
2. Community metrics (members, tiers, active interactions)
3. Feedback summary (intents, actionable items)
4. Log analysis (intent accuracy, response patterns)
5. Recommendations for improvements
