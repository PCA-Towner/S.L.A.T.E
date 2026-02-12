// Created: 2026-02-11 | Author: Claude Opus 4.6 | Change: Brand/Design scene — replaces brand.html
// Live visualization of SLATE design tokens, colors, typography, Watchmaker aesthetic

import Phaser from 'phaser';
import { SLATE } from '../config';
import { drawBlueprintGrid, makeTactile, createButton, transitionTo, FPSOverlay } from '../systems/Tactile';
import type { WorkflowMLPlugin } from '../plugins/WorkflowMLPlugin';

export class BrandScene extends Phaser.Scene {
    private fpsOverlay!: FPSOverlay;

    constructor() {
        super({ key: 'BrandScene' });
    }

    create(): void {
        const { width, height } = this.cameras.main;
        const cx = width / 2;
        const ml = this.workflowML as WorkflowMLPlugin;

        this.cameras.main.fadeIn(SLATE.TACTILE.TRANSITION, 0x0D, 0x1B, 0x2A);
        drawBlueprintGrid(this);

        // Title
        this.add.text(cx, 28, 'SLATE Brand Identity', {
            fontFamily: SLATE.FONT.HEADING,
            fontSize: '26px',
            fontStyle: 'bold',
            color: SLATE.HEX.ON_SURFACE,
        }).setOrigin(0.5);

        this.add.text(cx, 54, 'Watchmaker Design Philosophy \u2022 design-tokens.json v3.1.0', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '10px',
            color: SLATE.HEX.ON_SURFACE_DIM,
        }).setOrigin(0.5);

        // ── COLOR PALETTE ─────────────────────────────────────────────────
        this.add.text(32, 90, 'COLOR TOKENS', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '11px',
            fontStyle: 'bold',
            color: SLATE.HEX.PRIMARY,
        });

        const colorTokens: [string, number, string][] = [
            ['Primary', SLATE.COLOR.PRIMARY, SLATE.HEX.PRIMARY],
            ['Primary Light', SLATE.COLOR.PRIMARY_LIGHT, SLATE.HEX.PRIMARY_LIGHT],
            ['Primary Dark', SLATE.COLOR.PRIMARY_DARK, SLATE.HEX.PRIMARY_DARK],
            ['Blueprint BG', SLATE.COLOR.BLUEPRINT_BG, SLATE.HEX.BLUEPRINT_BG],
            ['Blueprint Accent', SLATE.COLOR.BLUEPRINT_ACCENT, SLATE.HEX.BLUEPRINT_ACCENT],
            ['Surface', SLATE.COLOR.SURFACE, '#0A0A0A'],
            ['Surface Elevated', SLATE.COLOR.SURFACE_ELEVATED, '#1A1A1A'],
            ['On Surface', SLATE.COLOR.ON_SURFACE, SLATE.HEX.ON_SURFACE],
        ];

        const swatchSize = 36;
        const swatchGap = 12;
        const swatchStartX = 32;
        const swatchStartY = 114;
        const colWidth = (width - 64) / 4;

        colorTokens.forEach((token, i) => {
            const col = i % 4;
            const row = Math.floor(i / 4);
            const sx = swatchStartX + col * colWidth;
            const sy = swatchStartY + row * 72;

            const swatch = this.add.rectangle(sx + swatchSize / 2, sy + swatchSize / 2, swatchSize, swatchSize, token[1])
                .setStrokeStyle(1, SLATE.COLOR.ON_SURFACE_DIM, 0.3);
            makeTactile(this, swatch);

            this.add.text(sx + swatchSize + 8, sy + 4, token[0], {
                fontFamily: SLATE.FONT.HEADING,
                fontSize: '11px',
                fontStyle: 'bold',
                color: SLATE.HEX.ON_SURFACE,
            });
            this.add.text(sx + swatchSize + 8, sy + 20, token[2], {
                fontFamily: SLATE.FONT.MONO,
                fontSize: '10px',
                color: SLATE.HEX.ON_SURFACE_DIM,
            });
        });

        // ── STATUS JEWELS ─────────────────────────────────────────────────
        this.add.text(32, 270, 'STATUS JEWELS', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '11px',
            fontStyle: 'bold',
            color: SLATE.HEX.PRIMARY,
        });

        const jewels: [string, number][] = [
            ['Active', SLATE.COLOR.JEWEL_ACTIVE],
            ['Pending', SLATE.COLOR.JEWEL_PENDING],
            ['Error', SLATE.COLOR.JEWEL_ERROR],
            ['Inactive', SLATE.COLOR.JEWEL_INACTIVE],
        ];

        jewels.forEach((j, i) => {
            const jx = 50 + i * 160;
            const jy = 300;
            const circle = this.add.circle(jx, jy, 10, j[1]);

            // Pulsing animation
            this.tweens.add({
                targets: circle,
                alpha: { from: 1, to: 0.5 },
                duration: 800,
                yoyo: true,
                repeat: -1,
                delay: i * 200,
                ease: 'Sine.easeInOut',
            });

            this.add.text(jx + 18, jy, j[0], {
                fontFamily: SLATE.FONT.MONO,
                fontSize: '11px',
                color: SLATE.HEX.ON_SURFACE,
            }).setOrigin(0, 0.5);
        });

        // ── TYPOGRAPHY ────────────────────────────────────────────────────
        this.add.text(32, 340, 'TYPOGRAPHY', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '11px',
            fontStyle: 'bold',
            color: SLATE.HEX.PRIMARY,
        });

        const fonts: [string, string, string][] = [
            ['Heading / Body', SLATE.FONT.HEADING, 'Inter, system-ui, sans-serif'],
            ['Monospace', SLATE.FONT.MONO, 'JetBrains Mono, Cascadia Code, Consolas'],
        ];

        fonts.forEach((f, i) => {
            const fy = 368 + i * 60;
            this.add.text(32, fy, f[0], {
                fontFamily: f[1],
                fontSize: '16px',
                fontStyle: 'bold',
                color: SLATE.HEX.ON_SURFACE,
            });
            this.add.text(32, fy + 22, 'The quick brown fox jumps over the lazy dog', {
                fontFamily: f[1],
                fontSize: '13px',
                color: SLATE.HEX.ON_SURFACE_DIM,
            });
            this.add.text(32, fy + 40, f[2], {
                fontFamily: SLATE.FONT.MONO,
                fontSize: '9px',
                color: SLATE.HEX.BLUEPRINT_ACCENT,
            });
        });

        // ── GRID SYSTEM ───────────────────────────────────────────────────
        this.add.text(cx + 80, 340, 'GRID SYSTEM', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '11px',
            fontStyle: 'bold',
            color: SLATE.HEX.PRIMARY,
        });

        // Draw sample grid
        const gridGfx = this.add.graphics();
        const gridX = cx + 80;
        const gridY = 364;
        const gridW = 256;
        const gridH = 128;
        gridGfx.lineStyle(1, SLATE.COLOR.BLUEPRINT_ACCENT, 0.2);
        for (let x = gridX; x <= gridX + gridW; x += SLATE.GRID_SIZE) {
            gridGfx.lineBetween(x, gridY, x, gridY + gridH);
        }
        for (let y = gridY; y <= gridY + gridH; y += SLATE.GRID_SIZE) {
            gridGfx.lineBetween(gridX, y, gridX + gridW, y);
        }
        gridGfx.lineStyle(1, SLATE.COLOR.PRIMARY, 0.3);
        gridGfx.strokeRect(gridX, gridY, gridW, gridH);

        this.add.text(gridX + gridW / 2, gridY + gridH + 12, `${SLATE.GRID_UNIT}px base \u2022 ${SLATE.GRID_SIZE}px cells`, {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '9px',
            color: SLATE.HEX.ON_SURFACE_DIM,
        }).setOrigin(0.5);

        // ── PRINCIPLES ────────────────────────────────────────────────────
        const principles = ['Precision', 'Mechanism', 'Depth', 'Function', 'Craft'];
        this.add.text(32, 530, 'WATCHMAKER PRINCIPLES', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '11px',
            fontStyle: 'bold',
            color: SLATE.HEX.PRIMARY,
        });

        principles.forEach((p, i) => {
            const px = 32 + i * (width - 64) / principles.length;
            this.add.text(px, 554, `\u2726 ${p}`, {
                fontFamily: SLATE.FONT.HEADING,
                fontSize: '12px',
                color: SLATE.HEX.ON_SURFACE,
            });
        });

        // ── NAVIGATION ────────────────────────────────────────────────────
        createButton(this, 60, height - 24, '\u2190 Home', () => {
            window.location.hash = '#landing';
            transitionTo(this, 'LandingScene');
        }, 100, 28);

        createButton(this, width - 80, height - 24, 'Dashboard \u2192', () => {
            window.location.hash = '#hub';
            transitionTo(this, 'HubScene');
        }, 120, 28);

        this.fpsOverlay = new FPSOverlay(this);
        ml.record('BrandScene', 'navigate', 'brand');
    }

    update(): void {
        this.fpsOverlay.update(this);
    }
}
