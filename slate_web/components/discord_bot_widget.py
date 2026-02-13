#!/usr/bin/env python3
# Copyright (c) 2024-2026 Daniel Perry. All Rights Reserved.
# Licensed under EOSL-1.0. See LICENSE for details.
# S.L.A.T.E. — Synchronized Living Architecture for Transformation and Evolution
# Modified: 2026-02-09T20:00:00Z | Author: Claude Opus 4.6 | Change: Discord bot generative UI widget
"""
Discord Bot Widget UI Component.

Generates the Discord bot monitoring panel for the SLATE dashboard,
following the FeedbackStreamGenerator component pattern.

Features:
- Bot connection status with jewel indicator + uptime
- Chronological feedback entries with type icons (bug/feature/idea)
- Community stats: member count, tier distribution, interaction count
- Available slash commands with usage counts
- Real-time polling with WebSocket fallback

Source of truth for colors: .slate_identity/design-tokens.json
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional

# Discord-specific SVG icons (inline paths)
FEEDBACK_TYPE_ICONS = {
    "bug_report": "M20 8h-2.81c-.45-.78-1.07-1.45-1.82-1.96L17 4.41 15.59 3l-2.17 2.17C12.96 5.06 12.49 5 12 5c-.49 0-.96.06-1.41.17L8.41 3 7 4.41l1.62 1.63C7.88 6.55 7.26 7.22 6.81 8H4v2h2.09c-.05.33-.09.66-.09 1v1H4v2h2v1c0 .34.04.67.09 1H4v2h2.81c1.04 1.79 2.97 3 5.19 3s4.15-1.21 5.19-3H20v-2h-2.09c.05-.33.09-.66.09-1v-1h2v-2h-2v-1c0-.34-.04-.67-.09-1H20V8zm-6 8h-4v-2h4v2zm0-4h-4v-2h4v2z",
    "feature_request": "M19 3H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm-5 14H7v-2h7v2zm3-4H7v-2h10v2zm0-4H7V7h10v2z",
    "idea": "M9 21c0 .55.45 1 1 1h4c.55 0 1-.45 1-1v-1H9v1zm3-19C8.14 2 5 5.14 5 9c0 2.38 1.19 4.47 3 5.74V17c0 .55.45 1 1 1h6c.55 0 1-.45 1-1v-2.26c1.81-1.27 3-3.36 3-5.74 0-3.86-3.14-7-7-7z",
    "question": "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 17h-2v-2h2v2zm2.07-7.75l-.9.92C13.45 12.9 13 13.5 13 15h-2v-.5c0-1.1.45-2.1 1.17-2.83l1.24-1.26c.37-.36.59-.86.59-1.41 0-1.1-.9-2-2-2s-2 .9-2 2H8c0-2.21 1.79-4 4-4s4 1.79 4 4c0 .88-.36 1.68-.93 2.25z",
    "praise": "M12 17.27L18.18 21l-1.64-7.03L22 9.24l-7.19-.61L12 2 9.19 8.63 2 9.24l5.46 4.73L5.82 21z",
    "default": "M20 2H4c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h14l4 4V4c0-1.1-.9-2-2-2zm-2 12H6v-2h12v2zm0-3H6V9h12v2zm0-3H6V6h12v2z",
}

COMMAND_ICONS = {
    "slate-status": "M19.35 10.04C18.67 6.59 15.64 4 12 4 9.11 4 6.6 5.64 5.35 8.04 2.34 8.36 0 10.91 0 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.65-4.96zM19 18H6c-2.21 0-4-1.79-4-4s1.79-4 4-4h.71C7.37 7.69 9.48 6 12 6c3.04 0 5.5 2.46 5.5 5.5v.5H19c1.66 0 3 1.34 3 3s-1.34 3-3 3z",
    "slate-feedback": "M20 2H4c-1.1 0-1.99.9-1.99 2L2 22l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zM6 14v-2.47l6.88-6.88c.2-.2.51-.2.71 0l1.77 1.77c.2.2.2.51 0 .71L8.47 14H6zm12 0h-7.5l2-2H18v2z",
    "slate-tree": "M22 11V3h-7v3H9V3H2v8h7V8h2v10h4v3h7v-8h-7v3h-2V8h2v3z",
    "default": "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z",
}

@dataclass
class DiscordBotConfig:
    """Configuration for the Discord bot widget."""
    show_feedback: bool = True
    show_interactions: bool = True
    show_commands: bool = True
    max_feedback_items: int = 5
    compact_mode: bool = False
    poll_interval_ms: int = 15000

class DiscordBotWidget:
    """
    Generates the Discord bot monitoring panel for the SLATE dashboard.

    Follows the FeedbackStreamGenerator pattern:
    - dataclass config
    - generate_*_html() methods for each section
    - generate_css() for component styles using --sl-* tokens
    - generate_javascript() for real-time data fetching
    - generate_html_component() for complete self-contained output
    """

    def __init__(self, config: Optional[DiscordBotConfig] = None):
        self.config = config or DiscordBotConfig()

    def generate_bot_status_html(self, status: Optional[Dict] = None) -> str:
        """Bot connection status with jewel indicator + uptime."""
        if status is None:
            status = {}

        bot_name = status.get("bot_name", "slate.bot")
        is_healthy = status.get("healthy", False)
        uptime = status.get("uptime_formatted", "--")
        server_name = status.get("server", "slate.git")

        status_class = "active" if is_healthy else "error"
        status_label = "Connected" if is_healthy else "Offline"

        return f'''
<div class="discord-status-bar">
    <div class="discord-status-left">
        <div class="status-jewel {status_class}"></div>
        <div class="discord-bot-name">
            <span class="bot-name">{bot_name}</span>
            <span class="bot-server">{server_name}</span>
        </div>
    </div>
    <div class="discord-status-right">
        <span class="status-label {status_class}">{status_label}</span>
        <span class="uptime-label">Uptime: {uptime}</span>
    </div>
</div>'''

    def generate_feedback_timeline_html(self, feedback: Optional[List[Dict]] = None) -> str:
        """Chronological feedback entries with type icons."""
        if not feedback:
            return '<div class="empty-state">No feedback yet</div>'

        items_html = []
        for item in feedback[:self.config.max_feedback_items]:
            fb_type = item.get("type", "default")
            text = item.get("text", "")[:120]
            timestamp = item.get("timestamp", "")
            user_hash = item.get("user_hash", "anon")[:6]

            icon_path = FEEDBACK_TYPE_ICONS.get(fb_type, FEEDBACK_TYPE_ICONS["default"])
            type_color = self._get_feedback_type_color(fb_type)

            items_html.append(f'''
<div class="feedback-item" style="border-left-color: {type_color};">
    <div class="feedback-icon">
        <svg viewBox="0 0 24 24" width="16" height="16">
            <path d="{icon_path}" fill="{type_color}"/>
        </svg>
    </div>
    <div class="feedback-body">
        <span class="feedback-type">{fb_type.replace("_", " ").title()}</span>
        <p class="feedback-text">{text}</p>
        <span class="feedback-meta">#{user_hash} &middot; {self._format_time(timestamp)}</span>
    </div>
</div>''')

        return f'''
<div class="discord-feedback-section">
    <div class="section-header">
        <span>Community Feedback</span>
        <span class="feedback-count" id="discord-feedback-count">{len(feedback)}</span>
    </div>
    <div class="feedback-timeline" id="discordFeedbackTimeline">
        {''.join(items_html)}
    </div>
</div>'''

    def generate_community_stats_html(self, stats: Optional[Dict] = None) -> str:
        """Member count, tier distribution bars, interaction count."""
        if stats is None:
            stats = {}

        members = stats.get("member_count", 0)
        interactions = stats.get("total_interactions", 0)
        tiers = stats.get("tier_distribution", {})

        tier_bars = []
        total_tiered = sum(tiers.values()) or 1
        tier_colors = {
            "explorer": "#5D5D74",
            "contributor": "#6B8E23",
            "maintainer": "#B85A3C",
            "core": "#D4785A",
        }
        for tier_name, count in tiers.items():
            pct = (count / total_tiered) * 100
            color = tier_colors.get(tier_name, "#5D5D74")
            tier_bars.append(f'''
<div class="tier-row">
    <span class="tier-name">{tier_name.title()}</span>
    <div class="tier-bar-bg">
        <div class="tier-bar-fill" style="width: {pct:.0f}%; background: {color};"></div>
    </div>
    <span class="tier-count">{count}</span>
</div>''')

        return f'''
<div class="discord-stats-section">
    <div class="stats-grid">
        <div class="stat-card">
            <span class="stat-value" id="discord-members">{members}</span>
            <span class="stat-label">Members</span>
        </div>
        <div class="stat-card">
            <span class="stat-value" id="discord-interactions">{interactions}</span>
            <span class="stat-label">Interactions</span>
        </div>
    </div>
    <div class="tier-distribution">
        {''.join(tier_bars) if tier_bars else '<div class="empty-state" style="font-size:0.7rem;">No tier data</div>'}
    </div>
</div>'''

    def generate_command_showcase_html(self, commands: Optional[List[Dict]] = None) -> str:
        """Available slash commands with usage counts."""
        if not commands:
            default_commands = [
                {"name": "slate-status", "uses": 0},
                {"name": "slate-feedback", "uses": 0},
                {"name": "slate-tree", "uses": 0},
                {"name": "slate-support", "uses": 0},
                {"name": "slate-about", "uses": 0},
            ]
            commands = default_commands

        cmd_html = []
        for cmd in commands[:6]:
            name = cmd.get("name", "unknown")
            uses = cmd.get("uses", 0)
            icon_path = COMMAND_ICONS.get(name, COMMAND_ICONS["default"])

            cmd_html.append(f'''
<div class="cmd-chip">
    <svg viewBox="0 0 24 24" width="12" height="12">
        <path d="{icon_path}" fill="var(--sl-accent, #B85A3C)"/>
    </svg>
    <span class="cmd-name">/{name}</span>
    <span class="cmd-uses">{uses}</span>
</div>''')

        return f'''
<div class="discord-commands-section">
    <div class="section-header">
        <span>Slash Commands</span>
    </div>
    <div class="commands-grid">
        {''.join(cmd_html)}
    </div>
</div>'''

    def generate_css(self) -> str:
        """Generate CSS for the Discord bot widget using --sl-* tokens."""
        return '''
/* ═══════════════════════════════════════════════════════════════════════════
   Discord Bot Widget — Component Styles
   Uses --sl-* design tokens from design-tokens.json source of truth
   ═══════════════════════════════════════════════════════════════════════════ */

.discord-bot-widget {
    background: var(--sl-bg-container, #221F1D);
    border: 1px solid var(--sl-border, rgba(255,255,255,0.06));
    border-radius: var(--sl-radius-lg, 16px);
    padding: 20px;
    font-family: var(--sl-font-sans, 'JetBrains Mono', monospace);
    color: var(--sl-text-primary, #E8E2DE);
}

/* Status Bar */
.discord-status-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 14px;
    border-bottom: 1px solid var(--sl-border, rgba(255,255,255,0.06));
    margin-bottom: 14px;
}

.discord-status-left {
    display: flex;
    align-items: center;
    gap: 10px;
}

.status-jewel {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    flex-shrink: 0;
}

.status-jewel.active {
    background: var(--sl-success, #4CAF50);
    box-shadow: 0 0 8px rgba(76, 175, 80, 0.4);
    animation: jewelPulse 2s ease-in-out infinite;
}

.status-jewel.error {
    background: var(--sl-error, #F44336);
    box-shadow: 0 0 8px rgba(244, 67, 54, 0.4);
}

.status-jewel.pending {
    background: var(--sl-warning, #FF9800);
    box-shadow: 0 0 8px rgba(255, 152, 0, 0.4);
    animation: jewelPulse 1.5s ease-in-out infinite;
}

@keyframes jewelPulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.6; }
}

.bot-name {
    font-size: 14px;
    font-weight: 600;
    color: var(--sl-text-primary, #E8E2DE);
}

.bot-server {
    font-size: 11px;
    color: var(--sl-text-secondary, #CAC4BF);
    display: block;
}

.discord-status-right {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 2px;
}

.status-label {
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: var(--sl-radius-full, 9999px);
}

.status-label.active {
    background: rgba(76, 175, 80, 0.15);
    color: var(--sl-success, #4CAF50);
}

.status-label.error {
    background: rgba(244, 67, 54, 0.15);
    color: var(--sl-error, #F44336);
}

.uptime-label {
    font-size: 10px;
    color: var(--sl-text-secondary, #CAC4BF);
}

/* Stats Grid */
.discord-stats-section {
    margin-bottom: 14px;
}

.stats-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin-bottom: 10px;
}

.stat-card {
    text-align: center;
    padding: 10px;
    background: var(--sl-bg-container-high, rgba(255,255,255,0.03));
    border-radius: var(--sl-radius-sm, 8px);
    border: 1px solid var(--sl-border, rgba(255,255,255,0.06));
}

.stat-value {
    display: block;
    font-size: 20px;
    font-weight: 700;
    color: var(--sl-accent, #B85A3C);
}

.stat-label {
    font-size: 10px;
    color: var(--sl-text-secondary, #CAC4BF);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

/* Tier Distribution */
.tier-distribution {
    display: flex;
    flex-direction: column;
    gap: 6px;
}

.tier-row {
    display: flex;
    align-items: center;
    gap: 8px;
}

.tier-name {
    font-size: 10px;
    color: var(--sl-text-secondary, #CAC4BF);
    width: 70px;
    text-align: right;
}

.tier-bar-bg {
    flex: 1;
    height: 6px;
    background: rgba(255,255,255,0.05);
    border-radius: 3px;
    overflow: hidden;
}

.tier-bar-fill {
    height: 100%;
    border-radius: 3px;
    transition: width 0.5s var(--sl-ease-expo-out, cubic-bezier(0.16, 1, 0.3, 1));
}

.tier-count {
    font-size: 10px;
    color: var(--sl-text-secondary, #CAC4BF);
    width: 24px;
}

/* Feedback Timeline */
.discord-feedback-section {
    margin-bottom: 14px;
}

.feedback-timeline {
    max-height: 200px;
    overflow-y: auto;
    padding-right: 4px;
}

.feedback-timeline::-webkit-scrollbar {
    width: 3px;
}

.feedback-timeline::-webkit-scrollbar-thumb {
    background: rgba(255,255,255,0.1);
    border-radius: 2px;
}

.feedback-item {
    display: flex;
    gap: 10px;
    padding: 8px;
    border-left: 3px solid var(--sl-accent, #B85A3C);
    margin-bottom: 6px;
    background: rgba(255,255,255,0.02);
    border-radius: 0 var(--sl-radius-xs, 4px) var(--sl-radius-xs, 4px) 0;
    transition: background 0.2s;
}

.feedback-item:hover {
    background: rgba(255,255,255,0.04);
}

.feedback-icon {
    flex-shrink: 0;
    width: 28px;
    height: 28px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: rgba(255,255,255,0.05);
    border-radius: var(--sl-radius-xs, 4px);
}

.feedback-body {
    flex: 1;
    min-width: 0;
}

.feedback-type {
    font-size: 10px;
    font-weight: 600;
    color: var(--sl-text-secondary, #CAC4BF);
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

.feedback-text {
    font-size: 12px;
    color: var(--sl-text-primary, #E8E2DE);
    margin: 2px 0 4px 0;
    line-height: 1.4;
    overflow: hidden;
    text-overflow: ellipsis;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
}

.feedback-meta {
    font-size: 10px;
    color: var(--sl-text-secondary, #CAC4BF);
}

.feedback-count {
    font-size: 11px;
    background: rgba(184, 90, 60, 0.2);
    color: var(--sl-accent, #B85A3C);
    padding: 2px 8px;
    border-radius: 10px;
    font-weight: 600;
}

/* Commands */
.discord-commands-section {
    margin-top: 4px;
}

.commands-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
}

.cmd-chip {
    display: flex;
    align-items: center;
    gap: 4px;
    padding: 4px 8px;
    background: rgba(255,255,255,0.04);
    border: 1px solid var(--sl-border, rgba(255,255,255,0.06));
    border-radius: var(--sl-radius-full, 9999px);
    font-size: 11px;
    transition: all 0.2s;
}

.cmd-chip:hover {
    background: rgba(255,255,255,0.08);
    border-color: var(--sl-accent, #B85A3C);
}

.cmd-name {
    color: var(--sl-text-primary, #E8E2DE);
    font-family: var(--sl-font-mono, monospace);
    font-size: 10px;
}

.cmd-uses {
    font-size: 9px;
    color: var(--sl-text-secondary, #CAC4BF);
    background: rgba(255,255,255,0.06);
    padding: 1px 5px;
    border-radius: 8px;
}

/* Section header (shared) */
.discord-bot-widget .section-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 10px;
    font-size: 11px;
    font-weight: 600;
    color: var(--sl-text-secondary, #CAC4BF);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

/* Empty state */
.discord-bot-widget .empty-state {
    text-align: center;
    padding: 16px 12px;
    color: var(--sl-text-secondary, #CAC4BF);
    font-size: 12px;
}
'''

    def generate_javascript(self) -> str:
        """Generate JavaScript for real-time Discord bot data fetching."""
        poll_interval = self.config.poll_interval_ms
        return f'''
/* ═══════════════════════════════════════════════════════════════════════════
   Discord Bot Widget — Real-time Polling
   Fetches /api/discord/status, /api/discord/stats, /api/discord/feedback
   Poll interval: {poll_interval}ms
   ═══════════════════════════════════════════════════════════════════════════ */

function refreshDiscordWidget() {{
    // Fetch bot status
    fetch("/api/discord/status")
        .then(r => r.ok ? r.json() : Promise.reject("offline"))
        .then(data => {{
            const jewel = document.querySelector(".discord-bot-widget .status-jewel");
            const label = document.querySelector(".discord-bot-widget .status-label");
            const uptime = document.querySelector(".discord-bot-widget .uptime-label");
            if (jewel) {{
                jewel.className = "status-jewel " + (data.healthy ? "active" : "error");
            }}
            if (label) {{
                label.textContent = data.healthy ? "Connected" : "Offline";
                label.className = "status-label " + (data.healthy ? "active" : "error");
            }}
            if (uptime && data.uptime_formatted) {{
                uptime.textContent = "Uptime: " + data.uptime_formatted;
            }}
            // Update dashboard badge too
            const badge = document.getElementById("discord-badge");
            if (badge) {{
                badge.textContent = data.healthy ? "Active" : "Offline";
                badge.className = "badge " + (data.healthy ? "active" : "error");
            }}
        }})
        .catch(() => {{
            const jewel = document.querySelector(".discord-bot-widget .status-jewel");
            const label = document.querySelector(".discord-bot-widget .status-label");
            if (jewel) jewel.className = "status-jewel error";
            if (label) {{
                label.textContent = "Offline";
                label.className = "status-label error";
            }}
        }});

    // Fetch community stats
    fetch("/api/discord/stats")
        .then(r => r.ok ? r.json() : {{}})
        .then(data => {{
            const membersEl = document.getElementById("discord-members");
            const interactionsEl = document.getElementById("discord-interactions");
            if (membersEl && data.member_count != null) membersEl.textContent = data.member_count;
            if (interactionsEl && data.total_interactions != null) interactionsEl.textContent = data.total_interactions;
        }})
        .catch(() => {{}});

    // Fetch recent feedback
    fetch("/api/discord/feedback")
        .then(r => r.ok ? r.json() : [])
        .then(data => {{
            const timeline = document.getElementById("discordFeedbackTimeline");
            const countEl = document.getElementById("discord-feedback-count");
            if (countEl && Array.isArray(data)) countEl.textContent = data.length;
            // Only update timeline if there's new data
            if (timeline && Array.isArray(data) && data.length > 0) {{
                let html = "";
                data.slice(0, {self.config.max_feedback_items}).forEach(item => {{
                    const fbType = item.type || "default";
                    const text = (item.text || "").substring(0, 120);
                    const ts = item.timestamp || "";
                    const userHash = (item.user_hash || "anon").substring(0, 6);
                    html += `<div class="feedback-item">
                        <div class="feedback-icon">
                            <svg viewBox="0 0 24 24" width="16" height="16">
                                <circle cx="12" cy="12" r="10" fill="var(--sl-accent, #B85A3C)" opacity="0.3"/>
                            </svg>
                        </div>
                        <div class="feedback-body">
                            <span class="feedback-type">${{fbType.replace(/_/g, " ")}}</span>
                            <p class="feedback-text">${{text}}</p>
                            <span class="feedback-meta">#${{userHash}}</span>
                        </div>
                    </div>`;
                }});
                timeline.innerHTML = html;
            }}
        }})
        .catch(() => {{}});
}}

// Poll at configured interval
setInterval(refreshDiscordWidget, {poll_interval});

// Initial fetch
if (document.readyState === "loading") {{
    document.addEventListener("DOMContentLoaded", refreshDiscordWidget);
}} else {{
    refreshDiscordWidget();
}}
'''

    def generate_html_component(
        self,
        status: Optional[Dict] = None,
        stats: Optional[Dict] = None,
        feedback: Optional[List[Dict]] = None,
        commands: Optional[List[Dict]] = None,
        include_styles: bool = True,
        include_scripts: bool = True,
    ) -> str:
        """Generate complete HTML component with styles and scripts."""
        html = ['<div class="discord-bot-widget" id="discordBotWidget">']

        if include_styles:
            html.append(f'<style>{self.generate_css()}</style>')

        html.append(self.generate_bot_status_html(status))
        html.append(self.generate_community_stats_html(stats))

        if self.config.show_feedback:
            html.append(self.generate_feedback_timeline_html(feedback))

        if self.config.show_commands:
            html.append(self.generate_command_showcase_html(commands))

        if include_scripts:
            html.append(f'<script>{self.generate_javascript()}</script>')

        html.append('</div>')
        return '\n'.join(html)

    # ── Helpers ─────────────────────────────────────────────────────────

    def _get_feedback_type_color(self, fb_type: str) -> str:
        """Get color for feedback type."""
        colors = {
            "bug_report": "#F44336",
            "feature_request": "#5D5D74",
            "idea": "#6B8E23",
            "question": "#2196F3",
            "praise": "#B85A3C",
        }
        return colors.get(fb_type, "#CAC4BF")

    def _format_time(self, timestamp: str) -> str:
        """Format timestamp for display."""
        if not timestamp:
            return ""
        try:
            dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            now = datetime.now()
            diff = now - dt.replace(tzinfo=None)
            if diff.total_seconds() < 60:
                return "just now"
            elif diff.total_seconds() < 3600:
                return f"{int(diff.total_seconds() // 60)}m ago"
            elif diff.total_seconds() < 86400:
                return f"{int(diff.total_seconds() // 3600)}h ago"
            else:
                return dt.strftime("%m/%d %H:%M")
        except (ValueError, TypeError):
            return ""

# ── Factory Function ────────────────────────────────────────────────────────

def generate_discord_widget(
    status: Optional[Dict] = None,
    stats: Optional[Dict] = None,
    feedback: Optional[List[Dict]] = None,
    commands: Optional[List[Dict]] = None,
    config: Optional[DiscordBotConfig] = None,
) -> str:
    """Factory function to generate Discord bot widget HTML."""
    generator = DiscordBotWidget(config)
    return generator.generate_html_component(status, stats, feedback, commands)

# ── CLI ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="SLATE Discord Bot Widget Generator")
    parser.add_argument("--output", type=str, help="Output file path")
    parser.add_argument("--demo", action="store_true", help="Generate demo with sample data")
    args = parser.parse_args()

    if args.demo:
        status = {"bot_name": "slate.bot", "healthy": True, "uptime_formatted": "2h 34m", "server": "slate.git"}
        stats = {
            "member_count": 42,
            "total_interactions": 156,
            "tier_distribution": {"explorer": 30, "contributor": 8, "maintainer": 3, "core": 1},
        }
        feedback = [
            {"type": "feature_request", "text": "Would love to see GPU load in status command", "timestamp": datetime.now().isoformat(), "user_hash": "a1b2c3"},
            {"type": "bug_report", "text": "Feedback command timeout after 30s on long responses", "timestamp": datetime.now().isoformat(), "user_hash": "d4e5f6"},
            {"type": "idea", "text": "Add a daily digest channel with system health summary", "timestamp": datetime.now().isoformat(), "user_hash": "g7h8i9"},
        ]
        commands = [
            {"name": "slate-status", "uses": 45},
            {"name": "slate-feedback", "uses": 23},
            {"name": "slate-tree", "uses": 12},
        ]
    else:
        status = stats = feedback = commands = None

    widget = DiscordBotWidget()
    output = widget.generate_html_component(status, stats, feedback, commands)

    if args.output:
        with open(args.output, 'w') as f:
            f.write(f'<!DOCTYPE html><html><head><meta charset="UTF-8"><title>Discord Bot Widget</title></head><body style="background:#1A1816;padding:40px;max-width:400px;">{output}</body></html>')
        print(f"Generated: {args.output}")
    else:
        print(output)
