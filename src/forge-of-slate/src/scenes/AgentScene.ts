// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: Agent roster + GPU allocation scene
import Phaser from 'phaser';
import { SLATE, statusColor, statusHex } from '../config';
import { drawBlueprintGrid, createButton, transitionTo, FPSOverlay, pulseJewel } from '../systems/Tactile';
import type { WorkflowMLPlugin } from '../plugins/WorkflowMLPlugin';

export class AgentScene extends Phaser.Scene {
    private fpsOverlay!: FPSOverlay;

    constructor() { super({ key: 'AgentScene' }); }

    create(): void {
        const { width, height } = this.cameras.main;
        const ml = this.workflowML as WorkflowMLPlugin;
        this.cameras.main.fadeIn(SLATE.TACTILE.TRANSITION, 0x0D, 0x1B, 0x2A);
        drawBlueprintGrid(this);
        ml.record('AgentScene', 'navigate', 'agents');

        this.add.text(width / 2, 24, 'AGENTS', {
            fontFamily: SLATE.FONT.HEADING, fontSize: '20px', fontStyle: 'bold', color: SLATE.HEX.PRIMARY,
        }).setOrigin(0.5);

        createButton(this, 60, 24, '\u2190 Hub', () => { window.location.hash = '#hub'; transitionTo(this, 'HubScene'); }, 80, 28);
        this.fpsOverlay = new FPSOverlay(this);

        this.renderAgents();
        this.renderGPUs();
        this.game.events.on('slate:update', () => { this.scene.restart(); });
    }

    update(): void { this.fpsOverlay.update(this); }

    private renderAgents(): void {
        const ml = this.workflowML as WorkflowMLPlugin;
        const agents = ml.agents;
        const cols = 3;
        const cardW = 340, cardH = 90, gap = 20;
        const startX = (SLATE.CANVAS_WIDTH - cols * (cardW + gap) + gap) / 2 + cardW / 2;
        const startY = 80;

        agents.forEach((agent, i) => {
            const col = i % cols;
            const row = Math.floor(i / cols);
            const x = startX + col * (cardW + gap);
            const y = startY + row * (cardH + gap);

            const bg = this.add.rectangle(x, y, cardW, cardH, SLATE.COLOR.SURFACE_ELEVATED, 0.85)
                .setStrokeStyle(1, statusColor(agent.status), 0.4);

            const jewel = this.add.circle(x - cardW / 2 + 16, y - cardH / 2 + 16, 6, statusColor(agent.status));
            pulseJewel(this, jewel, statusColor(agent.status));

            this.add.text(x - cardW / 2 + 32, y - 20, agent.name, {
                fontFamily: SLATE.FONT.BODY, fontSize: '14px', fontStyle: 'bold', color: SLATE.HEX.ON_SURFACE,
            });
            this.add.text(x - cardW / 2 + 32, y + 2, `Role: ${agent.role} | GPU: ${agent.gpu ? 'Yes' : 'No'}`, {
                fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: SLATE.HEX.ON_SURFACE_DIM,
            });
            this.add.text(x - cardW / 2 + 32, y + 18, agent.status.toUpperCase(), {
                fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: statusHex(agent.status),
            });
        });

        if (agents.length === 0) {
            this.add.text(SLATE.CANVAS_WIDTH / 2, 160, 'No agents registered', {
                fontFamily: SLATE.FONT.MONO, fontSize: '14px', color: SLATE.HEX.ON_SURFACE_DIM,
            }).setOrigin(0.5);
        }
    }

    private renderGPUs(): void {
        const ml = this.workflowML as WorkflowMLPlugin;
        const gpus = ml.gpus;
        const startY = SLATE.CANVAS_HEIGHT - 140;

        this.add.text(SLATE.CANVAS_WIDTH / 2, startY - 20, 'GPU STATUS', {
            fontFamily: SLATE.FONT.MONO, fontSize: '12px', color: SLATE.HEX.BLUEPRINT_ACCENT,
        }).setOrigin(0.5);

        gpus.forEach((gpu, i) => {
            const x = SLATE.CANVAS_WIDTH / 2 - 200 + i * 400;
            const y = startY + 20;
            const barW = 300, barH = 16;

            this.add.text(x - barW / 2, y - 16, `GPU ${gpu.index}: ${gpu.name}`, {
                fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: SLATE.HEX.ON_SURFACE_DIM,
            });

            // Memory bar
            this.add.rectangle(x, y, barW, barH, SLATE.COLOR.GRID_LINE).setOrigin(0.5);
            const fill = gpu.memory_total > 0 ? gpu.memory_used / gpu.memory_total : 0;
            const fillColor = fill > 0.9 ? SLATE.COLOR.JEWEL_ERROR : fill > 0.7 ? SLATE.COLOR.JEWEL_PENDING : SLATE.COLOR.JEWEL_ACTIVE;
            this.add.rectangle(x - barW / 2 + (barW * fill) / 2, y, barW * fill, barH - 2, fillColor, 0.7).setOrigin(0.5);

            this.add.text(x, y, `${Math.round(gpu.memory_used / 1024)}/${Math.round(gpu.memory_total / 1024)}GB | ${gpu.utilization}% | ${gpu.temperature}\u00B0C`, {
                fontFamily: SLATE.FONT.MONO, fontSize: '9px', color: SLATE.HEX.ON_SURFACE,
            }).setOrigin(0.5);
        });
    }
}
