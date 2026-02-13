#!/usr/bin/env python3
# Copyright (c) 2024-2026 Daniel Perry. All Rights Reserved.
# Licensed under EOSL-1.0. See LICENSE for details.
# S.L.A.T.E. — Synchronized Living Architecture for Transformation and Evolution
# Modified: 2026-02-09T20:00:00Z | Author: Claude Opus 4.6 | Change: Agentic behavior visualization widget
"""
Agentic Behavior Widget UI Component.

Visualizes the SLATE Discord bot's autonomous subsystems on the dashboard:
- Auto-responder status (AI-powered @mention handler)
- Showcase scheduler (automated content posting)
- Conversation tracker (per-user memory)
- Intent classification distribution (heatmap)

Follows the FeedbackStreamGenerator / DiscordBotWidget component pattern.

Source of truth for colors: .slate_identity/design-tokens.json
"""

from dataclasses import dataclass
from typing import Dict, Optional

# Agentic subsystem SVG icons
SUBSYSTEM_ICONS = {
    "autoresponder": "M20 2H4c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h14l4 4V4c0-1.1-.9-2-2-2zm-3 12H7c-.55 0-1-.45-1-1s.45-1 1-1h10c.55 0 1 .45 1 1s-.45 1-1 1zm0-3H7c-.55 0-1-.45-1-1s.45-1 1-1h10c.55 0 1 .45 1 1s-.45 1-1 1zm0-3H7c-.55 0-1-.45-1-1s.45-1 1-1h10c.55 0 1 .45 1 1s-.45 1-1 1z",
    "showcase": "M20 6h-2.18c.11-.31.18-.65.18-1 0-1.66-1.34-3-3-3-1.05 0-1.96.54-2.5 1.35l-.5.67-.5-.68C10.96 2.54 10.05 2 9 2 7.34 2 6 3.34 6 5c0 .35.07.69.18 1H4c-1.11 0-1.99.89-1.99 2L2 19c0 1.11.89 2 2 2h16c1.11 0 2-.89 2-2V8c0-1.11-.89-2-2-2zm-5-2c.55 0 1 .45 1 1s-.45 1-1 1-1-.45-1-1 .45-1 1-1zM9 4c.55 0 1 .45 1 1s-.45 1-1 1-1-.45-1-1 .45-1 1-1zm11 15H4v-2h16v2zm0-5H4V8h5.08L7 10.83 8.62 12 11 8.76l1-1.36 1 1.36L15.38 12 17 10.83 14.92 8H20v6z",
    "conversation": "M21 6h-2v9H6v2c0 .55.45 1 1 1h11l4 4V7c0-.55-.45-1-1-1zm-4 6V3c0-.55-.45-1-1-1H3c-.55 0-1 .45-1 1v14l4-4h10c.55 0 1-.45 1-1z",
    "intent": "M19 3H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zM9 17H7v-5h2v5zm4 0h-2v-7h2v7zm4 0h-2V7h2v10z",
}

# Intent type → color mapping (brand palette)
INTENT_COLORS = {
    "tech_question": "#B85A3C",      # Brand primary
    "greeting": "#6B8E23",           # Tertiary olive
    "evangelism": "#5D5D74",         # Secondary gray-purple
    "meta_question": "#D4785A",      # Primary light
    "casual_chat": "#CAC4BF",        # Text secondary
    "command_help": "#8FBC3F",       # Tertiary light
    "support": "#4CAF50",            # Success green
    "unknown": "#4D4845",            # Muted
}

@dataclass
class AgenticBehaviorConfig:
    """Configuration for the agentic behavior widget."""
    show_autoresponder: bool = True
    show_showcase: bool = True
    show_conversation_tracker: bool = True
    show_intent_distribution: bool = True
    poll_interval_ms: int = 30000

class AgenticBehaviorWidget:
    """
    Generates the agentic behavior visualization panel for the SLATE dashboard.

    Follows the FeedbackStreamGenerator component pattern:
    - dataclass config
    - generate_*_html() for each section
    - generate_css() using --sl-* tokens
    - generate_javascript() for real-time polling
    - generate_html_component() for self-contained output
    """

    def __init__(self, config: Optional[AgenticBehaviorConfig] = None):
        self.config = config or AgenticBehaviorConfig()

    def generate_autoresponder_panel(self, data: Optional[Dict] = None) -> str:
        """Auto-responder status: active jewel, response count, confidence."""
        if data is None:
            data = {}

        is_active = data.get("active", False)
        response_count = data.get("response_count", 0)
        avg_confidence = data.get("avg_confidence", 0)
        status_class = "active" if is_active else "pending"

        return f'''
<div class="agentic-subsystem">
    <div class="subsystem-header">
        <div class="subsystem-icon">
            <svg viewBox="0 0 24 24" width="16" height="16">
                <path d="{SUBSYSTEM_ICONS['autoresponder']}" fill="var(--sl-accent, #B85A3C)"/>
            </svg>
        </div>
        <span class="subsystem-name">Auto-Responder</span>
        <div class="status-jewel {status_class}"></div>
    </div>
    <div class="subsystem-stats">
        <div class="mini-stat">
            <span class="mini-value">{response_count}</span>
            <span class="mini-label">Responses</span>
        </div>
        <div class="mini-stat">
            <span class="mini-value">{avg_confidence:.0%}</span>
            <span class="mini-label">Avg Conf.</span>
        </div>
    </div>
</div>'''

    def generate_showcase_status(self, data: Optional[Dict] = None) -> str:
        """Showcase scheduler: last post, types, next scheduled."""
        if data is None:
            data = {}

        last_post = data.get("last_post_time", "Never")
        post_types = data.get("post_types", [])
        next_scheduled = data.get("next_scheduled", "—")
        is_active = data.get("active", False)
        status_class = "active" if is_active else "pending"

        types_html = ""
        if post_types:
            type_chips = " ".join(
                f'<span class="type-chip">{t}</span>' for t in post_types[:4]
            )
            types_html = f'<div class="post-types">{type_chips}</div>'

        return f'''
<div class="agentic-subsystem">
    <div class="subsystem-header">
        <div class="subsystem-icon">
            <svg viewBox="0 0 24 24" width="16" height="16">
                <path d="{SUBSYSTEM_ICONS['showcase']}" fill="var(--sl-tertiary, #6B8E23)"/>
            </svg>
        </div>
        <span class="subsystem-name">Showcase Scheduler</span>
        <div class="status-jewel {status_class}"></div>
    </div>
    <div class="subsystem-detail">
        <div class="detail-row">
            <span class="detail-label">Last Post</span>
            <span class="detail-value">{last_post}</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">Next</span>
            <span class="detail-value">{next_scheduled}</span>
        </div>
    </div>
    {types_html}
</div>'''

    def generate_conversation_tracker(self, data: Optional[Dict] = None) -> str:
        """Conversation tracker: active sessions, message buffers, expiry."""
        if data is None:
            data = {}

        active_sessions = data.get("active_sessions", 0)
        buffered_messages = data.get("buffered_messages", 0)
        channel_buffers = data.get("channel_buffers", 0)
        expiry_mins = data.get("expiry_mins", 30)

        return f'''
<div class="agentic-subsystem">
    <div class="subsystem-header">
        <div class="subsystem-icon">
            <svg viewBox="0 0 24 24" width="16" height="16">
                <path d="{SUBSYSTEM_ICONS['conversation']}" fill="var(--sl-secondary, #5D5D74)"/>
            </svg>
        </div>
        <span class="subsystem-name">Conversation Tracker</span>
        <div class="status-jewel active"></div>
    </div>
    <div class="subsystem-stats">
        <div class="mini-stat">
            <span class="mini-value" id="agentic-sessions">{active_sessions}</span>
            <span class="mini-label">Sessions</span>
        </div>
        <div class="mini-stat">
            <span class="mini-value" id="agentic-messages">{buffered_messages}</span>
            <span class="mini-label">Buffered</span>
        </div>
        <div class="mini-stat">
            <span class="mini-value">{channel_buffers}</span>
            <span class="mini-label">Channels</span>
        </div>
        <div class="mini-stat">
            <span class="mini-value">{expiry_mins}m</span>
            <span class="mini-label">Expiry</span>
        </div>
    </div>
</div>'''

    def generate_intent_heatmap(self, intents: Optional[Dict] = None) -> str:
        """Intent classification distribution as colored bar chart."""
        if intents is None:
            intents = {}

        if not intents:
            return '<div class="empty-state" style="font-size:0.7rem;">No intent data</div>'

        total = sum(intents.values()) or 1
        bars_html = []

        # Sort by count descending
        sorted_intents = sorted(intents.items(), key=lambda x: x[1], reverse=True)

        for intent_name, count in sorted_intents[:8]:
            pct = (count / total) * 100
            color = INTENT_COLORS.get(intent_name, "#4D4845")
            label = intent_name.replace("_", " ").title()

            bars_html.append(f'''
<div class="intent-row">
    <span class="intent-label">{label}</span>
    <div class="intent-bar-bg">
        <div class="intent-bar-fill" style="width: {pct:.0f}%; background: {color};"></div>
    </div>
    <span class="intent-pct">{pct:.0f}%</span>
</div>''')

        return f'''
<div class="intent-distribution">
    <div class="section-header">
        <svg viewBox="0 0 24 24" width="14" height="14">
            <path d="{SUBSYSTEM_ICONS['intent']}" fill="var(--sl-text-secondary, #CAC4BF)"/>
        </svg>
        <span>Intent Distribution</span>
    </div>
    <div class="intent-bars" id="agenticIntentBars">
        {''.join(bars_html)}
    </div>
</div>'''

    def generate_css(self) -> str:
        """Generate CSS for the agentic behavior widget."""
        return '''
/* ═══════════════════════════════════════════════════════════════════════════
   Agentic Behavior Widget — Component Styles
   Uses --sl-* design tokens from design-tokens.json source of truth
   ═══════════════════════════════════════════════════════════════════════════ */

.agentic-behavior-widget {
    background: var(--sl-bg-container, #221F1D);
    border: 1px solid var(--sl-border, rgba(255,255,255,0.06));
    border-radius: var(--sl-radius-lg, 16px);
    padding: 20px;
    font-family: var(--sl-font-sans, 'JetBrains Mono', monospace);
    color: var(--sl-text-primary, #E8E2DE);
}

.agentic-behavior-widget .widget-title {
    font-size: 14px;
    font-weight: 600;
    margin-bottom: 14px;
    display: flex;
    align-items: center;
    gap: 8px;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--sl-border, rgba(255,255,255,0.06));
}

/* Subsystem cards */
.agentic-subsystem {
    padding: 10px;
    background: rgba(255,255,255,0.02);
    border: 1px solid var(--sl-border, rgba(255,255,255,0.06));
    border-radius: var(--sl-radius-sm, 8px);
    margin-bottom: 10px;
}

.subsystem-header {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;
}

.subsystem-icon {
    width: 28px;
    height: 28px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: rgba(255,255,255,0.05);
    border-radius: var(--sl-radius-xs, 4px);
    flex-shrink: 0;
}

.subsystem-name {
    flex: 1;
    font-size: 12px;
    font-weight: 600;
    color: var(--sl-text-primary, #E8E2DE);
}

/* Mini stats grid */
.subsystem-stats {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
}

.mini-stat {
    flex: 1;
    min-width: 50px;
    text-align: center;
    padding: 6px 4px;
    background: rgba(255,255,255,0.03);
    border-radius: var(--sl-radius-xs, 4px);
}

.mini-value {
    display: block;
    font-size: 15px;
    font-weight: 700;
    color: var(--sl-accent, #B85A3C);
}

.mini-label {
    font-size: 9px;
    color: var(--sl-text-secondary, #CAC4BF);
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

/* Detail rows */
.subsystem-detail {
    display: flex;
    flex-direction: column;
    gap: 4px;
}

.detail-row {
    display: flex;
    justify-content: space-between;
    font-size: 11px;
}

.detail-label {
    color: var(--sl-text-secondary, #CAC4BF);
}

.detail-value {
    color: var(--sl-text-primary, #E8E2DE);
    font-weight: 500;
}

/* Post type chips */
.post-types {
    display: flex;
    gap: 4px;
    flex-wrap: wrap;
    margin-top: 6px;
}

.type-chip {
    font-size: 9px;
    padding: 2px 6px;
    background: rgba(107, 142, 35, 0.15);
    color: var(--sl-tertiary, #6B8E23);
    border-radius: var(--sl-radius-full, 9999px);
    text-transform: lowercase;
}

/* Intent distribution */
.intent-distribution {
    margin-top: 12px;
    padding-top: 12px;
    border-top: 1px solid var(--sl-border, rgba(255,255,255,0.06));
}

.intent-distribution .section-header {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-bottom: 10px;
    font-size: 11px;
    font-weight: 600;
    color: var(--sl-text-secondary, #CAC4BF);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

.intent-bars {
    display: flex;
    flex-direction: column;
    gap: 5px;
}

.intent-row {
    display: flex;
    align-items: center;
    gap: 8px;
}

.intent-label {
    font-size: 10px;
    color: var(--sl-text-secondary, #CAC4BF);
    width: 80px;
    text-align: right;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.intent-bar-bg {
    flex: 1;
    height: 8px;
    background: rgba(255,255,255,0.05);
    border-radius: 4px;
    overflow: hidden;
}

.intent-bar-fill {
    height: 100%;
    border-radius: 4px;
    transition: width 0.6s var(--sl-ease-expo-out, cubic-bezier(0.16, 1, 0.3, 1));
    min-width: 2px;
}

.intent-pct {
    font-size: 10px;
    color: var(--sl-text-secondary, #CAC4BF);
    width: 30px;
    text-align: right;
    font-variant-numeric: tabular-nums;
}

/* Status jewel (reuse from discord widget) */
.agentic-behavior-widget .status-jewel {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    flex-shrink: 0;
}

.agentic-behavior-widget .status-jewel.active {
    background: var(--sl-success, #4CAF50);
    box-shadow: 0 0 6px rgba(76, 175, 80, 0.4);
}

.agentic-behavior-widget .status-jewel.pending {
    background: var(--sl-warning, #FF9800);
    box-shadow: 0 0 6px rgba(255, 152, 0, 0.3);
}

.agentic-behavior-widget .status-jewel.error {
    background: var(--sl-error, #F44336);
    box-shadow: 0 0 6px rgba(244, 67, 54, 0.3);
}

/* Empty state */
.agentic-behavior-widget .empty-state {
    text-align: center;
    padding: 12px;
    color: var(--sl-text-secondary, #CAC4BF);
    font-size: 12px;
}

/* Section header in widget */
.agentic-behavior-widget .section-header {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-bottom: 10px;
    font-size: 11px;
    font-weight: 600;
    color: var(--sl-text-secondary, #CAC4BF);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
'''

    def generate_javascript(self) -> str:
        """Generate JavaScript for real-time agentic behavior data fetching."""
        poll_interval = self.config.poll_interval_ms
        return f'''
/* ═══════════════════════════════════════════════════════════════════════════
   Agentic Behavior Widget — Real-time Polling
   Fetches /api/discord/agentic, /api/discord/intents
   Poll interval: {poll_interval}ms
   ═══════════════════════════════════════════════════════════════════════════ */

function refreshAgenticWidget() {{
    // Fetch agentic subsystem statuses
    fetch("/api/discord/agentic")
        .then(r => r.ok ? r.json() : {{}})
        .then(data => {{
            // Update session count
            const sessionsEl = document.getElementById("agentic-sessions");
            if (sessionsEl && data.conversation_tracker) {{
                sessionsEl.textContent = data.conversation_tracker.active_sessions || 0;
            }}
            const messagesEl = document.getElementById("agentic-messages");
            if (messagesEl && data.conversation_tracker) {{
                messagesEl.textContent = data.conversation_tracker.buffered_messages || 0;
            }}
            // Update auto-responder jewel
            const arJewels = document.querySelectorAll(".agentic-behavior-widget .agentic-subsystem:first-child .status-jewel");
            arJewels.forEach(j => {{
                if (data.autoresponder && data.autoresponder.active) {{
                    j.className = "status-jewel active";
                }} else {{
                    j.className = "status-jewel pending";
                }}
            }});
        }})
        .catch(() => {{}});

    // Fetch intent distribution
    fetch("/api/discord/intents")
        .then(r => r.ok ? r.json() : {{}})
        .then(data => {{
            const barsContainer = document.getElementById("agenticIntentBars");
            if (!barsContainer || !data.intents) return;

            const intents = data.intents;
            const total = Object.values(intents).reduce((a, b) => a + b, 0) || 1;

            // Intent color map
            const colors = {{
                "tech_question": "#B85A3C",
                "greeting": "#6B8E23",
                "evangelism": "#5D5D74",
                "meta_question": "#D4785A",
                "casual_chat": "#CAC4BF",
                "command_help": "#8FBC3F",
                "support": "#4CAF50",
                "unknown": "#4D4845",
            }};

            // Sort by count
            const sorted = Object.entries(intents).sort((a, b) => b[1] - a[1]).slice(0, 8);

            let html = "";
            sorted.forEach(([name, count]) => {{
                const pct = ((count / total) * 100).toFixed(0);
                const color = colors[name] || "#4D4845";
                const label = name.replace(/_/g, " ").replace(/\\b\\w/g, c => c.toUpperCase());
                html += `<div class="intent-row">
                    <span class="intent-label">${{label}}</span>
                    <div class="intent-bar-bg">
                        <div class="intent-bar-fill" style="width: ${{pct}}%; background: ${{color}};"></div>
                    </div>
                    <span class="intent-pct">${{pct}}%</span>
                </div>`;
            }});
            barsContainer.innerHTML = html;
        }})
        .catch(() => {{}});
}}

// Poll at configured interval
setInterval(refreshAgenticWidget, {poll_interval});

// Initial fetch
if (document.readyState === "loading") {{
    document.addEventListener("DOMContentLoaded", refreshAgenticWidget);
}} else {{
    refreshAgenticWidget();
}}
'''

    def generate_html_component(
        self,
        autoresponder: Optional[Dict] = None,
        showcase: Optional[Dict] = None,
        conversation: Optional[Dict] = None,
        intents: Optional[Dict] = None,
        include_styles: bool = True,
        include_scripts: bool = True,
    ) -> str:
        """Generate complete HTML component with styles and scripts."""
        html = ['<div class="agentic-behavior-widget" id="agenticBehaviorWidget">']

        if include_styles:
            html.append(f'<style>{self.generate_css()}</style>')

        # Widget title
        html.append('''
<div class="widget-title">
    <svg viewBox="0 0 24 24" width="18" height="18">
        <path d="M21 10.12h-6.78l2.74-2.82c-2.73-2.7-7.15-2.8-9.88-.1-2.73 2.71-2.73 7.08 0 9.79s7.15 2.71 9.88 0C18.32 15.65 19 14.08 19 12.1h2c0 1.98-.88 4.55-2.64 6.29-3.51 3.48-9.21 3.48-12.72 0-3.5-3.47-3.53-9.11-.02-12.58s9.14-3.49 12.65 0L21 3v7.12z" fill="var(--sl-accent, #B85A3C)"/>
    </svg>
    <span>Agentic Behaviors</span>
</div>''')

        if self.config.show_autoresponder:
            html.append(self.generate_autoresponder_panel(autoresponder))

        if self.config.show_showcase:
            html.append(self.generate_showcase_status(showcase))

        if self.config.show_conversation_tracker:
            html.append(self.generate_conversation_tracker(conversation))

        if self.config.show_intent_distribution:
            html.append(self.generate_intent_heatmap(intents))

        if include_scripts:
            html.append(f'<script>{self.generate_javascript()}</script>')

        html.append('</div>')
        return '\n'.join(html)

# ── Factory Function ────────────────────────────────────────────────────────

def generate_agentic_widget(
    autoresponder: Optional[Dict] = None,
    showcase: Optional[Dict] = None,
    conversation: Optional[Dict] = None,
    intents: Optional[Dict] = None,
    config: Optional[AgenticBehaviorConfig] = None,
) -> str:
    """Factory function to generate agentic behavior widget HTML."""
    generator = AgenticBehaviorWidget(config)
    return generator.generate_html_component(autoresponder, showcase, conversation, intents)

# ── CLI ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="SLATE Agentic Behavior Widget Generator")
    parser.add_argument("--output", type=str, help="Output file path")
    parser.add_argument("--demo", action="store_true", help="Generate demo with sample data")
    args = parser.parse_args()

    if args.demo:
        autoresponder = {"active": True, "response_count": 48, "avg_confidence": 0.82}
        showcase = {
            "active": True,
            "last_post_time": "2h ago",
            "post_types": ["system_pulse", "tech_progress", "daily_insight"],
            "next_scheduled": "In 4h",
        }
        conversation = {"active_sessions": 3, "buffered_messages": 12, "channel_buffers": 2, "expiry_mins": 30}
        intents = {
            "tech_question": 25,
            "greeting": 18,
            "evangelism": 12,
            "casual_chat": 8,
            "meta_question": 6,
            "command_help": 4,
            "support": 3,
        }
    else:
        autoresponder = showcase = conversation = intents = None

    widget = AgenticBehaviorWidget()
    output = widget.generate_html_component(autoresponder, showcase, conversation, intents)

    if args.output:
        with open(args.output, 'w') as f:
            f.write(f'<!DOCTYPE html><html><head><meta charset="UTF-8"><title>Agentic Behaviors</title></head><body style="background:#1A1816;padding:40px;max-width:400px;">{output}</body></html>')
        print(f"Generated: {args.output}")
    else:
        print(output)
