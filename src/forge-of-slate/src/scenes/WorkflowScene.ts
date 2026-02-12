// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: Workflow task queue dashboard scene
import Phaser from 'phaser';
import { SLATE, statusColor, statusHex } from '../config';
import { drawBlueprintGrid, createButton, transitionTo, FPSOverlay, shakeCamera } from '../systems/Tactile';
import type { WorkflowMLPlugin } from '../plugins/WorkflowMLPlugin';
import type { WorkflowTask } from '../types';

const COL_X = { pending: 160, in_progress: 480, completed: 800, failed: 1100 };
const COL_LABELS = ['PENDING', 'IN PROGRESS', 'COMPLETED', 'FAILED'] as const;
const COL_KEYS = ['pending', 'in_progress', 'completed', 'failed'] as const;

export class WorkflowScene extends Phaser.Scene {
    private taskCards: Phaser.GameObjects.Container[] = [];
    private fpsOverlay!: FPSOverlay;

    constructor() { super({ key: 'WorkflowScene' }); }

    create(): void {
        const { width, height } = this.cameras.main;
        const ml = this.workflowML as WorkflowMLPlugin;
        this.cameras.main.fadeIn(SLATE.TACTILE.TRANSITION, 0x0D, 0x1B, 0x2A);
        drawBlueprintGrid(this);
        ml.record('WorkflowScene', 'navigate', 'workflow');

        // Header
        this.add.text(width / 2, 24, 'WORKFLOW', {
            fontFamily: SLATE.FONT.HEADING, fontSize: '20px', fontStyle: 'bold', color: SLATE.HEX.PRIMARY,
        }).setOrigin(0.5);

        // Column headers
        COL_KEYS.forEach((key, i) => {
            const x = Object.values(COL_X)[i];
            this.add.text(x, 60, COL_LABELS[i], {
                fontFamily: SLATE.FONT.MONO, fontSize: '11px', color: statusHex(key),
            }).setOrigin(0.5);
            // Column separator
            if (i > 0) {
                const sepX = (Object.values(COL_X)[i - 1] + x) / 2;
                this.add.rectangle(sepX, height / 2, 1, height - 100, SLATE.COLOR.GRID_LINE, 0.3);
            }
        });

        // Action buttons
        createButton(this, 160, height - 40, 'New Task', () => this.promptNewTask(), 120, 30);
        createButton(this, 320, height - 40, 'Dispatch CI', () => this.dispatchWorkflow('ci.yml'), 120, 30);
        createButton(this, 480, height - 40, 'Refresh', () => this.renderTasks(), 100, 30);

        // Back button
        createButton(this, 60, 24, '\u2190 Hub', () => { window.location.hash = '#hub'; transitionTo(this, 'HubScene'); }, 80, 28);

        this.fpsOverlay = new FPSOverlay(this);
        this.game.events.on('slate:update', () => this.renderTasks());
        this.renderTasks();
    }

    update(): void { this.fpsOverlay.update(this); }

    private renderTasks(): void {
        // Clear old cards
        this.taskCards.forEach(c => c.destroy());
        this.taskCards = [];

        const ml = this.workflowML as WorkflowMLPlugin;
        const grouped: Record<string, WorkflowTask[]> = { pending: [], in_progress: [], completed: [], failed: [] };
        ml.tasks.forEach(t => {
            if (grouped[t.status]) grouped[t.status].push(t);
        });

        for (const [status, tasks] of Object.entries(grouped)) {
            const x = COL_X[status as keyof typeof COL_X] || COL_X.pending;
            tasks.slice(0, 8).forEach((task, i) => {
                const card = this.createTaskCard(x, 90 + i * 68, task);
                this.taskCards.push(card);
            });
            // Overflow indicator
            if (tasks.length > 8) {
                this.add.text(x, 90 + 8 * 68, `+${tasks.length - 8} more`, {
                    fontFamily: SLATE.FONT.MONO, fontSize: '9px', color: SLATE.HEX.ON_SURFACE_DIM,
                }).setOrigin(0.5);
            }
        }
    }

    private createTaskCard(x: number, y: number, task: WorkflowTask): Phaser.GameObjects.Container {
        const w = 240, h = 58;
        const bg = this.add.rectangle(0, 0, w, h, SLATE.COLOR.SURFACE_ELEVATED, 0.85)
            .setStrokeStyle(1, statusColor(task.status), 0.5);
        const jewel = this.add.circle(-w / 2 + 12, -h / 2 + 12, 4, statusColor(task.status));
        const title = this.add.text(-w / 2 + 24, -10, task.title.slice(0, 30), {
            fontFamily: SLATE.FONT.BODY, fontSize: '11px', color: SLATE.HEX.ON_SURFACE,
            wordWrap: { width: w - 36 },
        });
        const meta = this.add.text(-w / 2 + 24, 12, `${task.agent || 'unassigned'} | ${task.priority || '-'}`, {
            fontFamily: SLATE.FONT.MONO, fontSize: '9px', color: SLATE.HEX.ON_SURFACE_DIM,
        });

        const container = this.add.container(x, y, [bg, jewel, title, meta]);
        container.setSize(w, h);
        bg.setInteractive({ useHandCursor: true });
        return container;
    }

    private promptNewTask(): void {
        // For now, create a placeholder task
        const ml = this.workflowML as WorkflowMLPlugin;
        ml.createTask(`Task-${Date.now().toString(36)}`, 'medium');
    }

    private async dispatchWorkflow(name: string): Promise<void> {
        const ml = this.workflowML as WorkflowMLPlugin;
        const ok = await ml.dispatch(name);
        if (!ok) shakeCamera(this);
    }
}
