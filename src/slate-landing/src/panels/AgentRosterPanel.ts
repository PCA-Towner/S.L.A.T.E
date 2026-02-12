// Created: 2026-02-11T23:34:00-05:00 | Author: Gemini (Antigravity) | Change: Modular agent roster panel
// NOTE: All AIs modifying this file must add a dated comment.

import { DashboardPanel } from './DashboardPanel';
import { aurora, FONTS } from '../systems/AuroraTheme';
import { LANDING_CONFIG } from '../config';

export class AgentRosterPanel extends DashboardPanel {
    create(): void {
        const { x, y, width: w } = this.config;
        const ax = x + 15;
        const ay = y + 32;

        const agents = LANDING_CONFIG.AGENTS;
        for (let i = 0; i < agents.length; i++) {
            const iy = ay + i * 18;
            this.scene.add.circle(ax + 5, iy + 5, 3, agents[i].color, 0.9);
            this.scene.add.text(ax + 14, iy - 1, agents[i].name, {
                fontFamily: FONTS.BODY, fontSize: '10px', color: aurora.getTextPrimary(),
            });
            this.scene.add.text(ax + w - 30, iy - 1, agents[i].role, {
                fontFamily: FONTS.MONO, fontSize: '9px', color: aurora.getTextSecondary(),
            }).setOrigin(1, 0);
        }
    }

    applyData(_data: any): void {
        // Static roster — no live data binding needed
    }
}
