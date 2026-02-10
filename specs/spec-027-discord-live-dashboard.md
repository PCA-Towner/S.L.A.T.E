# Spec 027 — Discord Live Dashboard & Webhook Notifications
# Modified: 2026-02-10T12:00:00Z | Author: COPILOT | Change: Mark spec as COMPLETE — all sections implemented
# Modified: 2026-02-09T19:36:00-05:00 | Author: Gemini (Antigravity)
# AI Note: When modifying this file, add a dated comment with your agent name.

## Status: COMPLETE

## Summary
Real-time Discord webhook notifications and a live dashboard channel that
keeps the community informed about SLATE system activity. This creates a
persistent status board in Discord showing GPU load, running tasks, agent
activity, and deployment status — without requiring the full bot to be running.

## Design Goals
1. Webhook-first: Works without a bot token (just needs a webhook URL)
2. Editable status message: One message that gets edited every 5 minutes
3. Event-driven alerts: Push notifications for task completions, errors, deploys
4. Embellished embeds: Rich, branded Discord embeds with SLATE design language
5. GitHub integration: Webhook-forward for push/PR/workflow events

## Architecture

### §1 — Webhook Notification Engine (`slate/discord_webhooks.py`)
Lightweight module that posts to Discord via webhook URLs. No discord.py required.

Channels:
- `#slate-status`  → Auto-updating system pulse (edited message)
- `#slate-alerts`  → Critical alerts (GPU down, task failures, docker issues)
- `#git-feed`      → GitHub push/PR/workflow notifications
- `#bot-activity`  → Agent actions, task completions

### §2 — Live Status Message (Editable Embed)
A single Discord message that gets continuously updated:
- GPU utilization (both cards)
- Ollama model status
- Running tasks from current_tasks.json
- Docker container health
- Dashboard API health
- Last commit info
- Uptime counter

### §3 — Event Hooks
Triggered by actual system events:
- Task started/completed → `#bot-activity`
- GPU threshold crossed → `#slate-alerts`
- Git push detected → `#git-feed`
- Docker container restart → `#slate-alerts`
- Alignment scan completed → `#slate-status`

### §4 — GitHub Webhook Forwarder
Receives GitHub webhook payloads and reformats them as branded embeds:
- Push events: show commit messages, files changed, author
- PR events: status, reviewer, labels
- Workflow run events: pass/fail, duration

### §5 — Configuration
```yaml
discord_webhooks:
  status_webhook: ${DISCORD_STATUS_WEBHOOK}
  alerts_webhook: ${DISCORD_ALERTS_WEBHOOK}
  git_webhook: ${DISCORD_GIT_WEBHOOK}
  activity_webhook: ${DISCORD_ACTIVITY_WEBHOOK}
  update_interval_seconds: 300
  alert_cooldown_seconds: 600
```

## Implementation Files
- `slate/discord_webhooks.py` — Core webhook engine
- `slate/discord_live_dashboard.py` — Status message builder + update loop
- `agents/slate_dashboard_server.py` — New webhook trigger endpoints
- `.env.example` — Webhook URL variables

## Dependencies
- `aiohttp` (already installed)
- No discord.py required for webhook-only mode
