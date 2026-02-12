// Created: 2026-02-11T23:32:00-05:00 | Author: Gemini (Antigravity) | Change: Modular behavioral loop panel
// Modified: 2026-02-12T01:58:00-05:00 | Author: Gemini (Antigravity) | Change: Larger text, lit glow, premium buttons
// NOTE: All AIs modifying this file must add a dated comment.

import { Scene, GameObjects } from 'phaser';
import { DashboardPanel, PanelConfig } from './DashboardPanel';
import { aurora, sampleAurora, hslToHex, hexToCSS, FONTS, WEIGHT, ENGINEERING } from '../systems/AuroraTheme';
import { LANDING_CONFIG } from '../config';
import { isLocalDev } from '../config';

interface BehavioralStatus {
    status: string;
    pid: number | null;
    process_alive: boolean;
    missions_attempted: number;
    missions_completed: number;
    missions_failed: number;
    success_rate: string;
    avg_mission_ms: string;
    total_runtime_sec: string;
    current_mission: string;
    last_mission_time: string | null;
    freezes_recovered: number;
    faults_recovered: number;
    started_at: string | null;
}

interface HeartbeatData {
    status: string;
    active: boolean;
    lastPulse?: string;
    currentMission?: string;
    missionsRun?: number;
    pid?: number;
    loopState?: string;
}

export class BehavioralPanel extends DashboardPanel {
    private loopStatusDot!: GameObjects.Arc;
    private loopStatusText!: GameObjects.Text;
    private loopMissionText!: GameObjects.Text;
    private loopStatsTexts: Map<string, GameObjects.Text> = new Map();
    private heartbeatPulse!: GameObjects.Arc;
    private heartbeatText!: GameObjects.Text;
    private startBtn!: GameObjects.Container;
    private stopBtn!: GameObjects.Container;

    // Callback for engine button API calls
    public onEngineAction?: (action: 'start' | 'stop' | 'single') => void;

    create(): void {
        const { x: panelX, y: panelY, width: panelW } = this.config;
        const x = panelX + 15;
        const y = panelY + 30;

        // aurora spectrum colors for buttons
        const greenColor = hslToHex(sampleAurora(0.33));
        const redColor = hslToHex(sampleAurora(0.0));
        const blueColor = hslToHex(sampleAurora(0.55));

        // ── Status row ──────────────────────────────────────────────
        this.loopStatusDot = this.scene.add.circle(x + 8, y + 10, 7, hslToHex(sampleAurora(0.70)));
        this.loopStatusText = this.mono(x + 22, y, 'STOPPED');
        this.loopStatusText.setFontSize(15).setFontStyle(WEIGHT.BOLD);
        this.loopStatusText.setShadow(0, 0, 'rgba(255,255,255,0.2)', 8, true, false);
        this.loopMissionText = this.scene.add.text(x + 22, y + 20, 'No active mission', {
            fontFamily: FONTS.BODY, fontSize: '12px', color: aurora.getTextSecondary(),
            shadow: {
                offsetX: 0, offsetY: 0, blur: 3,
                color: 'rgba(255,255,255,0.08)',
                fill: true, stroke: false,
            },
        });

        // ── Control buttons (START / STOP / SINGLE) ─────────────────
        const btnX = x + panelW * 0.42;
        const btnY = y - 4;
        this.startBtn = this.createEngineButton(btnX, btnY, '▶ START', 0x1A4D2E, greenColor,
            () => this.onEngineAction?.('start'));
        this.stopBtn = this.createEngineButton(btnX + 100, btnY, '■ STOP', 0x4D1A1A, redColor,
            () => this.onEngineAction?.('stop'));
        this.createEngineButton(btnX + 200, btnY, '▷ SINGLE', 0x1A3D4D, blueColor,
            () => this.onEngineAction?.('single'));

        // ── VS Code heartbeat commands ──────────────────────────────
        const cmdY = y + 38;
        this.label(x, cmdY, 'VS CODE');
        this.createVsCodeButton(x + 60, cmdY - 4, '♥ Heartbeat Status');
        this.createVsCodeButton(x + 200, cmdY - 4, '🛡 Arm Monitor');
        this.createVsCodeButton(x + 330, cmdY - 4, '⊘ Disarm');

        // ── Heartbeat indicator ─────────────────────────────────────
        const hbY = y + 62;
        this.heartbeatPulse = this.scene.add.circle(x + 8, hbY + 7, 6, hslToHex(sampleAurora(0.70)), 0.3);
        this.heartbeatText = this.mono(x + 22, hbY - 2, 'Heartbeat: Waiting...');
        this.heartbeatText.setFontSize(12);
        this.heartbeatText.setShadow(0, 0, 'rgba(255,255,255,0.1)', 3, true, false);

        // ── Stats grid (MISSIONS / SUCCESS / AVG TIME / RUNTIME) ────
        const statsY = y + 88;
        const statsSpacing = (panelW - 30) / 4;
        const statDefs = [
            { key: 'attempted', label: 'MISSIONS', initial: '0' },
            { key: 'successRate', label: 'SUCCESS', initial: 'N/A' },
            { key: 'avgMs', label: 'AVG TIME', initial: '—' },
            { key: 'runtime', label: 'RUNTIME', initial: '0s' },
        ];
        for (let i = 0; i < statDefs.length; i++) {
            const sx = x + i * statsSpacing;
            this.label(sx, statsY, statDefs[i].label);
            const valText = this.value(sx, statsY + 14, statDefs[i].initial);
            this.loopStatsTexts.set(statDefs[i].key, valText);
        }

        // ── Recovery counters + PID ─────────────────────────────────
        const recY = statsY + 40;
        this.label(x, recY, 'RECOVERIES');
        const amberCSS = hexToCSS(hslToHex(sampleAurora(0.12)));
        const redCSS = hexToCSS(redColor);
        const freezeText = this.mono(x + 90, recY, 'Freezes: 0', amberCSS);
        this.loopStatsTexts.set('freezes', freezeText);

        const faultText = this.mono(x + 190, recY, 'Faults: 0', redCSS);
        this.loopStatsTexts.set('faults', faultText);

        const pidText = this.mono(x + 290, recY, 'PID: —');
        this.loopStatsTexts.set('pid', pidText);
    }

    update(delta: number): void {
        super.update(delta);
        // Pulse heartbeat indicator when engine is running
        if (this.heartbeatPulse && this._lastStatus) {
            const isActive = this._lastStatus.status === 'running' && this._lastStatus.process_alive;
            if (isActive) {
                const hbPulse = Math.sin(this.elapsed * 4) * 0.4 + 0.6;
                this.heartbeatPulse.setAlpha(hbPulse);
                this.heartbeatPulse.setFillStyle(hslToHex(sampleAurora(0.33)));
            } else {
                this.heartbeatPulse.setAlpha(0.3);
                this.heartbeatPulse.setFillStyle(hslToHex(sampleAurora(0.70)));
            }
        }

        // Pulse loop status dot when running
        if (this.loopStatusDot && this._lastStatus) {
            const isRunning = this._lastStatus.status === 'running' && this._lastStatus.process_alive;
            if (isRunning) {
                const lp = Math.sin(this.elapsed * 3) * 0.3 + 0.7;
                this.loopStatusDot.setAlpha(lp);
            }
        }
    }

    private _lastStatus: BehavioralStatus | null = null;

    applyData(data: { behavioral?: BehavioralStatus; heartbeat?: HeartbeatData }): void {
        if (data.behavioral) this.applyBehavioral(data.behavioral);
        if (data.heartbeat) this.applyHeartbeat(data.heartbeat);
    }

    private applyBehavioral(s: BehavioralStatus): void {
        this._lastStatus = s;
        const isRunning = s.status === 'running' && s.process_alive;
        const greenColor = hslToHex(sampleAurora(0.33));
        const inactiveColor = hslToHex(sampleAurora(0.70));

        this.loopStatusDot.setFillStyle(isRunning ? greenColor : inactiveColor);
        this.loopStatusText.setText(isRunning ? 'RUNNING' : s.status.toUpperCase());
        this.loopStatusText.setColor(isRunning ? hexToCSS(greenColor) : hexToCSS(hslToHex(sampleAurora(0.0))));

        this.loopMissionText.setText(s.current_mission ? `Mission: ${s.current_mission}` : 'No active mission');
        this.loopMissionText.setColor(s.current_mission ? hexToCSS(hslToHex(sampleAurora(0.55))) : aurora.getTextSecondary());

        this.loopStatsTexts.get('attempted')?.setText(String(s.missions_attempted));
        this.loopStatsTexts.get('successRate')?.setText(s.success_rate);
        this.loopStatsTexts.get('avgMs')?.setText(s.avg_mission_ms);
        this.loopStatsTexts.get('runtime')?.setText(s.total_runtime_sec);

        this.loopStatsTexts.get('freezes')?.setText(`Freezes: ${s.freezes_recovered}`);
        this.loopStatsTexts.get('faults')?.setText(`Faults: ${s.faults_recovered}`);
        this.loopStatsTexts.get('pid')?.setText(`PID: ${s.pid ?? '—'}`);

        if (this.startBtn) this.startBtn.setAlpha(isRunning ? 0.3 : 1.0);
        if (this.stopBtn) this.stopBtn.setAlpha(isRunning ? 1.0 : 0.3);
    }

    private applyHeartbeat(hb: HeartbeatData): void {
        const isActive = hb.status === 'active' || hb.active;
        const greenColor = hslToHex(sampleAurora(0.33));
        const inactiveColor = hslToHex(sampleAurora(0.70));

        this.heartbeatPulse.setFillStyle(isActive ? greenColor : inactiveColor);
        this.heartbeatPulse.setAlpha(isActive ? 0.8 : 0.3);

        if (isActive && hb.lastPulse) {
            const ago = this.timeAgo(hb.lastPulse);
            this.heartbeatText.setText(`♥ Heartbeat: ${ago} ago | Missions: ${hb.missionsRun ?? 0}`);
            this.heartbeatText.setColor(hexToCSS(greenColor));
        } else {
            this.heartbeatText.setText('♥ Heartbeat: Inactive');
            this.heartbeatText.setColor(aurora.getTextSecondary());
        }
    }

    // ─── Button factories ───────────────────────────────────

    private createEngineButton(
        x: number, y: number, label: string,
        bgColor: number, textColor: number, callback: () => void
    ): GameObjects.Container {
        const bg = this.scene.add.rectangle(0, 0, 90, 24, bgColor, 0.7)
            .setStrokeStyle(1, textColor, 0.5)
            .setInteractive({ useHandCursor: true });
        const text = this.scene.add.text(0, 0, label, {
            fontFamily: FONTS.BODY,
            fontSize: '11px', fontStyle: WEIGHT.BOLD,
            color: `#${textColor.toString(16).padStart(6, '0')}`,
        }).setOrigin(0.5);
        const container = this.scene.add.container(x + 45, y + 12, [bg, text]);
        bg.on('pointerover', () => { bg.setAlpha(1); bg.setStrokeStyle(2, textColor, 0.8); });
        bg.on('pointerout', () => { bg.setAlpha(0.7); bg.setStrokeStyle(1, textColor, 0.5); });
        bg.on('pointerdown', () => {
            this.scene.tweens.add({ targets: container, scaleX: 0.95, scaleY: 0.95, duration: 80, yoyo: true });
            callback();
        });
        return container;
    }

    private createVsCodeButton(x: number, y: number, label: string): GameObjects.Container {
        const accentColor = aurora.getBrandColors('slate').accent;
        const bg = this.scene.add.rectangle(0, 0, 120, 20, aurora.getSurface(), 0.6)
            .setStrokeStyle(1, accentColor, 0.3)
            .setInteractive({ useHandCursor: true });
        const icon = this.scene.add.text(-52, 0, '⌘', {
            fontSize: '10px', color: hexToCSS(accentColor),
        }).setOrigin(0, 0.5);
        const text = this.scene.add.text(-40, 0, label, {
            fontFamily: FONTS.BODY, fontSize: '9px', color: hexToCSS(accentColor),
        }).setOrigin(0, 0.5);
        const container = this.scene.add.container(x + 60, y + 10, [bg, icon, text]);

        bg.on('pointerover', () => { bg.setFillStyle(aurora.getSurface(), 0.8); bg.setStrokeStyle(1, accentColor, 0.6); });
        bg.on('pointerout', () => { bg.setFillStyle(aurora.getSurface(), 0.6); bg.setStrokeStyle(1, accentColor, 0.3); });
        bg.on('pointerdown', () => {
            this.scene.tweens.add({ targets: container, scaleX: 0.95, scaleY: 0.95, duration: 60, yoyo: true });
            if (isLocalDev()) {
                fetch(`${LANDING_CONFIG.API_ENDPOINT}/api/behavioral/status`).catch(() => { });
            }
        });
        return container;
    }

    private timeAgo(isoString: string): string {
        try {
            const diff = Date.now() - new Date(isoString).getTime();
            const secs = Math.floor(diff / 1000);
            if (secs < 60) return `${secs}s`;
            if (secs < 3600) return `${Math.floor(secs / 60)}m`;
            return `${Math.floor(secs / 3600)}h`;
        } catch { return '?'; }
    }
}
