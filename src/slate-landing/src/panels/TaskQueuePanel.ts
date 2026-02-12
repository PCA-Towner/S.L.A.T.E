// Created: 2026-02-11T23:34:00-05:00 | Author: Gemini (Antigravity) | Change: Modular task queue panel
// NOTE: All AIs modifying this file must add a dated comment.

import { GameObjects } from 'phaser';
import { DashboardPanel } from './DashboardPanel';
import { aurora, sampleAurora, hslToHex, hexToCSS, FONTS } from '../systems/AuroraTheme';

interface TaskItem {
    id: string;
    title: string;
    status: string;
    agent?: string;
}

const STATUS_ICON: Record<string, string> = {
    pending: '○', in_progress: '◐', 'in-progress': '◐',
    completed: '●', failed: '✕',
};

const STATUS_COLOR_CSS: Record<string, string> = {
    pending: hexToCSS(hslToHex(sampleAurora(0.12))),
    in_progress: hexToCSS(hslToHex(sampleAurora(0.55))),
    'in-progress': hexToCSS(hslToHex(sampleAurora(0.55))),
    completed: hexToCSS(hslToHex(sampleAurora(0.33))),
    failed: hexToCSS(hslToHex(sampleAurora(0.0))),
};

export class TaskQueuePanel extends DashboardPanel {
    private taskTexts: GameObjects.Text[] = [];

    create(): void {
        const { x, y, width: w } = this.config;
        const tx = x + 15;
        const ty = y + 32;

        for (let i = 0; i < 7; i++) {
            const text = this.scene.add.text(tx, ty + i * 20, '—', {
                fontFamily: FONTS.BODY, fontSize: '10px', color: aurora.getTextSecondary(),
                wordWrap: { width: w - 30, useAdvancedWrap: true },
            });
            this.taskTexts.push(text);
        }
    }

    applyData(data: { tasks?: TaskItem[] }): void {
        const tasks = data.tasks ?? [];
        for (let i = 0; i < this.taskTexts.length; i++) {
            if (i < tasks.length) {
                const t = tasks[i];
                const icon = STATUS_ICON[t.status] ?? '○';
                const color = STATUS_COLOR_CSS[t.status] ?? aurora.getTextSecondary();
                this.taskTexts[i].setText(`${icon} ${t.title.substring(0, 30)}`);
                this.taskTexts[i].setColor(color);
            } else {
                this.taskTexts[i].setText('');
            }
        }
    }
}
