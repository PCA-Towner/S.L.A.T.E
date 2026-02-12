// Created: 2026-02-11 | Author: Claude Opus 4.6 | Change: Learn/Getting Started scene — replaces learn/ directory
// Interactive learning hub with tutorials rendered in Phaser

import Phaser from 'phaser';
import { SLATE } from '../config';
import { drawBlueprintGrid, makeTactile, createButton, transitionTo, FPSOverlay } from '../systems/Tactile';
import type { WorkflowMLPlugin } from '../plugins/WorkflowMLPlugin';

interface LearnCard {
    title: string;
    desc: string;
    icon: string;
    color: number;
    url?: string;
}

export class LearnScene extends Phaser.Scene {
    private fpsOverlay!: FPSOverlay;

    constructor() {
        super({ key: 'LearnScene' });
    }

    create(): void {
        const { width, height } = this.cameras.main;
        const cx = width / 2;
        const ml = this.workflowML as WorkflowMLPlugin;

        this.cameras.main.fadeIn(SLATE.TACTILE.TRANSITION, 0x0D, 0x1B, 0x2A);
        drawBlueprintGrid(this);

        // Title
        this.add.text(cx, 32, 'Learn S.L.A.T.E.', {
            fontFamily: SLATE.FONT.HEADING,
            fontSize: '28px',
            fontStyle: 'bold',
            color: SLATE.HEX.ON_SURFACE,
        }).setOrigin(0.5);

        this.add.text(cx, 58, 'Getting started, AI fundamentals, and system mastery', {
            fontFamily: SLATE.FONT.BODY,
            fontSize: '12px',
            color: SLATE.HEX.ON_SURFACE_DIM,
        }).setOrigin(0.5);

        // ── GETTING STARTED (Quick start) ─────────────────────────────────
        this.add.text(32, 90, 'QUICK START', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '11px',
            fontStyle: 'bold',
            color: SLATE.HEX.PRIMARY,
        });

        const steps = [
            { num: '1', text: 'Clone the repository', cmd: 'git clone https://github.com/SynchronizedLivingArchitecture/S.L.A.T.E.git' },
            { num: '2', text: 'Run the installer', cmd: 'python install_slate.py' },
            { num: '3', text: 'Start the system', cmd: 'python slate/slate_orchestrator.py start' },
            { num: '4', text: 'Open the dashboard', cmd: 'http://localhost:8080' },
        ];

        steps.forEach((step, i) => {
            const sy = 116 + i * 46;
            // Step number circle
            this.add.circle(54, sy + 12, 14, SLATE.COLOR.PRIMARY, 0.2)
                .setStrokeStyle(1.5, SLATE.COLOR.PRIMARY, 0.6);
            this.add.text(54, sy + 12, step.num, {
                fontFamily: SLATE.FONT.HEADING,
                fontSize: '14px',
                fontStyle: 'bold',
                color: SLATE.HEX.PRIMARY,
            }).setOrigin(0.5);

            // Description
            this.add.text(80, sy + 4, step.text, {
                fontFamily: SLATE.FONT.HEADING,
                fontSize: '13px',
                color: SLATE.HEX.ON_SURFACE,
            });

            // Command
            const cmdBg = this.add.rectangle(80 + 260, sy + 14, 520, 22, SLATE.COLOR.SURFACE, 0.6)
                .setStrokeStyle(1, SLATE.COLOR.GRID_LINE, 0.4).setOrigin(0, 0.5);
            this.add.text(88 + 260, sy + 14, `$ ${step.cmd}`, {
                fontFamily: SLATE.FONT.MONO,
                fontSize: '10px',
                color: SLATE.HEX.BLUEPRINT_ACCENT,
            }).setOrigin(0, 0.5);
        });

        // Connector lines between steps
        const stepGfx = this.add.graphics();
        stepGfx.lineStyle(1, SLATE.COLOR.PRIMARY, 0.2);
        for (let i = 0; i < steps.length - 1; i++) {
            const y1 = 116 + i * 46 + 26;
            const y2 = 116 + (i + 1) * 46;
            stepGfx.lineBetween(54, y1, 54, y2);
        }

        // ── LEARNING CARDS ────────────────────────────────────────────────
        this.add.text(32, 310, 'TOPICS', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '11px',
            fontStyle: 'bold',
            color: SLATE.HEX.PRIMARY,
        });

        const cards: LearnCard[] = [
            {
                title: 'AI Fundamentals',
                desc: 'LLMs, prompting, local inference, model routing',
                icon: '\u269B',
                color: SLATE.COLOR.BLUEPRINT_ACCENT,
            },
            {
                title: 'Security & Ethics',
                desc: 'ActionGuard, PII scanning, SDK validation',
                icon: '\u26A0',
                color: SLATE.COLOR.JEWEL_ERROR,
            },
            {
                title: 'Safe Prompting',
                desc: 'Prompt injection defense, input sanitization',
                icon: '\u2726',
                color: SLATE.COLOR.JEWEL_PENDING,
            },
            {
                title: 'SLATE Architecture',
                desc: 'Specs, tech tree, workflow system, K8s deploy',
                icon: '\u2B22',
                color: SLATE.COLOR.PRIMARY,
            },
            {
                title: 'GPU Optimization',
                desc: 'Dual GPU load balancing, CUDA, model placement',
                icon: '\u2699',
                color: SLATE.COLOR.JEWEL_ACTIVE,
            },
            {
                title: 'ML Workflows',
                desc: 'Pattern learning, prediction, automation',
                icon: '\u2261',
                color: SLATE.COLOR.PRIMARY_LIGHT,
            },
        ];

        const cardW = 190;
        const cardH = 90;
        const cols = 3;
        const cardGap = 16;
        const startX = (width - (cols * cardW + (cols - 1) * cardGap)) / 2;
        const startY = 336;

        cards.forEach((card, i) => {
            const col = i % cols;
            const row = Math.floor(i / cols);
            const cardX = startX + col * (cardW + cardGap) + cardW / 2;
            const cardY = startY + row * (cardH + cardGap) + cardH / 2;

            const bg = this.add.rectangle(cardX, cardY, cardW, cardH, SLATE.COLOR.SURFACE_ELEVATED, 0.85)
                .setStrokeStyle(1, card.color, 0.5);
            makeTactile(this, bg);

            this.add.text(cardX - cardW / 2 + 12, cardY - cardH / 2 + 12, card.icon, {
                fontFamily: SLATE.FONT.BODY,
                fontSize: '18px',
                color: '#' + card.color.toString(16).padStart(6, '0'),
            });

            this.add.text(cardX - cardW / 2 + 36, cardY - cardH / 2 + 14, card.title, {
                fontFamily: SLATE.FONT.HEADING,
                fontSize: '12px',
                fontStyle: 'bold',
                color: SLATE.HEX.ON_SURFACE,
            });

            this.add.text(cardX - cardW / 2 + 12, cardY + 6, card.desc, {
                fontFamily: SLATE.FONT.MONO,
                fontSize: '9px',
                color: SLATE.HEX.ON_SURFACE_DIM,
                wordWrap: { width: cardW - 24 },
            });
        });

        // ── EXTERNAL LINKS ────────────────────────────────────────────────
        this.add.text(32, 560, 'RESOURCES', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '11px',
            fontStyle: 'bold',
            color: SLATE.HEX.PRIMARY,
        });

        const links = [
            { text: 'GitHub Repository', icon: '\u2699' },
            { text: 'Wiki Documentation', icon: '\u2261' },
            { text: 'Discord Community', icon: '\u2726' },
            { text: 'GitHub Discussions', icon: '\u269B' },
        ];

        links.forEach((link, i) => {
            const lx = 32 + i * (width - 64) / links.length;
            this.add.text(lx, 584, `${link.icon} ${link.text}`, {
                fontFamily: SLATE.FONT.MONO,
                fontSize: '10px',
                color: SLATE.HEX.BLUEPRINT_ACCENT,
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
        ml.record('LearnScene', 'navigate', 'learn');
    }

    update(): void {
        this.fpsOverlay.update(this);
    }
}
