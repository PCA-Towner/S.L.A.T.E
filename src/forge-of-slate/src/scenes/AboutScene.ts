// Created: 2026-02-11 | Author: Claude Opus 4.6 | Change: About/Architecture scene — replaces how-it-works.html + architecture.html
// Shows how SLATE works: agent roles, architecture overview, local AI pipeline

import Phaser from 'phaser';
import { SLATE } from '../config';
import { drawBlueprintGrid, makeTactile, createButton, transitionTo, FPSOverlay } from '../systems/Tactile';
import type { WorkflowMLPlugin } from '../plugins/WorkflowMLPlugin';

interface ArchBlock {
    label: string;
    icon: string;
    desc: string;
    x: number;
    y: number;
    w: number;
    h: number;
    color: number;
}

export class AboutScene extends Phaser.Scene {
    private fpsOverlay!: FPSOverlay;
    private flowOffset = 0;

    constructor() {
        super({ key: 'AboutScene' });
    }

    create(): void {
        const { width, height } = this.cameras.main;
        const cx = width / 2;
        const ml = this.workflowML as WorkflowMLPlugin;

        this.cameras.main.fadeIn(SLATE.TACTILE.TRANSITION, 0x0D, 0x1B, 0x2A);
        drawBlueprintGrid(this);

        // Title
        this.add.text(cx, 32, 'How S.L.A.T.E. Works', {
            fontFamily: SLATE.FONT.HEADING,
            fontSize: '28px',
            fontStyle: 'bold',
            color: SLATE.HEX.ON_SURFACE,
        }).setOrigin(0.5);

        this.add.text(cx, 60, 'A living architecture that evolves with your development workflow', {
            fontFamily: SLATE.FONT.BODY,
            fontSize: '12px',
            color: SLATE.HEX.ON_SURFACE_DIM,
        }).setOrigin(0.5);

        // ── ARCHITECTURE DIAGRAM ──────────────────────────────────────────
        const blocks: ArchBlock[] = [
            // Top tier — Coding Agents
            { label: 'Claude Code', icon: '\u2726', desc: 'Anthropic Opus 4.6', x: cx - 240, y: 120, w: 140, h: 56, color: SLATE.COLOR.PRIMARY },
            { label: 'Copilot', icon: '\u2699', desc: 'GitHub / Microsoft', x: cx - 70, y: 120, w: 140, h: 56, color: SLATE.COLOR.BLUEPRINT_ACCENT },
            { label: 'Antigravity', icon: '\u269B', desc: 'Google Gemini', x: cx + 100, y: 120, w: 140, h: 56, color: SLATE.COLOR.JEWEL_PENDING },

            // Middle — SLATE Core
            { label: 'SLATE Core', icon: '\u2B22', desc: 'Orchestration Engine', x: cx - 100, y: 230, w: 200, h: 60, color: SLATE.COLOR.PRIMARY },

            // Bottom tier — Local AI
            { label: 'Ollama', icon: '\u269B', desc: 'mistral-nemo (GPU 0)', x: cx - 280, y: 340, w: 130, h: 52, color: SLATE.COLOR.JEWEL_ACTIVE },
            { label: 'Foundry', icon: '\u2699', desc: 'ONNX optimized', x: cx - 120, y: 340, w: 130, h: 52, color: SLATE.COLOR.BLUEPRINT_ACCENT },
            { label: 'ChromaDB', icon: '\u2261', desc: 'RAG vector store', x: cx + 40, y: 340, w: 130, h: 52, color: SLATE.COLOR.JEWEL_PENDING },
            { label: 'ML Pipeline', icon: '\u2726', desc: 'Workflow learning', x: cx + 200, y: 340, w: 130, h: 52, color: SLATE.COLOR.PRIMARY },

            // Output tier
            { label: 'Dashboard', icon: '\u2630', desc: 'Phaser 3 (this!)', x: cx - 180, y: 440, w: 140, h: 48, color: SLATE.COLOR.PRIMARY_LIGHT },
            { label: 'GitHub', icon: '\u2699', desc: 'Actions + Boards', x: cx - 20, y: 440, w: 140, h: 48, color: SLATE.COLOR.BLUEPRINT_ACCENT },
            { label: 'Discord', icon: '\u2726', desc: 'Bot + Activity', x: cx + 140, y: 440, w: 140, h: 48, color: SLATE.COLOR.JEWEL_PENDING },
        ];

        // Draw connection lines first (behind blocks)
        const connGfx = this.add.graphics();
        connGfx.lineStyle(1.5, SLATE.COLOR.CONNECTION, 0.3);

        // Agents → SLATE Core
        for (let i = 0; i < 3; i++) {
            const b = blocks[i];
            connGfx.lineBetween(b.x + b.w / 2, b.y + b.h, blocks[3].x + blocks[3].w / 2, blocks[3].y);
        }
        // SLATE Core → Local AI
        for (let i = 4; i < 8; i++) {
            const b = blocks[i];
            connGfx.lineBetween(blocks[3].x + blocks[3].w / 2, blocks[3].y + blocks[3].h, b.x + b.w / 2, b.y);
        }
        // Local AI → Output
        for (let i = 4; i < 8; i++) {
            for (let j = 8; j < 11; j++) {
                const b1 = blocks[i];
                const b2 = blocks[j];
                connGfx.lineStyle(0.5, SLATE.COLOR.CONNECTION, 0.12);
                connGfx.lineBetween(b1.x + b1.w / 2, b1.y + b1.h, b2.x + b2.w / 2, b2.y);
            }
        }

        // Draw blocks
        blocks.forEach(block => {
            const bg = this.add.rectangle(block.x + block.w / 2, block.y + block.h / 2, block.w, block.h,
                SLATE.COLOR.SURFACE_ELEVATED, 0.85)
                .setStrokeStyle(1.5, block.color, 0.6);
            makeTactile(this, bg);

            this.add.text(block.x + block.w / 2, block.y + block.h / 2 - 10, `${block.icon}  ${block.label}`, {
                fontFamily: SLATE.FONT.HEADING,
                fontSize: '12px',
                fontStyle: 'bold',
                color: '#' + block.color.toString(16).padStart(6, '0'),
            }).setOrigin(0.5);

            this.add.text(block.x + block.w / 2, block.y + block.h / 2 + 8, block.desc, {
                fontFamily: SLATE.FONT.MONO,
                fontSize: '9px',
                color: SLATE.HEX.ON_SURFACE_DIM,
            }).setOrigin(0.5);
        });

        // Tier labels
        const tierLabels = [
            { text: 'CODING AGENTS', y: 102 },
            { text: 'ORCHESTRATION', y: 216 },
            { text: 'LOCAL AI BACKENDS', y: 326 },
            { text: 'OUTPUT', y: 428 },
        ];
        tierLabels.forEach(t => {
            this.add.text(24, t.y, t.text, {
                fontFamily: SLATE.FONT.MONO,
                fontSize: '9px',
                color: SLATE.HEX.PRIMARY,
                fontStyle: 'bold',
            }).setAlpha(0.4);
        });

        // ── KEY STATS (bottom) ────────────────────────────────────────────
        const stats = [
            { label: 'Specifications', value: '26+' },
            { label: 'Local Models', value: '5+' },
            { label: 'Cloud Cost', value: '$0' },
            { label: 'GPU Support', value: 'Dual RTX' },
        ];
        const statY = 520;
        const statSpacing = width / (stats.length + 1);
        stats.forEach((s, i) => {
            const sx = statSpacing * (i + 1);
            this.add.text(sx, statY, s.value, {
                fontFamily: SLATE.FONT.HEADING,
                fontSize: '22px',
                fontStyle: 'bold',
                color: SLATE.HEX.PRIMARY,
            }).setOrigin(0.5);
            this.add.text(sx, statY + 24, s.label, {
                fontFamily: SLATE.FONT.MONO,
                fontSize: '10px',
                color: SLATE.HEX.ON_SURFACE_DIM,
            }).setOrigin(0.5);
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
        ml.record('AboutScene', 'navigate', 'about');
    }

    update(): void {
        this.fpsOverlay.update(this);
    }
}
