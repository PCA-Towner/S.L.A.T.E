// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: Model status + inference testing scene
import Phaser from 'phaser';
import { SLATE, statusHex } from '../config';
import { drawBlueprintGrid, createButton, transitionTo, FPSOverlay } from '../systems/Tactile';
import type { WorkflowMLPlugin } from '../plugins/WorkflowMLPlugin';

export class InferenceScene extends Phaser.Scene {
    private fpsOverlay!: FPSOverlay;

    constructor() { super({ key: 'InferenceScene' }); }

    create(): void {
        const { width, height } = this.cameras.main;
        const ml = this.workflowML as WorkflowMLPlugin;
        this.cameras.main.fadeIn(SLATE.TACTILE.TRANSITION, 0x0D, 0x1B, 0x2A);
        drawBlueprintGrid(this);
        ml.record('InferenceScene', 'navigate', 'inference');

        this.add.text(width / 2, 24, 'INFERENCE', {
            fontFamily: SLATE.FONT.HEADING, fontSize: '20px', fontStyle: 'bold', color: SLATE.HEX.PRIMARY,
        }).setOrigin(0.5);

        createButton(this, 60, 24, '\u2190 Hub', () => { window.location.hash = '#hub'; transitionTo(this, 'HubScene'); }, 80, 28);

        // Ollama status panel
        this.add.text(60, 70, 'OLLAMA MODELS', {
            fontFamily: SLATE.FONT.MONO, fontSize: '13px', color: SLATE.HEX.BLUEPRINT_ACCENT,
        });

        // Model list (populated from status data)
        const status = ml.status;
        const modelCount = status?.models ?? 0;
        this.add.text(60, 95, `${modelCount} models loaded`, {
            fontFamily: SLATE.FONT.MONO, fontSize: '11px', color: SLATE.HEX.ON_SURFACE_DIM,
        });

        // Model routing table
        const routes = [
            ['code_generation', 'slate-coder', 'GPU 0'],
            ['code_review', 'slate-coder', 'GPU 0'],
            ['summarization', 'slate-fast', 'GPU 1'],
            ['classification', 'slate-fast', 'GPU 1'],
            ['planning', 'slate-planner', 'GPU 0/1'],
            ['embedding', 'nomic-embed', 'GPU 1'],
        ];

        this.add.text(60, 130, 'ROUTING TABLE', {
            fontFamily: SLATE.FONT.MONO, fontSize: '13px', color: SLATE.HEX.BLUEPRINT_ACCENT,
        });

        routes.forEach(([task, model, gpu], i) => {
            const y = 158 + i * 24;
            this.add.text(80, y, task, { fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: SLATE.HEX.ON_SURFACE });
            this.add.text(300, y, `\u2192 ${model}`, { fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: SLATE.HEX.PRIMARY_LIGHT });
            this.add.text(500, y, gpu, { fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: SLATE.HEX.ON_SURFACE_DIM });
        });

        // Benchmark panel (right side)
        this.add.text(width - 400, 70, 'BENCHMARKS', {
            fontFamily: SLATE.FONT.MONO, fontSize: '13px', color: SLATE.HEX.BLUEPRINT_ACCENT,
        });

        createButton(this, width - 320, 110, 'Run Benchmark', async () => {
            if (ml.online) {
                await ml.executeAction('benchmark');
                ml.record('InferenceScene', 'execute', 'benchmark');
            }
        }, 140, 30);

        // Provider status
        this.add.text(width - 400, 160, 'PROVIDERS', {
            fontFamily: SLATE.FONT.MONO, fontSize: '13px', color: SLATE.HEX.BLUEPRINT_ACCENT,
        });

        const providers = [
            ['Ollama', 'localhost:11434', ml.online],
            ['Foundry Local', 'localhost:5272', false],
            ['Claude Code', 'MCP bridge', true],
        ];

        providers.forEach(([name, endpoint, active], i) => {
            const y = 188 + i * 28;
            const color = active ? SLATE.COLOR.JEWEL_ACTIVE : SLATE.COLOR.JEWEL_INACTIVE;
            this.add.circle(width - 390, y + 6, 4, color);
            this.add.text(width - 378, y, `${name}`, {
                fontFamily: SLATE.FONT.BODY, fontSize: '11px', color: SLATE.HEX.ON_SURFACE,
            });
            this.add.text(width - 378, y + 14, `${endpoint}`, {
                fontFamily: SLATE.FONT.MONO, fontSize: '9px', color: SLATE.HEX.ON_SURFACE_DIM,
            });
        });

        this.fpsOverlay = new FPSOverlay(this);
    }

    update(): void { this.fpsOverlay.update(this); }
}
