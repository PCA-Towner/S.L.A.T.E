// Created: 2026-02-11T23:34:00-05:00 | Author: Gemini (Antigravity) | Change: Modular system + ML inference panel
// Modified: 2026-02-12T01:58:00-05:00 | Author: Gemini (Antigravity) | Change: Larger text, lit glow, better model display
// NOTE: All AIs modifying this file must add a dated comment.

import { GameObjects } from 'phaser';
import { DashboardPanel, PanelConfig } from './DashboardPanel';
import { aurora, sampleAurora, hslToHex, hexToCSS, FONTS, WEIGHT } from '../systems/AuroraTheme';

interface ModelMetric {
    name: string;
    tokPerSec: number;
    status: 'loaded' | 'idle' | 'error';
    gpu: number;
}

export class SystemPanel extends DashboardPanel {
    private sysTexts: Map<string, GameObjects.Text> = new Map();
    private modelTexts: GameObjects.Text[] = [];
    private chromaText!: GameObjects.Text;

    // Takes two configs: system bar + ML inference
    private mlConfig: PanelConfig;

    constructor(scene: Phaser.Scene, sysConfig: PanelConfig, mlConfig: PanelConfig) {
        super(scene, sysConfig);
        this.mlConfig = mlConfig;
    }

    create(): void {
        // ── System bar ──────────────────────────────────────
        const { x, y, width: w } = this.config;
        const sx = x + 15;
        const sy = y + 40;

        const items = ['CPU', 'RAM', 'DISK', 'NET'];
        const spacing = (w - 30) / items.length;
        for (let i = 0; i < items.length; i++) {
            const ix = sx + i * spacing;
            this.label(ix, sy - 10, items[i]);
            const valText = this.value(ix + 42, sy - 10, '—', '14px');
            this.sysTexts.set(`sys_${items[i].toLowerCase()}`, valText);
        }

        // ── ML Inference (frame drawn by DashboardScene orchestrator) ──
        if (this.mlConfig.width > 0) {
            const mx = this.mlConfig.x + 15;
            const my = this.mlConfig.y + 38;
            const mw = this.mlConfig.width - 30;

            // Pre-create 3 model slots + 1 ChromaDB
            const modelSpacing = mw / 4;
            const greenCSS = hexToCSS(hslToHex(sampleAurora(0.33)));
            for (let i = 0; i < 3; i++) {
                const mt = this.scene.add.text(mx + i * modelSpacing, my, '', {
                    fontFamily: FONTS.MONO,
                    fontSize: '12px',
                    color: greenCSS,
                    lineSpacing: 4,
                    shadow: {
                        offsetX: 0, offsetY: 0, blur: 4,
                        color: greenCSS,
                        fill: true, stroke: false,
                    },
                });
                this.modelTexts.push(mt);
            }
            this.chromaText = this.scene.add.text(mx + 3 * modelSpacing, my, 'ChromaDB\n—', {
                fontFamily: FONTS.MONO,
                fontSize: '12px',
                color: hexToCSS(aurora.getBrandColors('slate').accent),
                lineSpacing: 4,
                shadow: {
                    offsetX: 0, offsetY: 0, blur: 4,
                    color: hexToCSS(aurora.getBrandColors('slate').accent),
                    fill: true, stroke: false,
                },
            });
        } else {
            // Fallback — create hidden placeholder so applyData doesn't crash
            this.chromaText = this.scene.add.text(-999, -999, '');
        }
    }

    applyData(data: {
        cpu?: number; memory?: number;
        models?: ModelMetric[]; chromaDbEmbeddings?: number;
    }): void {
        // System bar
        if (data.cpu !== undefined) this.sysTexts.get('sys_cpu')?.setText(`${Math.round(data.cpu)}%`);
        if (data.memory !== undefined) this.sysTexts.get('sys_ram')?.setText(`${Math.round(data.memory)}%`);
        this.sysTexts.get('sys_disk')?.setText('—');
        this.sysTexts.get('sys_net')?.setText('127.0.0.1');

        // ML models
        if (data.models) {
            const greenCSS = hexToCSS(hslToHex(sampleAurora(0.33)));
            const amberCSS = hexToCSS(hslToHex(sampleAurora(0.12)));
            const redCSS = hexToCSS(hslToHex(sampleAurora(0.0)));
            for (let i = 0; i < this.modelTexts.length && i < data.models.length; i++) {
                const model = data.models[i];
                const color = model.status === 'loaded' ? greenCSS : model.status === 'idle' ? amberCSS : redCSS;
                this.modelTexts[i].setText(`${model.name}\n${model.tokPerSec} tok/s`);
                this.modelTexts[i].setColor(color);
                this.modelTexts[i].setShadow(0, 0, color, 4, true, false);
            }
        }
        if (data.chromaDbEmbeddings !== undefined) {
            this.chromaText.setText(`ChromaDB\n${data.chromaDbEmbeddings.toLocaleString()}`);
        }
    }
}
