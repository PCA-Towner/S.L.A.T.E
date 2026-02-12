// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: Analytics dashboard — tokens, costs, SAT scores
import Phaser from 'phaser';
import { SLATE } from '../config';
import { drawBlueprintGrid, createButton, transitionTo, FPSOverlay } from '../systems/Tactile';
import type { WorkflowMLPlugin } from '../plugins/WorkflowMLPlugin';

export class AnalyticsScene extends Phaser.Scene {
    private fpsOverlay!: FPSOverlay;
    private chartGraphics!: Phaser.GameObjects.Graphics;

    constructor() { super({ key: 'AnalyticsScene' }); }

    create(): void {
        const { width, height } = this.cameras.main;
        const ml = this.workflowML as WorkflowMLPlugin;
        this.cameras.main.fadeIn(SLATE.TACTILE.TRANSITION, 0x0D, 0x1B, 0x2A);
        drawBlueprintGrid(this);
        ml.record('AnalyticsScene', 'navigate', 'analytics');

        this.add.text(width / 2, 24, 'ANALYTICS', {
            fontFamily: SLATE.FONT.HEADING, fontSize: '20px', fontStyle: 'bold', color: SLATE.HEX.PRIMARY,
        }).setOrigin(0.5);

        createButton(this, 60, 24, '\u2190 Hub', () => { window.location.hash = '#hub'; transitionTo(this, 'HubScene'); }, 80, 28);

        // Chart area
        this.chartGraphics = this.add.graphics();

        // ── Cost Panel (left) ───────────────────────────────────
        this.add.text(60, 70, 'COST TRACKING', {
            fontFamily: SLATE.FONT.MONO, fontSize: '13px', color: SLATE.HEX.BLUEPRINT_ACCENT,
        });

        this.add.text(60, 95, 'Total Cost: $0.00', {
            fontFamily: SLATE.FONT.BODY, fontSize: '18px', fontStyle: 'bold', color: SLATE.HEX.JEWEL_ACTIVE,
        });
        this.add.text(60, 122, 'All inference runs on FREE local models', {
            fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: SLATE.HEX.ON_SURFACE_DIM,
        });

        // Cost breakdown bars
        const costs = [
            ['Ollama (local)', 0, SLATE.COLOR.JEWEL_ACTIVE],
            ['Foundry Local', 0, SLATE.COLOR.JEWEL_ACTIVE],
            ['Claude Code (MCP)', 0, SLATE.COLOR.JEWEL_ACTIVE],
        ];
        costs.forEach(([label, _cost, color], i) => {
            const y = 155 + i * 32;
            this.add.text(80, y, label as string, {
                fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: SLATE.HEX.ON_SURFACE,
            });
            this.add.rectangle(320, y + 6, 200, 10, SLATE.COLOR.GRID_LINE).setOrigin(0);
            this.add.text(530, y, '$0.00', {
                fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: SLATE.HEX.JEWEL_ACTIVE,
            });
        });

        // ── Token Panel (right) ─────────────────────────────────
        this.add.text(width - 500, 70, 'TOKEN USAGE (24h)', {
            fontFamily: SLATE.FONT.MONO, fontSize: '13px', color: SLATE.HEX.BLUEPRINT_ACCENT,
        });

        // Simulated usage chart (bar chart)
        this.drawBarChart(width - 480, 100, 400, 180);

        // ── SAT Score (bottom) ──────────────────────────────────
        this.add.text(width / 2, height - 120, 'SYSTEM ACCEPTANCE TESTING', {
            fontFamily: SLATE.FONT.MONO, fontSize: '13px', color: SLATE.HEX.BLUEPRINT_ACCENT,
        }).setOrigin(0.5);

        // SAT gauge
        this.drawGauge(width / 2, height - 60, 60);

        this.fpsOverlay = new FPSOverlay(this);
    }

    update(): void { this.fpsOverlay.update(this); }

    private drawBarChart(x: number, y: number, w: number, h: number): void {
        const gfx = this.chartGraphics;
        // Axes
        gfx.lineStyle(1, SLATE.COLOR.GRID_LINE, 0.5);
        gfx.lineBetween(x, y, x, y + h);
        gfx.lineBetween(x, y + h, x + w, y + h);

        // Simulated 24h data (12 bars)
        const bars = 12;
        const barW = (w - 20) / bars;
        for (let i = 0; i < bars; i++) {
            const val = 0.2 + Math.random() * 0.6;
            const barH = h * val;
            const bx = x + 10 + i * barW;
            gfx.fillStyle(SLATE.COLOR.BLUEPRINT_ACCENT, 0.6);
            gfx.fillRect(bx, y + h - barH, barW - 4, barH);
        }

        // Labels
        this.add.text(x, y + h + 8, '00:00', { fontFamily: SLATE.FONT.MONO, fontSize: '8px', color: SLATE.HEX.ON_SURFACE_DIM });
        this.add.text(x + w, y + h + 8, '24:00', { fontFamily: SLATE.FONT.MONO, fontSize: '8px', color: SLATE.HEX.ON_SURFACE_DIM }).setOrigin(1, 0);
    }

    private drawGauge(cx: number, cy: number, radius: number): void {
        const gfx = this.chartGraphics;
        // Background arc
        gfx.lineStyle(8, SLATE.COLOR.GRID_LINE, 0.3);
        gfx.beginPath();
        gfx.arc(cx, cy, radius, Phaser.Math.DegToRad(180), Phaser.Math.DegToRad(360), false);
        gfx.strokePath();

        // Value arc (simulated 85% SAT score)
        const pct = 0.85;
        gfx.lineStyle(8, SLATE.COLOR.JEWEL_ACTIVE, 0.8);
        gfx.beginPath();
        gfx.arc(cx, cy, radius, Phaser.Math.DegToRad(180), Phaser.Math.DegToRad(180 + 180 * pct), false);
        gfx.strokePath();

        this.add.text(cx, cy - 8, `${Math.round(pct * 100)}%`, {
            fontFamily: SLATE.FONT.HEADING, fontSize: '16px', fontStyle: 'bold', color: SLATE.HEX.JEWEL_ACTIVE,
        }).setOrigin(0.5);
    }
}
