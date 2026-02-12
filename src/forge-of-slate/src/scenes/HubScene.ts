// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: Main dashboard hub — system health ring + nav nodes
// Spec 028 v2 — HubScene: central dashboard with hexagonal navigation

import Phaser from 'phaser';
import { SLATE, NAV_NODES, statusColor, statusHex } from '../config';
import { drawBlueprintGrid, makeTactile, pulseJewel, transitionTo, createButton, FPSOverlay } from '../systems/Tactile';
import type { WorkflowMLPlugin } from '../plugins/WorkflowMLPlugin';

export class HubScene extends Phaser.Scene {
    private healthRing!: Phaser.GameObjects.Arc;
    private healthText!: Phaser.GameObjects.Text;
    private statusLabel!: Phaser.GameObjects.Text;
    private offlineBadge!: Phaser.GameObjects.Text;
    private navContainers: Phaser.GameObjects.Container[] = [];
    private gearAngle = 0;
    private gearGraphics!: Phaser.GameObjects.Graphics;
    private fpsOverlay!: FPSOverlay;
    private predictionText!: Phaser.GameObjects.Text;

    constructor() {
        super({ key: 'HubScene' });
    }

    create(): void {
        const { width, height } = this.cameras.main;
        const ml = this.workflowML as WorkflowMLPlugin;

        // Fade in
        this.cameras.main.fadeIn(SLATE.TACTILE.TRANSITION, 0x0D, 0x1B, 0x2A);

        // Background
        drawBlueprintGrid(this);

        // Decorative gear (animated)
        this.gearGraphics = this.add.graphics().setAlpha(0.06);

        // ── System Health Ring (center) ──────────────────────────────
        const cx = width / 2;
        const cy = height / 2 - 20;
        const ringRadius = 64;

        // Outer ring
        this.add.circle(cx, cy, ringRadius + 2, 0x000000, 0)
            .setStrokeStyle(2, SLATE.COLOR.PRIMARY, 0.4);

        // Health arc (filled based on status)
        this.healthRing = this.add.circle(cx, cy, ringRadius, 0x000000, 0)
            .setStrokeStyle(4, SLATE.COLOR.JEWEL_ACTIVE, 0.8);

        // Center text
        this.healthText = this.add.text(cx, cy - 8, 'SLATE', {
            fontFamily: SLATE.FONT.HEADING,
            fontSize: '22px',
            fontStyle: 'bold',
            color: SLATE.HEX.PRIMARY,
        }).setOrigin(0.5);

        this.statusLabel = this.add.text(cx, cy + 14, 'Connecting...', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '11px',
            color: SLATE.HEX.ON_SURFACE_DIM,
        }).setOrigin(0.5);

        // Version
        this.add.text(cx, cy + 32, `v${SLATE.VERSION}`, {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '9px',
            color: SLATE.HEX.ON_SURFACE_DIM,
        }).setOrigin(0.5).setAlpha(0.5);

        // ── Navigation Nodes (hexagonal layout) ─────────────────────
        const navRadius = 180;
        NAV_NODES.forEach((node, i) => {
            const angle = (Math.PI * 2 * i) / NAV_NODES.length - Math.PI / 2;
            const nx = cx + Math.cos(angle) * navRadius;
            const ny = cy + Math.sin(angle) * navRadius;
            this.createNavNode(nx, ny, node.label, node.icon, node.scene, node.key);
        });

        // ── Offline Badge ────────────────────────────────────────────
        this.offlineBadge = this.add.text(width - 12, 12, 'OFFLINE', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '10px',
            color: SLATE.HEX.JEWEL_ERROR,
            backgroundColor: 'rgba(196,112,112,0.15)',
            padding: { x: 8, y: 4 },
        }).setOrigin(1, 0).setVisible(false);

        // ── ML Prediction Bar (bottom) ──────────────────────────────
        this.predictionText = this.add.text(cx, height - 24, '', {
            fontFamily: SLATE.FONT.BODY,
            fontSize: '12px',
            color: SLATE.HEX.BLUEPRINT_ACCENT,
            fontStyle: 'italic',
        }).setOrigin(0.5).setAlpha(0);

        // ── Stat Summary (bottom corners) ───────────────────────────
        this.add.text(12, height - 48, '', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '10px',
            color: SLATE.HEX.ON_SURFACE_DIM,
        }).setName('gpu-summary');

        this.add.text(width - 12, height - 48, '', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '10px',
            color: SLATE.HEX.ON_SURFACE_DIM,
        }).setOrigin(1, 0).setName('task-summary');

        // ── Home link (back to landing) ────────────────────────────
        createButton(this, 50, height - 16, '\u2190 Home', () => {
            window.location.hash = '#landing';
            transitionTo(this, 'LandingScene');
        }, 80, 24);

        // ── FPS Overlay ─────────────────────────────────────────────
        this.fpsOverlay = new FPSOverlay(this);

        // ── Event Listeners ─────────────────────────────────────────
        this.game.events.on('slate:update', () => this.refreshData());
        this.game.events.on('slate:online', () => { this.offlineBadge.setVisible(false); });
        this.game.events.on('slate:offline', () => { this.offlineBadge.setVisible(true); });
        this.game.events.on('slate:prediction', (pred: { suggestion: string }) => {
            if (pred?.suggestion) {
                this.predictionText.setText(pred.suggestion);
                this.tweens.add({ targets: this.predictionText, alpha: 1, duration: 400, hold: 5000, yoyo: true });
            }
        });

        // Initial data refresh
        this.refreshData();

        // Record navigation
        ml.record('HubScene', 'navigate', 'hub');
    }

    update(): void {
        // Spin decorative gear
        this.gearAngle += 0.002;
        this.drawGear();

        // FPS overlay
        this.fpsOverlay.update(this);
    }

    // ── Navigation Node Factory ──────────────────────────────────────

    private createNavNode(x: number, y: number, label: string, icon: string, targetScene: string, key: string): void {
        const nodeRadius = 36;

        // Outer ring
        const ring = this.add.circle(x, y, nodeRadius, SLATE.COLOR.SURFACE_ELEVATED, 0.85)
            .setStrokeStyle(2, SLATE.COLOR.NODE_RING, 0.6);

        // Status jewel (small circle at top-right)
        const jewel = this.add.circle(x + nodeRadius * 0.6, y - nodeRadius * 0.6, 5, SLATE.COLOR.JEWEL_INACTIVE);
        pulseJewel(this, jewel, SLATE.COLOR.JEWEL_INACTIVE);

        // Icon
        this.add.text(x, y - 6, icon, {
            fontFamily: SLATE.FONT.BODY,
            fontSize: '20px',
            color: SLATE.HEX.ON_SURFACE,
        }).setOrigin(0.5);

        // Label
        this.add.text(x, y + 16, label, {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '10px',
            color: SLATE.HEX.ON_SURFACE_DIM,
        }).setOrigin(0.5);

        // Container for tactile
        const container = this.add.container(0, 0, [ring]);
        container.setSize(nodeRadius * 2, nodeRadius * 2);
        container.setPosition(x, y);

        // Make ring interactive
        ring.setInteractive({ useHandCursor: true });
        makeTactile(this, ring);

        ring.on('pointerdown', () => {
            const ml = this.workflowML as WorkflowMLPlugin;
            ml.record('HubScene', 'click', key);
            window.location.hash = `#${key}`;
            transitionTo(this, targetScene);
        });

        // Store jewel reference for status updates
        ring.setData('jewel', jewel);
        ring.setData('key', key);
        this.navContainers.push(container);
    }

    // ── Data Refresh ─────────────────────────────────────────────────

    private refreshData(): void {
        const ml = this.workflowML as WorkflowMLPlugin;

        // Update health ring
        const status = ml.status;
        if (status) {
            const color = statusColor(status.status);
            this.healthRing.setStrokeStyle(4, color, 0.8);
            this.statusLabel.setText(status.status.toUpperCase());
            this.statusLabel.setColor(statusHex(status.status));
        } else {
            this.statusLabel.setText(ml.online ? 'LOADING...' : 'OFFLINE');
            this.offlineBadge.setVisible(!ml.online);
        }

        // GPU summary
        const gpuText = this.children.getByName('gpu-summary') as Phaser.GameObjects.Text;
        if (gpuText && ml.gpus.length > 0) {
            const lines = ml.gpus.map(g => `GPU${g.index}: ${g.utilization}% | ${Math.round(g.memory_used / 1024)}/${Math.round(g.memory_total / 1024)}GB`);
            gpuText.setText(lines.join('\n'));
        }

        // Task summary
        const taskText = this.children.getByName('task-summary') as Phaser.GameObjects.Text;
        if (taskText) {
            const pending = ml.tasks.filter(t => t.status === 'pending').length;
            const active = ml.tasks.filter(t => t.status === 'in_progress').length;
            const done = ml.tasks.filter(t => t.status === 'completed').length;
            taskText.setText(`Tasks: ${pending}P ${active}A ${done}C`);
        }

        // Request prediction
        ml.predict('HubScene');
    }

    // ── Decorative Gear ──────────────────────────────────────────────

    private drawGear(): void {
        const { width, height } = this.cameras.main;
        const gfx = this.gearGraphics;
        gfx.clear();

        // Large background gear
        this.drawGearShape(gfx, width * 0.85, height * 0.2, 80, 12, this.gearAngle);
        this.drawGearShape(gfx, width * 0.15, height * 0.8, 60, 10, -this.gearAngle * 1.3);
        this.drawGearShape(gfx, width * 0.9, height * 0.75, 45, 8, this.gearAngle * 0.7);
    }

    private drawGearShape(gfx: Phaser.GameObjects.Graphics, cx: number, cy: number, radius: number, teeth: number, angle: number): void {
        gfx.lineStyle(1.5, SLATE.COLOR.PRIMARY, 1);
        const innerR = radius * 0.75;
        const outerR = radius;

        gfx.beginPath();
        for (let i = 0; i <= teeth * 2; i++) {
            const a = angle + (Math.PI * 2 * i) / (teeth * 2);
            const r = i % 2 === 0 ? outerR : innerR;
            const x = cx + Math.cos(a) * r;
            const y = cy + Math.sin(a) * r;
            if (i === 0) gfx.moveTo(x, y);
            else gfx.lineTo(x, y);
        }
        gfx.closePath();
        gfx.strokePath();

        // Center hole
        gfx.strokeCircle(cx, cy, radius * 0.25);
    }
}
