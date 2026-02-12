// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: Control panel — orchestrator, K8s, Docker, Discord
import Phaser from 'phaser';
import { SLATE, statusColor, statusHex } from '../config';
import { drawBlueprintGrid, createButton, transitionTo, FPSOverlay, makeTactile, shakeCamera } from '../systems/Tactile';
import type { WorkflowMLPlugin } from '../plugins/WorkflowMLPlugin';

interface ActionDef {
    id: string;
    label: string;
    icon: string;
    category: string;
}

const ACTIONS: ActionDef[] = [
    { id: 'start-orchestrator', label: 'Start Orchestrator', icon: '\u25B6', category: 'SLATE' },
    { id: 'stop-orchestrator',  label: 'Stop Orchestrator',  icon: '\u25A0', category: 'SLATE' },
    { id: 'warmup-models',     label: 'Warmup Models',      icon: '\u2600', category: 'AI' },
    { id: 'run-benchmarks',    label: 'Run Benchmarks',     icon: '\u23F1', category: 'AI' },
    { id: 'dispatch-ci',       label: 'Dispatch CI',        icon: '\u2699', category: 'GitHub' },
    { id: 'dispatch-nightly',  label: 'Dispatch Nightly',   icon: '\u263E', category: 'GitHub' },
    { id: 'cleanup-tasks',     label: 'Cleanup Tasks',      icon: '\u2672', category: 'Workflow' },
    { id: 'sync-forks',        label: 'Sync Forks',         icon: '\u21C4', category: 'GitHub' },
];

export class ControlPanelScene extends Phaser.Scene {
    private fpsOverlay!: FPSOverlay;
    private logText!: Phaser.GameObjects.Text;
    private logLines: string[] = [];

    constructor() { super({ key: 'ControlPanelScene' }); }

    create(): void {
        const { width, height } = this.cameras.main;
        const ml = this.workflowML as WorkflowMLPlugin;
        this.cameras.main.fadeIn(SLATE.TACTILE.TRANSITION, 0x0D, 0x1B, 0x2A);
        drawBlueprintGrid(this);
        ml.record('ControlPanelScene', 'navigate', 'control');

        this.add.text(width / 2, 24, 'CONTROL PANEL', {
            fontFamily: SLATE.FONT.HEADING, fontSize: '20px', fontStyle: 'bold', color: SLATE.HEX.PRIMARY,
        }).setOrigin(0.5);

        createButton(this, 60, 24, '\u2190 Hub', () => { window.location.hash = '#hub'; transitionTo(this, 'HubScene'); }, 80, 28);

        // ── Action Grid ─────────────────────────────────────────
        const cols = 4;
        const btnW = 200, btnH = 50, gap = 16;
        const startX = (width - cols * (btnW + gap) + gap) / 2 + btnW / 2;
        const startY = 80;

        ACTIONS.forEach((action, i) => {
            const col = i % cols;
            const row = Math.floor(i / cols);
            const x = startX + col * (btnW + gap);
            const y = startY + row * (btnH + gap);

            const bg = this.add.rectangle(x, y, btnW, btnH, SLATE.COLOR.SURFACE_ELEVATED, 0.85)
                .setStrokeStyle(1, SLATE.COLOR.PRIMARY, 0.4);
            const icon = this.add.text(x - btnW / 2 + 16, y, action.icon, {
                fontFamily: SLATE.FONT.BODY, fontSize: '16px', color: SLATE.HEX.PRIMARY_LIGHT,
            }).setOrigin(0, 0.5);
            const label = this.add.text(x - btnW / 2 + 40, y - 8, action.label, {
                fontFamily: SLATE.FONT.BODY, fontSize: '11px', color: SLATE.HEX.ON_SURFACE,
            });
            const cat = this.add.text(x - btnW / 2 + 40, y + 8, action.category, {
                fontFamily: SLATE.FONT.MONO, fontSize: '9px', color: SLATE.HEX.ON_SURFACE_DIM,
            });

            bg.setInteractive({ useHandCursor: true });
            makeTactile(this, bg);
            bg.on('pointerdown', () => this.executeAction(action));
        });

        // ── Service Status (bottom left) ────────────────────────
        this.add.text(60, height - 240, 'SERVICES', {
            fontFamily: SLATE.FONT.MONO, fontSize: '13px', color: SLATE.HEX.BLUEPRINT_ACCENT,
        });

        const services = ml.services;
        services.slice(0, 6).forEach((svc, i) => {
            const y = height - 210 + i * 24;
            this.add.circle(72, y + 6, 4, statusColor(svc.status));
            this.add.text(84, y, svc.name, {
                fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: SLATE.HEX.ON_SURFACE,
            });
            this.add.text(260, y, svc.status, {
                fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: statusHex(svc.status),
            });
            if (svc.port) {
                this.add.text(360, y, `:${svc.port}`, {
                    fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: SLATE.HEX.ON_SURFACE_DIM,
                });
            }
        });

        // ── Action Log (bottom right) ───────────────────────────
        this.add.text(width - 480, height - 240, 'ACTION LOG', {
            fontFamily: SLATE.FONT.MONO, fontSize: '13px', color: SLATE.HEX.BLUEPRINT_ACCENT,
        });
        this.logText = this.add.text(width - 480, height - 210, '', {
            fontFamily: SLATE.FONT.MONO, fontSize: '9px', color: SLATE.HEX.ON_SURFACE_DIM,
            lineSpacing: 4, wordWrap: { width: 440 },
        });

        this.fpsOverlay = new FPSOverlay(this);
    }

    update(): void { this.fpsOverlay.update(this); }

    private async executeAction(action: ActionDef): Promise<void> {
        const ml = this.workflowML as WorkflowMLPlugin;
        this.appendLog(`Executing: ${action.label}...`);

        const ok = await ml.executeAction(action.id);
        if (ok) {
            this.appendLog(`\u2713 ${action.label} completed`);
        } else {
            this.appendLog(`\u2717 ${action.label} failed`);
            shakeCamera(this);
        }
    }

    private appendLog(line: string): void {
        const ts = new Date().toLocaleTimeString();
        this.logLines.push(`[${ts}] ${line}`);
        if (this.logLines.length > 8) this.logLines.shift();
        this.logText.setText(this.logLines.join('\n'));
    }
}
