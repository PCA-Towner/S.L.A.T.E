// Created: 2026-02-11T23:32:00-05:00 | Author: Gemini (Antigravity) | Change: Modular GPU status panel
// NOTE: All AIs modifying this file must add a dated comment.

import { GameObjects } from 'phaser';
import { DashboardPanel } from './DashboardPanel';
import { aurora, sampleAurora, hslToHex, FONTS } from '../systems/AuroraTheme';

export class GPUStatusPanel extends DashboardPanel {
    private gpuBars: GameObjects.Rectangle[] = [];
    private barMaxWidth = 0;

    create(): void {
        const { x: px, y: py, width: pw } = this.config;
        const x = px + 15;
        const y = py + 35;
        this.barMaxWidth = pw - 100;

        const gpuNames = ['GPU 0 — RTX 5070 Ti', 'GPU 1 — RTX 5070 Ti'];
        const loadColor = hslToHex(sampleAurora(0.33)); // green
        const vramColor = hslToHex(sampleAurora(0.15)); // amber

        for (let i = 0; i < 2; i++) {
            const by = y + i * 72;

            // GPU name
            const brandColor = aurora.getBrandColors('slate');
            this.scene.add.text(x, by, gpuNames[i], {
                fontFamily: FONTS.BODY, fontSize: '11px',
                color: `#${brandColor.accent.toString(16).padStart(6, '0')}`,
            });

            // Load bar
            this.label(x, by + 18, 'LOAD');
            this.scene.add.rectangle(x + 40 + this.barMaxWidth / 2, by + 22, this.barMaxWidth, 12, aurora.getSurface())
                .setStrokeStyle(1, aurora.getBorderColor(), 0.3);
            const loadBar = this.scene.add.rectangle(x + 40, by + 22, 0, 10, loadColor).setOrigin(0, 0.5);
            this.gpuBars.push(loadBar);

            // VRAM bar
            this.label(x, by + 38, 'VRAM');
            this.scene.add.rectangle(x + 40 + this.barMaxWidth / 2, by + 42, this.barMaxWidth, 12, aurora.getSurface())
                .setStrokeStyle(1, aurora.getBorderColor(), 0.3);
            const vramBar = this.scene.add.rectangle(x + 40, by + 42, 0, 10, vramColor).setOrigin(0, 0.5);
            this.gpuBars.push(vramBar);
        }
    }

    applyData(data: { gpuLoad?: number[]; gpuMemory?: number[] }): void {
        for (let i = 0; i < 2; i++) {
            const loadBar = this.gpuBars[i * 2];
            const vramBar = this.gpuBars[i * 2 + 1];
            if (loadBar && data.gpuLoad) {
                loadBar.setSize(this.barMaxWidth * (data.gpuLoad[i] ?? 0) / 100, 10);
            }
            if (vramBar && data.gpuMemory) {
                vramBar.setSize(this.barMaxWidth * (data.gpuMemory[i] ?? 0) / 100, 10);
            }
        }
    }

    setDemoMode(demo: boolean): void {
        // Could relabel GPUs for demo mode — future enhancement
    }
}
