// Created: 2026-02-11T23:32:00-05:00 | Author: Gemini (Antigravity) | Change: Modular metric cards row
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

            this.scene.add.rectangle(cx + cardW / 2, y + 22, cardW - 8, 44, aurora.getSurface(), 0.8)
                .setStrokeStyle(1, aurora.getBorderColor(), 0.2);

            this.label(cx + cardW / 2 - 20, y + 6, card.label);

            const valText = this.scene.add.text(cx + cardW / 2, y + 22, card.initial, {
                fontFamily: FONTS.BODY,
                fontSize: '18px', fontStyle: WEIGHT.BOLD, color: aurora.getTextPrimary(),
                align: 'center',
            }).setOrigin(0.5, 0);
            this.texts.set(card.key, valText);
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
