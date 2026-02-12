// Created: 2026-02-11T23:34:00-05:00 | Author: Gemini (Antigravity) | Change: Modular agent roster panel
// Modified: 2026-02-12T01:58:00-05:00 | Author: Gemini (Antigravity) | Change: Larger text, lit glow, colored dots with pulse
// NOTE: All AIs modifying this file must add a dated comment.

import { GameObjects } from 'phaser';
import { DashboardPanel } from './DashboardPanel';
import { aurora, FONTS, WEIGHT } from '../systems/AuroraTheme';
import { LANDING_CONFIG } from '../config';

export class AgentRosterPanel extends DashboardPanel {
    private dots: GameObjects.Arc[] = [];

    create(): void {
        const { x, y, width: w } = this.config;
        const ax = x + 15;
        const ay = y + 35;

        const agents = LANDING_CONFIG.AGENTS;
        for (let i = 0; i < agents.length; i++) {
            const iy = ay + i * 22;

            // Status dot — larger, with glow ring
            const dot = this.scene.add.circle(ax + 6, iy + 6, 4, agents[i].color, 0.9);
            this.dots.push(dot);

            // Glow behind dot
            const glowDot = this.scene.add.graphics();
            glowDot.fillStyle(agents[i].color, 0.15);
            glowDot.fillCircle(ax + 6, iy + 6, 8);

            // Agent name — larger with lit glow
            this.scene.add.text(ax + 18, iy - 2, agents[i].name, {
                fontFamily: FONTS.BODY,
                fontSize: '13px',
                fontStyle: WEIGHT.SEMIBOLD,
                color: aurora.getTextPrimary(),
                shadow: {
                    offsetX: 0, offsetY: 0, blur: 6,
                    color: 'rgba(255,255,255,0.15)',
                    fill: true, stroke: false,
                },
            });

            // Role — right-aligned, lit
            this.scene.add.text(ax + w - 35, iy - 2, agents[i].role, {
                fontFamily: FONTS.MONO,
                fontSize: '11px',
                color: aurora.getTextSecondary(),
                shadow: {
                    offsetX: 0, offsetY: 0, blur: 3,
                    color: 'rgba(255,255,255,0.08)',
                    fill: true, stroke: false,
                },
            }).setOrigin(1, 0);
        }
    }

    update(delta: number): void {
        super.update(delta);
        // Subtle pulse on dots to show "alive"
        for (let i = 0; i < this.dots.length; i++) {
            const pulse = 0.6 + Math.sin(this.elapsed * 1.5 + i * 0.8) * 0.3;
            this.dots[i].setAlpha(pulse);
        }
    }

    applyData(_data: any): void {
        // Static roster — no live data binding needed
    }
}
