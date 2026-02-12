// Created: 2026-02-11T23:32:00-05:00 | Author: Gemini (Antigravity) | Change: Modular GPU status panel
// Modified: 2026-02-12T01:58:00-05:00 | Author: Gemini (Antigravity) | Change: Larger text, lit glow, bar glow effects
// NOTE: All AIs modifying this file must add a dated comment.

import { GameObjects } from 'phaser';
import { DashboardPanel } from './DashboardPanel';
import { aurora, sampleAurora, hslToHex, hexToCSS, FONTS, WEIGHT } from '../systems/AuroraTheme';

export class GPUStatusPanel extends DashboardPanel {
    private gpuBars: GameObjects.Rectangle[] = [];
    private barGlows: GameObjects.Graphics[] = [];
    private barMaxWidth = 0;

    create(): void {
        const { x: px, y: py, width: pw } = this.config;
        const x = px + 15;
        const y = py + 38;
        this.barMaxWidth = pw - 110;

        const gpuNames = ['GPU 0 — RTX 5070 Ti', 'GPU 1 — RTX 5070 Ti'];
        const loadColor = hslToHex(sampleAurora(0.33)); // green
        const vramColor = hslToHex(sampleAurora(0.15)); // amber

        for (let i = 0; i < 2; i++) {
            const by = y + i * 80;

            // GPU name — larger with brand glow
            const brandColor = aurora.getBrandColors('slate');
            this.scene.add.text(x, by, gpuNames[i], {
                fontFamily: FONTS.BODY,
                fontSize: '14px',
                fontStyle: WEIGHT.SEMIBOLD,
                color: `#${brandColor.accent.toString(16).padStart(6, '0')}`,
                shadow: {
                    offsetX: 0, offsetY: 0, blur: 6,
                    color: `#${brandColor.accent.toString(16).padStart(6, '0')}`,
                    fill: true, stroke: false,
                },
            });

            // Load bar
            this.label(x, by + 22, 'LOAD');
            const loadBgX = x + 50;
            this.scene.add.rectangle(loadBgX + this.barMaxWidth / 2, by + 27, this.barMaxWidth, 16, aurora.getSurface(), 0.15)
                .setStrokeStyle(1, aurora.getBorderColor(), 0.2);
            // Glow behind bar
            const loadGlow = this.scene.add.graphics();
            this.barGlows.push(loadGlow);
            const loadBar = this.scene.add.rectangle(loadBgX, by + 27, 0, 14, loadColor).setOrigin(0, 0.5);
            this.gpuBars.push(loadBar);

            // VRAM bar
            this.label(x, by + 46, 'VRAM');
            this.scene.add.rectangle(loadBgX + this.barMaxWidth / 2, by + 51, this.barMaxWidth, 16, aurora.getSurface(), 0.15)
                .setStrokeStyle(1, aurora.getBorderColor(), 0.2);
            const vramGlow = this.scene.add.graphics();
            this.barGlows.push(vramGlow);
            const vramBar = this.scene.add.rectangle(loadBgX, by + 51, 0, 14, vramColor).setOrigin(0, 0.5);
            this.gpuBars.push(vramBar);
        }
    }

    update(delta: number): void {
        super.update(delta);
        // Update bar glows
        for (let i = 0; i < this.barGlows.length; i++) {
            const bar = this.gpuBars[i];
            const glow = this.barGlows[i];
            if (!bar || !glow) continue;
            glow.clear();
            if (bar.width > 2) {
                const color = i % 2 === 0 ? hslToHex(sampleAurora(0.33)) : hslToHex(sampleAurora(0.15));
                const breathe = 0.06 + Math.sin(this.elapsed * 2 + i) * 0.02;
                glow.fillStyle(color, breathe);
                glow.fillRect(bar.x, bar.y - 10, bar.width, 20);
            }
        }
    }

    applyData(data: { gpuLoad?: number[]; gpuMemory?: number[] }): void {
        for (let i = 0; i < 2; i++) {
            const loadBar = this.gpuBars[i * 2];
            const vramBar = this.gpuBars[i * 2 + 1];
            if (loadBar && data.gpuLoad) {
                loadBar.setSize(this.barMaxWidth * (data.gpuLoad[i] ?? 0) / 100, 14);
            }
            if (vramBar && data.gpuMemory) {
                vramBar.setSize(this.barMaxWidth * (data.gpuMemory[i] ?? 0) / 100, 14);
            }
        }
    }

    setDemoMode(demo: boolean): void {
        // Could relabel GPUs for demo mode — future enhancement
    }
}
