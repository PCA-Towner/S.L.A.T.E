// Created: 2026-02-11T23:34:00-05:00 | Author: Gemini (Antigravity) | Change: Modular mission panel
// Modified: 2026-02-12T01:58:00-05:00 | Author: Gemini (Antigravity) | Change: Larger text, lit glow, better category display
// NOTE: All AIs modifying this file must add a dated comment.

import { GameObjects } from 'phaser';
import { DashboardPanel, PanelConfig } from './DashboardPanel';
import { aurora, sampleAurora, hslToHex, hexToCSS } from '../systems/AuroraTheme';

interface CategoryMetric {
    total: number;
    success: number;
    totalMs: number;
    avgMs: number;
    rate: string;
}

interface MissionResult {
    mission: string;
    category: string;
    durationMs: number;
    success: boolean;
    error?: string;
    timestamp?: string;
}

const CATEGORY_COLORS: Record<string, number> = {
    stability: hslToHex(sampleAurora(0.33)),  // green
    execution: hslToHex(sampleAurora(0.55)),  // blue
    infrastructure: hslToHex(sampleAurora(0.12)),  // amber
    security: hslToHex(sampleAurora(0.0)),   // red
    alignment: hslToHex(sampleAurora(0.80)),  // violet
    cicd: hslToHex(sampleAurora(0.45)),  // cyan
};

const CATEGORIES = ['stability', 'execution', 'infrastructure', 'security', 'alignment', 'cicd'];

export class MissionPanel extends DashboardPanel {
    private categoryTexts: GameObjects.Text[] = [];
    private categoryDots: GameObjects.Arc[] = [];
    private missionLogTexts: GameObjects.Text[] = [];

    // Takes two configs: one for category panel, one for log panel
    private logConfig: PanelConfig;

    constructor(scene: Phaser.Scene, categoryConfig: PanelConfig, logConfig: PanelConfig) {
        super(scene, categoryConfig);
        this.logConfig = logConfig;
    }

    create(): void {
        // ── Categories ──────────────────────────────────────
        const { x, y } = this.config;
        const cx = x + 15;
        const cy = y + 35;

        for (let i = 0; i < CATEGORIES.length; i++) {
            const iy = cy + i * 26;
            const cat = CATEGORIES[i];
            const color = CATEGORY_COLORS[cat] ?? aurora.getBorderColor();

            // Glow behind dot
            const glowDot = this.scene.add.graphics();
            glowDot.fillStyle(color, 0.12);
            glowDot.fillCircle(cx + 5, iy + 7, 8);

            // Status dot — larger
            const dot = this.scene.add.circle(cx + 5, iy + 7, 4, color, 0.8);
            this.categoryDots.push(dot);

            // Category text — larger with glow
            const text = this.mono(cx + 16, iy, `${cat.toUpperCase()}: —`, hexToCSS(aurora.getBrandColors('slate').accent));
            text.setFontSize(12);
            text.setShadow(0, 0, hexToCSS(color), 4, true, false);
            this.categoryTexts.push(text);
        }

        // ── Mission Log texts (frame is drawn by DashboardScene orchestrator) ─
        if (this.logConfig.width > 0) {
            const lx = this.logConfig.x + 15;
            const ly = this.logConfig.y + 35;
            for (let i = 0; i < 3; i++) {
                const text = this.mono(lx, ly + i * 20, '—');
                text.setFontSize(12);
                text.setShadow(0, 0, 'rgba(255,255,255,0.1)', 3, true, false);
                this.missionLogTexts.push(text);
            }
        }
    }

    update(delta: number): void {
        super.update(delta);
        // Subtle pulse on category dots
        for (let i = 0; i < this.categoryDots.length; i++) {
            const pulse = 0.6 + Math.sin(this.elapsed * 1.2 + i * 1.1) * 0.3;
            this.categoryDots[i].setAlpha(pulse);
        }
    }

    applyData(data: { categories?: Record<string, CategoryMetric>; history?: MissionResult[] }): void {
        // Categories
        if (data.categories) {
            for (let i = 0; i < CATEGORIES.length && i < this.categoryTexts.length; i++) {
                const cat = CATEGORIES[i];
                const d = data.categories[cat];
                if (d) {
                    this.categoryTexts[i].setText(
                        `${cat.toUpperCase()}: ${d.success}/${d.total} (${d.rate}) avg ${d.avgMs?.toFixed(0) ?? '?'}ms`
                    );
                    const rate = d.total > 0 ? d.success / d.total : 0;
                    const greenCSS = hexToCSS(hslToHex(sampleAurora(0.33)));
                    const amberCSS = hexToCSS(hslToHex(sampleAurora(0.12)));
                    const redCSS = hexToCSS(hslToHex(sampleAurora(0.0)));
                    const color = rate >= 0.8 ? greenCSS : rate >= 0.5 ? amberCSS : redCSS;
                    this.categoryTexts[i].setColor(color);
                    this.categoryTexts[i].setShadow(0, 0, color, 4, true, false);
                } else {
                    this.categoryTexts[i].setText(`${cat.toUpperCase()}: —`);
                    this.categoryTexts[i].setColor(aurora.getTextSecondary());
                }
            }
        }

        // Mission log
        if (data.history) {
            const recent = data.history.slice(-3).reverse();
            for (let i = 0; i < this.missionLogTexts.length; i++) {
                if (i < recent.length) {
                    const m = recent[i];
                    const icon = m.success ? '✓' : '✕';
                    const color = m.success
                        ? hexToCSS(hslToHex(sampleAurora(0.33)))
                        : hexToCSS(hslToHex(sampleAurora(0.0)));
                    const name = (m.mission ?? '').substring(0, 32);
                    this.missionLogTexts[i].setText(`${icon} ${name} (${m.durationMs?.toFixed(0) ?? '?'}ms)`);
                    this.missionLogTexts[i].setColor(color);
                    this.missionLogTexts[i].setShadow(0, 0, color, 3, true, false);
                } else {
                    this.missionLogTexts[i].setText('');
                }
            }
        }
    }
}
