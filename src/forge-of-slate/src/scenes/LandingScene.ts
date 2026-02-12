// Created: 2026-02-11 | Author: Claude Opus 4.6 | Change: Public landing scene — replaces static index.html
// The ENTIRE GitHub Pages site is now this Phaser app. LandingScene is the front door.

import Phaser from 'phaser';
import { SLATE } from '../config';
import { drawBlueprintGrid, makeTactile, transitionTo, createButton, FPSOverlay } from '../systems/Tactile';
import type { WorkflowMLPlugin } from '../plugins/WorkflowMLPlugin';

export class LandingScene extends Phaser.Scene {
    private gearAngle = 0;
    private gearGfx!: Phaser.GameObjects.Graphics;
    private fpsOverlay!: FPSOverlay;

    constructor() {
        super({ key: 'LandingScene' });
    }

    create(): void {
        const { width, height } = this.cameras.main;
        const cx = width / 2;
        const ml = this.workflowML as WorkflowMLPlugin;

        this.cameras.main.fadeIn(SLATE.TACTILE.TRANSITION, 0x0D, 0x1B, 0x2A);
        drawBlueprintGrid(this);

        // Animated background gears
        this.gearGfx = this.add.graphics().setAlpha(0.04);

        // ── HERO ──────────────────────────────────────────────────────────
        // Logo ring
        const logoRing = this.add.circle(cx, 120, 40, 0x000000, 0)
            .setStrokeStyle(3, SLATE.COLOR.PRIMARY, 0.8);
        this.add.text(cx, 120, 'S', {
            fontFamily: SLATE.FONT.HEADING,
            fontSize: '36px',
            fontStyle: 'bold',
            color: SLATE.HEX.PRIMARY,
        }).setOrigin(0.5);

        // Title
        this.add.text(cx, 186, 'S.L.A.T.E.', {
            fontFamily: SLATE.FONT.HEADING,
            fontSize: '42px',
            fontStyle: 'bold',
            color: SLATE.HEX.ON_SURFACE,
        }).setOrigin(0.5);

        // Subtitle
        this.add.text(cx, 226, 'Synchronized Living Architecture for Transformation & Evolution', {
            fontFamily: SLATE.FONT.BODY,
            fontSize: '13px',
            color: SLATE.HEX.ON_SURFACE_DIM,
        }).setOrigin(0.5);

        // Tagline
        this.add.text(cx, 260, 'AI Agent Orchestration \u2022 Free \u2022 Local \u2022 GPU-Accelerated', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '11px',
            color: SLATE.HEX.BLUEPRINT_ACCENT,
        }).setOrigin(0.5);

        // ── AGENT LOGOS (3 columns) ───────────────────────────────────────
        const agents = [
            { name: 'Claude Code', icon: '\u2726', desc: 'Anthropic', color: SLATE.COLOR.PRIMARY },
            { name: 'GitHub Copilot', icon: '\u2699', desc: 'Microsoft', color: SLATE.COLOR.BLUEPRINT_ACCENT },
            { name: 'Antigravity', icon: '\u269B', desc: 'Google Gemini', color: SLATE.COLOR.JEWEL_PENDING },
        ];

        const agentStartX = cx - 200;
        const agentY = 320;
        agents.forEach((agent, i) => {
            const ax = agentStartX + i * 200;
            const ring = this.add.circle(ax, agentY, 28, SLATE.COLOR.SURFACE_ELEVATED, 0.8)
                .setStrokeStyle(2, agent.color, 0.7);
            this.add.text(ax, agentY, agent.icon, {
                fontFamily: SLATE.FONT.BODY,
                fontSize: '22px',
                color: '#' + agent.color.toString(16).padStart(6, '0'),
            }).setOrigin(0.5);
            this.add.text(ax, agentY + 40, agent.name, {
                fontFamily: SLATE.FONT.HEADING,
                fontSize: '13px',
                fontStyle: 'bold',
                color: SLATE.HEX.ON_SURFACE,
            }).setOrigin(0.5);
            this.add.text(ax, agentY + 56, agent.desc, {
                fontFamily: SLATE.FONT.MONO,
                fontSize: '10px',
                color: SLATE.HEX.ON_SURFACE_DIM,
            }).setOrigin(0.5);
            makeTactile(this, ring);
        });

        // Connection lines between agents
        const lineGfx = this.add.graphics();
        lineGfx.lineStyle(1, SLATE.COLOR.CONNECTION, 0.4);
        lineGfx.lineBetween(agentStartX + 28, agentY, agentStartX + 172, agentY);
        lineGfx.lineBetween(agentStartX + 228, agentY, agentStartX + 372, agentY);

        // "Unified by SLATE" label between
        this.add.text(cx, agentY - 48, '\u2500\u2500\u2500  Unified by SLATE  \u2500\u2500\u2500', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '10px',
            color: SLATE.HEX.PRIMARY,
        }).setOrigin(0.5).setAlpha(0.6);

        // ── FEATURE PILLARS (4 columns) ───────────────────────────────────
        const features = [
            { icon: '\u2699', title: 'Workflow ML', desc: 'Learns your patterns' },
            { icon: '\u269B', title: 'Local Inference', desc: 'Free Ollama + Foundry' },
            { icon: '\u2B22', title: 'Tech Tree', desc: '26+ specifications' },
            { icon: '\u2630', title: 'Full Control', desc: 'Dashboard + CLI + API' },
        ];

        const featY = 430;
        const featSpacing = width / (features.length + 1);
        features.forEach((feat, i) => {
            const fx = featSpacing * (i + 1);
            this.add.text(fx, featY, feat.icon, {
                fontFamily: SLATE.FONT.BODY,
                fontSize: '18px',
                color: SLATE.HEX.PRIMARY,
            }).setOrigin(0.5);
            this.add.text(fx, featY + 24, feat.title, {
                fontFamily: SLATE.FONT.HEADING,
                fontSize: '12px',
                fontStyle: 'bold',
                color: SLATE.HEX.ON_SURFACE,
            }).setOrigin(0.5);
            this.add.text(fx, featY + 40, feat.desc, {
                fontFamily: SLATE.FONT.MONO,
                fontSize: '10px',
                color: SLATE.HEX.ON_SURFACE_DIM,
            }).setOrigin(0.5);
        });

        // ── CTA BUTTONS ───────────────────────────────────────────────────
        const btnY = 530;

        // Primary CTA — Enter Dashboard
        const enterBtn = createButton(this, cx, btnY, '\u25B6  Enter Dashboard', () => {
            ml.record('LandingScene', 'click', 'enter_dashboard');
            window.location.hash = '#hub';
            transitionTo(this, 'HubScene');
        }, 200, 44);

        // Secondary nav
        const navItems = [
            { label: 'About', scene: 'AboutScene', hash: '#about' },
            { label: 'Brand', scene: 'BrandScene', hash: '#brand' },
            { label: 'Learn', scene: 'LearnScene', hash: '#learn' },
        ];
        const navSpacing = 140;
        const navStartX = cx - ((navItems.length - 1) * navSpacing) / 2;
        navItems.forEach((item, i) => {
            const nx = navStartX + i * navSpacing;
            createButton(this, nx, btnY + 56, item.label, () => {
                ml.record('LandingScene', 'click', item.label.toLowerCase());
                window.location.hash = item.hash;
                transitionTo(this, item.scene);
            }, 120, 32);
        });

        // ── FOOTER ────────────────────────────────────────────────────────
        this.add.text(cx, height - 40, 'Built by AI \u2022 Open Source \u2022 Apache 2.0', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '10px',
            color: SLATE.HEX.ON_SURFACE_DIM,
        }).setOrigin(0.5).setAlpha(0.5);

        this.add.text(cx, height - 24, 'github.com/SynchronizedLivingArchitecture/S.L.A.T.E', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '9px',
            color: SLATE.HEX.BLUEPRINT_ACCENT,
        }).setOrigin(0.5).setAlpha(0.4);

        // ── BADGES (bottom-left) ──────────────────────────────────────────
        const badgeY = height - 14;
        this.add.text(8, badgeY, '\u26A0 EXPERIMENTAL', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '9px',
            fontStyle: 'bold',
            color: SLATE.HEX.JEWEL_ERROR,
            backgroundColor: 'rgba(196,112,112,0.12)',
            padding: { x: 6, y: 2 },
        }).setOrigin(0, 0.5).setAlpha(0.7);

        // Online status indicator (top-right)
        const statusText = this.add.text(width - 12, 12, ml.online ? '\u25CF ONLINE' : '\u25CB OFFLINE', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '10px',
            color: ml.online ? SLATE.HEX.JEWEL_ACTIVE : SLATE.HEX.JEWEL_ERROR,
        }).setOrigin(1, 0);

        this.game.events.on('slate:online', () => {
            statusText.setText('\u25CF ONLINE').setColor(SLATE.HEX.JEWEL_ACTIVE);
        });
        this.game.events.on('slate:offline', () => {
            statusText.setText('\u25CB OFFLINE').setColor(SLATE.HEX.JEWEL_ERROR);
        });

        // FPS overlay
        this.fpsOverlay = new FPSOverlay(this);

        // Record visit
        ml.record('LandingScene', 'navigate', 'landing');
    }

    update(): void {
        this.gearAngle += 0.001;
        const gfx = this.gearGfx;
        const { width, height } = this.cameras.main;
        gfx.clear();
        gfx.lineStyle(1, SLATE.COLOR.PRIMARY, 1);
        this.drawGearShape(gfx, width * 0.08, height * 0.15, 90, 14, this.gearAngle);
        this.drawGearShape(gfx, width * 0.92, height * 0.85, 70, 12, -this.gearAngle * 0.8);
        this.drawGearShape(gfx, width * 0.05, height * 0.9, 50, 10, this.gearAngle * 1.2);
        this.drawGearShape(gfx, width * 0.95, height * 0.1, 40, 8, -this.gearAngle * 1.5);
        this.fpsOverlay.update(this);
    }

    private drawGearShape(gfx: Phaser.GameObjects.Graphics, cx: number, cy: number, radius: number, teeth: number, angle: number): void {
        const innerR = radius * 0.75;
        gfx.beginPath();
        for (let i = 0; i <= teeth * 2; i++) {
            const a = angle + (Math.PI * 2 * i) / (teeth * 2);
            const r = i % 2 === 0 ? radius : innerR;
            const x = cx + Math.cos(a) * r;
            const y = cy + Math.sin(a) * r;
            if (i === 0) gfx.moveTo(x, y);
            else gfx.lineTo(x, y);
        }
        gfx.closePath();
        gfx.strokePath();
        gfx.strokeCircle(cx, cy, radius * 0.25);
    }
}
