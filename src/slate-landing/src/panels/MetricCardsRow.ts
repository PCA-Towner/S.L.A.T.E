// Created: 2026-02-11T23:32:00-05:00 | Author: Gemini (Antigravity) | Change: Modular metric cards row
// Modified: 2026-02-12T01:58:00-05:00 | Author: Gemini (Antigravity) | Change: Larger cards, lit glow values, glass hover
// NOTE: All AIs modifying this file must add a dated comment.

import { GameObjects } from 'phaser';
import { DashboardPanel, PanelConfig } from './DashboardPanel';
import { aurora, FONTS, WEIGHT, hexToCSS, ENGINEERING } from '../systems/AuroraTheme';

interface MetricCardDef {
    label: string;
    key: string;
    initial: string;
}

const CARDS: MetricCardDef[] = [
    { label: 'AGENTS', key: 'agents', initial: '8' },
    { label: 'MODELS', key: 'models', initial: '11' },
    { label: 'K8s PODS', key: 'k8sPods', initial: '9/9' },
    { label: 'TASKS', key: 'totalTasks', initial: '0' },
    { label: 'INTEGRATIONS', key: 'integrations', initial: '11' },
    { label: 'UPTIME', key: 'uptime', initial: '0h' },
];

export class MetricCardsRow extends DashboardPanel {
    private texts: Map<string, GameObjects.Text> = new Map();

    create(): void {
        const { x, y, width } = this.config;
        const cardW = (width - 20) / CARDS.length;

        for (let i = 0; i < CARDS.length; i++) {
            const cx = x + i * cardW;
            const card = CARDS[i];

            // Glass card with visible surface
            const bg = this.scene.add.rectangle(cx + cardW / 2, y + 28, cardW - 10, 56, aurora.getSurface(), 0.12)
                .setStrokeStyle(1.5, aurora.getBorderColor(), 0.2);

            // Top shine line
            const shine = this.scene.add.graphics();
            shine.fillStyle(0xFFFFFF, 0.06);
            shine.fillRect(cx + 6, y + 1, cardW - 14, 1);

            // Label above value — engineering style
            this.scene.add.text(cx + cardW / 2, y + 8, card.label, {
                fontFamily: FONTS.MONO,
                fontSize: '11px',
                color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
                letterSpacing: 2,
                shadow: {
                    offsetX: 0, offsetY: 0, blur: 4,
                    color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
                    fill: true, stroke: false,
                },
            }).setOrigin(0.5, 0);

            // Value — large, bold, glowing
            const valText = this.scene.add.text(cx + cardW / 2, y + 30, card.initial, {
                fontFamily: FONTS.BODY,
                fontSize: '26px',
                fontStyle: WEIGHT.BOLD,
                color: aurora.getTextPrimary(),
                align: 'center',
                shadow: {
                    offsetX: 0, offsetY: 0, blur: 12,
                    color: 'rgba(255,255,255,0.3)',
                    fill: true, stroke: false,
                },
            }).setOrigin(0.5, 0.5);
            this.texts.set(card.key, valText);

            // Hover glow effect
            const hitArea = this.scene.add.rectangle(cx + cardW / 2, y + 28, cardW - 10, 56, 0xffffff, 0)
                .setInteractive({ useHandCursor: false });
            hitArea.on('pointerover', () => {
                bg.setStrokeStyle(2, aurora.getBorderColor(), 0.5);
                bg.setFillStyle(aurora.getSurface(), 0.18);
            });
            hitArea.on('pointerout', () => {
                bg.setStrokeStyle(1.5, aurora.getBorderColor(), 0.2);
                bg.setFillStyle(aurora.getSurface(), 0.12);
            });
        }
    }

    applyData(data: {
        agents?: number; models?: number; k8sPods?: number;
        totalTasks?: number; integrations?: number; uptime?: number;
    }): void {
        if (data.agents !== undefined) this.texts.get('agents')?.setText(String(data.agents));
        if (data.models !== undefined) this.texts.get('models')?.setText(String(data.models));
        if (data.k8sPods !== undefined) this.texts.get('k8sPods')?.setText(`${data.k8sPods}/9`);
        if (data.totalTasks !== undefined) this.texts.get('totalTasks')?.setText(String(data.totalTasks));
        if (data.integrations !== undefined) this.texts.get('integrations')?.setText(String(data.integrations));
        if (data.uptime !== undefined) this.texts.get('uptime')?.setText(`${Math.round(data.uptime)}h`);
    }
}
