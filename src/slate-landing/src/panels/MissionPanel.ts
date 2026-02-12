// Created: 2026-02-11T23:34:00-05:00 | Author: Gemini (Antigravity) | Change: Modular mission panel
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
        const cy = y + 32;

        for (let i = 0; i < CATEGORIES.length; i++) {
            const iy = cy + i * 22;
            const cat = CATEGORIES[i];
            const color = CATEGORY_COLORS[cat] ?? aurora.getBorderColor();
            this.scene.add.circle(cx + 4, iy + 6, 3, color, 0.8);
            const text = this.mono(cx + 14, iy, `${cat.toUpperCase()}: —`, hexToCSS(aurora.getBrandColors('slate').accent));
            this.categoryTexts.push(text);
        }

        // ── Mission Log (separate panel) ────────────────────
        this.createFrame.call({ scene: this.scene, config: this.logConfig } as any, '⏱ RECENT MISSIONS');
        const lx = this.logConfig.x + 15;
        const ly = this.logConfig.y + 32;

        for (let i = 0; i < 3; i++) {
            const text = this.mono(lx, ly + i * 14, '—');
            this.missionLogTexts.push(text);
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
                    this.categoryTexts[i].setColor(rate >= 0.8 ? greenCSS : rate >= 0.5 ? amberCSS : redCSS);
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
                    const name = (m.mission ?? '').substring(0, 28);
                    this.missionLogTexts[i].setText(`${icon} ${name} (${m.durationMs?.toFixed(0) ?? '?'}ms)`);
                    this.missionLogTexts[i].setColor(color);
                } else {
                    this.missionLogTexts[i].setText('');
                }
            }
        }
    }
}
