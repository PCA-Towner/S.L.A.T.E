// Modified: 2026-02-13T04:00:00Z | Author: COPILOT | Change: Fix lifecycle for NavBar re-entry + nav-switch events + fade transitions
import { Scene, GameObjects } from 'phaser';
import { SLATE_TOKENS, LANDING_CONFIG, DASHBOARD_CONFIG } from '../config';

interface Task {
    id: string;
    title: string;
    status: string;
    agent?: string;
    created_at?: string;
    updated_at?: string;
    priority?: string;
}

const STATUS_COLORS: Record<string, number> = {
    pending: SLATE_TOKENS.JEWEL_PENDING,
    in_progress: SLATE_TOKENS.BLUEPRINT_ACCENT,
    completed: SLATE_TOKENS.JEWEL_ACTIVE,
    failed: SLATE_TOKENS.JEWEL_ERROR,
    stale: SLATE_TOKENS.JEWEL_INACTIVE,
};

const STATUS_ICONS: Record<string, string> = {
    pending: '○',
    in_progress: '◐',
    completed: '●',
    failed: '✕',
    stale: '◌',
};

export class WorkflowScene extends Scene {
    private elapsed = 0;
    private tasks: Task[] = [];
    private taskRows: { bg: GameObjects.Rectangle; texts: GameObjects.Text[]; dot: GameObjects.Arc }[] = [];
    private summaryTexts: Map<string, GameObjects.Text> = new Map();
    private scrollOffset = 0;
    private maxScroll = 0;
    private listMask!: GameObjects.Graphics;
    private listContainer!: GameObjects.Container;
    private pageSize = 12;
    private currentPage = 0;
    private totalPages = 1;
    private pageLabel!: GameObjects.Text;

    constructor() {
        super('WorkflowScene');
    }

    create(): void {
        const { width, height } = this.scale;

        // Reset state for re-entry (NavBar stop/launch cycle)
        this.taskRows = [];
        this.summaryTexts.clear();
        this.currentPage = 0;

        // Fade in for smooth transition
        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 7, 13, 26);

        // ─── Header ────────────────────────────────────────────────────
        this.add.text(30, 20, '← WORKFLOW QUEUE', {
            fontFamily: '"Segoe UI", system-ui, sans-serif',
            fontSize: '18px', fontStyle: 'bold', color: '#B85A3C',
        }).setInteractive({ useHandCursor: true }).on('pointerdown', () => {
            this.game.events.emit('nav-switch', 0);
        });

        // ─── Summary cards ─────────────────────────────────────────────
        const summaryY = 60;
        const statuses = ['pending', 'in_progress', 'completed', 'failed'];
        const labels = ['PENDING', 'IN PROGRESS', 'COMPLETED', 'FAILED'];
        const cardW = (width - 80) / 4;
        for (let i = 0; i < statuses.length; i++) {
            const cx = 30 + i * (cardW + 10);
            this.add.rectangle(cx + cardW / 2, summaryY + 25, cardW, 50, 0x0F1923, 0.8)
                .setStrokeStyle(1, STATUS_COLORS[statuses[i]], 0.3);
            this.add.text(cx + 10, summaryY + 8, labels[i], {
                fontFamily: '"Courier New", monospace',
                fontSize: '9px', color: '#78716C', letterSpacing: 2,
            });
            const valText = this.add.text(cx + cardW / 2, summaryY + 32, '0', {
                fontFamily: '"Segoe UI", system-ui, sans-serif',
                fontSize: '20px', fontStyle: 'bold', color: '#E7E0D8',
            }).setOrigin(0.5, 0);
            this.summaryTexts.set(statuses[i], valText);
        }

        // ─── Table header ──────────────────────────────────────────────
        const tableY = 130;
        this.createPanel(30, tableY, width - 60, height - tableY - 50, 'TASK QUEUE');

        const headerY = tableY + 30;
        const cols = this.getColumns(width);
        this.add.text(cols.status, headerY, 'STATUS', this.headerStyle());
        this.add.text(cols.title, headerY, 'TITLE', this.headerStyle());
        this.add.text(cols.agent, headerY, 'AGENT', this.headerStyle());
        this.add.text(cols.priority, headerY, 'PRIORITY', this.headerStyle());
        this.add.text(cols.updated, headerY, 'UPDATED', this.headerStyle());

        // Separator
        const sep = this.add.graphics();
        sep.lineStyle(1, SLATE_TOKENS.BLUEPRINT_GRID, 0.2);
        sep.moveTo(45, headerY + 18);
        sep.lineTo(width - 45, headerY + 18);
        sep.strokePath();

        // ─── Task rows ─────────────────────────────────────────────────
        const rowStartY = headerY + 26;
        const rowH = 28;
        this.listContainer = this.add.container(0, 0);

        for (let i = 0; i < this.pageSize; i++) {
            const ry = rowStartY + i * rowH;
            const bg = this.add.rectangle(width / 2, ry + rowH / 2, width - 100, rowH - 2, 0x0F1923, 0)
                .setInteractive({ useHandCursor: true });
            bg.on('pointerover', () => bg.setFillStyle(0x1B3A4B, 0.3));
            bg.on('pointerout', () => bg.setFillStyle(0x0F1923, 0));

            const dot = this.add.circle(cols.status + 6, ry + rowH / 2, 5, SLATE_TOKENS.JEWEL_INACTIVE, 0);
            const statusText = this.add.text(cols.status + 16, ry + 4, '', {
                fontFamily: '"Courier New", monospace', fontSize: '10px', color: '#6B7280',
            });
            const titleText = this.add.text(cols.title, ry + 4, '', {
                fontFamily: '"Segoe UI", system-ui, sans-serif', fontSize: '11px', color: '#E7E0D8',
                wordWrap: { width: cols.agent - cols.title - 10 },
            });
            const agentText = this.add.text(cols.agent, ry + 4, '', {
                fontFamily: '"Courier New", monospace', fontSize: '10px', color: '#98C1D9',
            });
            const priorityText = this.add.text(cols.priority, ry + 4, '', {
                fontFamily: '"Courier New", monospace', fontSize: '10px', color: '#78716C',
            });
            const updatedText = this.add.text(cols.updated, ry + 4, '', {
                fontFamily: '"Courier New", monospace', fontSize: '10px', color: '#4B5563',
            });

            this.taskRows.push({
                bg,
                dot,
                texts: [statusText, titleText, agentText, priorityText, updatedText],
            });
        }

        // ─── Pagination ────────────────────────────────────────────────
        const pageY = height - 35;
        this.createButton(width / 2 - 90, pageY - 12, '◀ Prev', () => {
            if (this.currentPage > 0) { this.currentPage--; this.renderPage(); }
        });
        this.pageLabel = this.add.text(width / 2, pageY, '1 / 1', {
            fontFamily: '"Courier New", monospace', fontSize: '11px', color: '#78716C',
        }).setOrigin(0.5);
        this.createButton(width / 2 + 30, pageY - 12, 'Next ▶', () => {
            if (this.currentPage < this.totalPages - 1) { this.currentPage++; this.renderPage(); }
        });

        // ─── Footer ────────────────────────────────────────────────────
        this.add.text(width - 40, pageY, 'Auto-refresh: 5s', {
            fontFamily: '"Courier New", monospace', fontSize: '9px', color: '#4B5563',
        }).setOrigin(1, 0.5);

        // ─── Data ──────────────────────────────────────────────────────
        this.fetchTasks();
        this.time.addEvent({ delay: 5000, loop: true, callback: () => this.fetchTasks() });
        this.scale.on('resize', () => this.scene.restart());
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;
    }

    // ─── Rendering ──────────────────────────────────────────────────────

    private renderPage(): void {
        const start = this.currentPage * this.pageSize;
        const pageItems = this.tasks.slice(start, start + this.pageSize);

        for (let i = 0; i < this.taskRows.length; i++) {
            const row = this.taskRows[i];
            if (i < pageItems.length) {
                const task = pageItems[i];
                const statusColor = STATUS_COLORS[task.status] ?? SLATE_TOKENS.JEWEL_INACTIVE;
                const statusIcon = STATUS_ICONS[task.status] ?? '?';

                row.dot.setFillStyle(statusColor, 0.9);
                row.texts[0].setText(statusIcon);
                row.texts[0].setColor('#' + statusColor.toString(16).padStart(6, '0'));
                row.texts[1].setText(task.title.substring(0, 50));
                row.texts[2].setText(task.agent ?? '—');
                row.texts[3].setText(task.priority ?? 'normal');
                row.texts[4].setText(this.formatTime(task.updated_at));
                row.bg.setAlpha(1);
            } else {
                row.dot.setFillStyle(SLATE_TOKENS.JEWEL_INACTIVE, 0);
                row.texts.forEach(t => t.setText(''));
                row.bg.setAlpha(0);
            }
        }

        this.totalPages = Math.max(1, Math.ceil(this.tasks.length / this.pageSize));
        this.pageLabel.setText(`${this.currentPage + 1} / ${this.totalPages}`);
    }

    private updateSummary(): void {
        const counts: Record<string, number> = { pending: 0, in_progress: 0, completed: 0, failed: 0 };
        for (const t of this.tasks) {
            if (counts[t.status] !== undefined) counts[t.status]++;
        }
        for (const [key, text] of this.summaryTexts) {
            text.setText(String(counts[key] ?? 0));
        }
    }

    // ─── Data ───────────────────────────────────────────────────────────

    private async fetchTasks(): Promise<void> {
        try {
            const res = await fetch(`${LANDING_CONFIG.API_ENDPOINT}/api/tasks`, {
                signal: AbortSignal.timeout(3000),
            });
            if (!res.ok) return;
            const data = await res.json();
            this.tasks = data.tasks ?? [];
            this.updateSummary();
            this.renderPage();
        } catch {
            // Keep last known state
        }
    }

    // ─── Helpers ────────────────────────────────────────────────────────

    private getColumns(w: number) {
        return {
            status: 50,
            title: 120,
            agent: w * 0.55,
            priority: w * 0.70,
            updated: w * 0.82,
        };
    }

    private headerStyle(): Phaser.Types.GameObjects.Text.TextStyle {
        return {
            fontFamily: '"Courier New", monospace',
            fontSize: '9px',
            color: '#78716C',
            letterSpacing: 2,
        };
    }

    private formatTime(iso?: string): string {
        if (!iso) return '—';
        try {
            const d = new Date(iso);
            const now = Date.now();
            const diff = now - d.getTime();
            if (diff < 60000) return 'just now';
            if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
            if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
            return d.toLocaleDateString();
        } catch {
            return '—';
        }
    }

    private createPanel(x: number, y: number, w: number, h: number, title: string): void {
        this.add.rectangle(x + w / 2, y + h / 2, w, h, 0x0F1923, 0.8)
            .setStrokeStyle(1, SLATE_TOKENS.BLUEPRINT_GRID, 0.3);
        this.add.text(x + 15, y + 10, title, {
            fontFamily: '"Courier New", monospace',
            fontSize: '11px', color: '#78716C', letterSpacing: 2,
        });
    }

    private createButton(x: number, y: number, label: string, callback: () => void): GameObjects.Container {
        const bg = this.add.rectangle(0, 0, 80, 24, 0x1B3A4B, 0.6)
            .setStrokeStyle(1, SLATE_TOKENS.BLUEPRINT_ACCENT, 0.3)
            .setInteractive({ useHandCursor: true });
        const text = this.add.text(0, 0, label, {
            fontFamily: '"Segoe UI", system-ui, sans-serif',
            fontSize: '11px', color: '#98C1D9',
        }).setOrigin(0.5);
        const container = this.add.container(x + 40, y + 12, [bg, text]);
        bg.on('pointerover', () => bg.setFillStyle(0x2A4A5B, 0.8));
        bg.on('pointerout', () => bg.setFillStyle(0x1B3A4B, 0.6));
        bg.on('pointerdown', callback);
        return container;
    }
}
