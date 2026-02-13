// Modified: 2026-02-13T04:00:00Z | Author: COPILOT | Change: Fix lifecycle for NavBar re-entry + nav-switch events + fade transitions
// Modified: 2026-02-11T23:26:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora rebrand — fonts, colors, spectrum status
// NOTE: All AIs modifying this file must add a dated comment.

import { Scene, GameObjects } from 'phaser';
import { aurora, sampleAurora, hslToHex, hexToCSS, FONTS, WEIGHT, ENGINEERING } from '../systems/AuroraTheme';
import { AuroraSliderBridge } from '../systems/AuroraSliderBridge';
import { LANDING_CONFIG, DASHBOARD_CONFIG, isLocalDev } from '../config';

interface Task {
    id: string;
    title: string;
    status: string;
    agent?: string;
    created_at?: string;
    updated_at?: string;
    priority?: string;
}

// Aurora-spectrum status colors
const STATUS_COLORS: Record<string, number> = {
    pending: hslToHex(sampleAurora(0.12)),    // amber
    in_progress: hslToHex(sampleAurora(0.55)), // blue
    completed: hslToHex(sampleAurora(0.33)),   // green
    failed: hslToHex(sampleAurora(0.0)),       // red
    stale: hslToHex(sampleAurora(0.70)),       // indigo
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
        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 0, 0, 0);
        AuroraSliderBridge.wire(this, 'restart');

        // ─── Header ────────────────────────────────────────────────────
        this.add.text(30, 20, '← WORKFLOW QUEUE', {
            fontFamily: FONTS.DISPLAY,
            fontSize: '18px', fontStyle: WEIGHT.BOLD, color: aurora.getTextPrimary(),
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
            this.add.rectangle(cx + cardW / 2, summaryY + 25, cardW, 50, aurora.getSurface(), 0.8)
                .setStrokeStyle(1, STATUS_COLORS[statuses[i]], 0.3);
            this.add.text(cx + 10, summaryY + 8, labels[i], {
                fontFamily: FONTS.MONO,
                fontSize: '9px', color: hexToCSS(ENGINEERING.DIMENSION_COLOR), letterSpacing: 2,
            });
            const valText = this.add.text(cx + cardW / 2, summaryY + 32, '0', {
                fontFamily: FONTS.BODY,
                fontSize: '20px', fontStyle: WEIGHT.BOLD, color: aurora.getTextPrimary(),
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
        sep.lineStyle(1, aurora.getBorderColor(), 0.2);
        sep.moveTo(45, headerY + 18);
        sep.lineTo(width - 45, headerY + 18);
        sep.strokePath();

        // ─── Task rows ─────────────────────────────────────────────────
        const rowStartY = headerY + 26;
        const rowH = 28;
        this.listContainer = this.add.container(0, 0);

        for (let i = 0; i < this.pageSize; i++) {
            const ry = rowStartY + i * rowH;
            const bg = this.add.rectangle(width / 2, ry + rowH / 2, width - 100, rowH - 2, aurora.getSurface(), 0)
                .setInteractive({ useHandCursor: true });
            bg.on('pointerover', () => bg.setFillStyle(aurora.getSurface(), 0.3));
            bg.on('pointerout', () => bg.setFillStyle(aurora.getSurface(), 0));

            const staleColor = STATUS_COLORS['stale'];
            const dot = this.add.circle(cols.status + 6, ry + rowH / 2, 5, staleColor, 0);
            const statusText = this.add.text(cols.status + 16, ry + 4, '', {
                fontFamily: FONTS.MONO, fontSize: '10px', color: aurora.getTextSecondary(),
            });
            const titleText = this.add.text(cols.title, ry + 4, '', {
                fontFamily: FONTS.BODY, fontSize: '11px', color: aurora.getTextPrimary(),
                wordWrap: { width: cols.agent - cols.title - 10 },
            });
            const agentText = this.add.text(cols.agent, ry + 4, '', {
                fontFamily: FONTS.MONO, fontSize: '10px', color: hexToCSS(aurora.getBrandColors('slate').accent),
            });
            const priorityText = this.add.text(cols.priority, ry + 4, '', {
                fontFamily: FONTS.MONO, fontSize: '10px', color: aurora.getTextSecondary(),
            });
            const updatedText = this.add.text(cols.updated, ry + 4, '', {
                fontFamily: FONTS.MONO, fontSize: '10px', color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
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
            fontFamily: FONTS.MONO, fontSize: '11px', color: aurora.getTextSecondary(),
        }).setOrigin(0.5);
        this.createButton(width / 2 + 30, pageY - 12, 'Next ▶', () => {
            if (this.currentPage < this.totalPages - 1) { this.currentPage++; this.renderPage(); }
        });

        // ─── Footer ────────────────────────────────────────────────────
        this.add.text(width - 40, pageY, 'Auto-refresh: 5s', {
            fontFamily: FONTS.MONO, fontSize: '9px', color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
        }).setOrigin(1, 0.5);

        // ─── Data ──────────────────────────────────────────────────────
        this.fetchTasks();
        this.time.addEvent({ delay: 5000, loop: true, callback: () => this.fetchTasks() });
        let resizeTimer: ReturnType<typeof setTimeout> | null = null;
        this.scale.on('resize', () => {
            if (resizeTimer) clearTimeout(resizeTimer);
            resizeTimer = setTimeout(() => this.scene.restart(), 300);
        });
        this.events.once('shutdown', () => { if (resizeTimer) clearTimeout(resizeTimer); });
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;
    }

    // ─── Rendering ──────────────────────────────────────────────────────

    private renderPage(): void {
        const start = this.currentPage * this.pageSize;
        const pageItems = this.tasks.slice(start, start + this.pageSize);
        const staleColor = STATUS_COLORS['stale'];

        for (let i = 0; i < this.taskRows.length; i++) {
            const row = this.taskRows[i];
            if (i < pageItems.length) {
                const task = pageItems[i];
                const statusColor = STATUS_COLORS[task.status] ?? staleColor;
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
                row.dot.setFillStyle(staleColor, 0);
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

    // Modified: 2026-02-12T00:56:00-05:00 | Author: Gemini (Antigravity) | Change: Add demo data for non-local environments
    // NOTE: All AIs modifying this file must add a dated comment.
    private async fetchTasks(): Promise<void> {
        if (!isLocalDev()) {
            // Show demo data on GitHub Pages so the screen isn't empty
            if (this.tasks.length === 0) {
                this.tasks = [
                    { id: 'demo-1', title: 'Implement Aurora theme engine v2', status: 'completed', agent: 'Antigravity', priority: 'high', updated_at: new Date(Date.now() - 120000).toISOString() },
                    { id: 'demo-2', title: 'Claude Code MCP bridge integration', status: 'completed', agent: 'Claude Code', priority: 'high', updated_at: new Date(Date.now() - 300000).toISOString() },
                    { id: 'demo-3', title: 'GPU load balancer health check', status: 'in_progress', agent: 'Copilot', priority: 'medium', updated_at: new Date(Date.now() - 60000).toISOString() },
                    { id: 'demo-4', title: 'Ollama model preload — deepseek-r1:70b', status: 'in_progress', agent: 'Ollama', priority: 'medium', updated_at: new Date(Date.now() - 45000).toISOString() },
                    { id: 'demo-5', title: 'Run SLATE benchmark suite', status: 'in_progress', agent: 'Antigravity', priority: 'high', updated_at: new Date(Date.now() - 30000).toISOString() },
                    { id: 'demo-6', title: 'Generate learning center quiz content', status: 'pending', agent: undefined, priority: 'low', updated_at: new Date(Date.now() - 600000).toISOString() },
                    { id: 'demo-7', title: 'Update AGENTS.md with new protocols', status: 'pending', agent: undefined, priority: 'medium', updated_at: new Date(Date.now() - 900000).toISOString() },
                    { id: 'demo-8', title: 'Discord bot community event scheduler', status: 'pending', agent: undefined, priority: 'low', updated_at: new Date(Date.now() - 1800000).toISOString() },
                    { id: 'demo-9', title: 'Fix thermal guard false positive on RTX 4090', status: 'completed', agent: 'Copilot', priority: 'critical', updated_at: new Date(Date.now() - 7200000).toISOString() },
                    { id: 'demo-10', title: 'Phaser game — implement combat system', status: 'failed', agent: 'Antigravity', priority: 'medium', updated_at: new Date(Date.now() - 3600000).toISOString() },
                    { id: 'demo-11', title: 'ChromaDB vector store optimization', status: 'completed', agent: 'Claude Code', priority: 'high', updated_at: new Date(Date.now() - 5400000).toISOString() },
                    { id: 'demo-12', title: 'CI/CD workflow path filter audit', status: 'completed', agent: 'Copilot', priority: 'medium', updated_at: new Date(Date.now() - 10800000).toISOString() },
                ];
                this.updateSummary();
                this.renderPage();
            }
            return;
        }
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
            fontFamily: FONTS.MONO,
            fontSize: '9px',
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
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
        this.add.rectangle(x + w / 2, y + h / 2, w, h, aurora.getSurface(), 0.8)
            .setStrokeStyle(1, aurora.getBorderColor(), 0.3);
        this.add.text(x + 15, y + 10, title, {
            fontFamily: FONTS.MONO,
            fontSize: '11px', color: hexToCSS(ENGINEERING.DIMENSION_COLOR), letterSpacing: 2,
        });
    }

    private createButton(x: number, y: number, label: string, callback: () => void): GameObjects.Container {
        const bg = this.add.rectangle(0, 0, 80, 24, aurora.getSurface(), 0.6)
            .setStrokeStyle(1, aurora.getBorderColor(), 0.3)
            .setInteractive({ useHandCursor: true });
        const text = this.add.text(0, 0, label, {
            fontFamily: FONTS.BODY,
            fontSize: '11px', color: hexToCSS(aurora.getBrandColors('slate').accent),
        }).setOrigin(0.5);
        const container = this.add.container(x + 40, y + 12, [bg, text]);
        bg.on('pointerover', () => bg.setFillStyle(aurora.getSurface(), 0.8));
        bg.on('pointerout', () => bg.setFillStyle(aurora.getSurface(), 0.6));
        bg.on('pointerdown', callback);
        return container;
    }
}
