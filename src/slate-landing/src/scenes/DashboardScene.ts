// Modified: 2026-02-14T04:00:00Z | Author: COPILOT | Change: Full rewrite — behavioral loop + missions + heartbeat
// Modified: 2026-02-11T23:35:00-05:00 | Author: Gemini (Antigravity) | Change: MODULAR REFACTOR — 1040→150 lines. Unix philosophy.
// NOTE: All AIs modifying this file must add a dated comment.
// ─── DashboardScene ─────────────────────────────────────────────────────
// THIN ORCHESTRATOR: composes modular panels, handles data fetching.
// Each panel is self-contained (create, update, applyData).

import { Scene, GameObjects } from 'phaser';
import { aurora, sampleAurora, hslToHex, hexToCSS, FONTS, WEIGHT, ENGINEERING } from '../systems/AuroraTheme';
import { AuroraSliderBridge } from '../systems/AuroraSliderBridge';
import { LANDING_CONFIG, DASHBOARD_CONFIG, isLocalDev } from '../config';
import { SimulationEngine } from '../systems/SimulationEngine';

import { MetricCardsRow } from '../panels/MetricCardsRow';
import { BehavioralPanel } from '../panels/BehavioralPanel';
import { GPUStatusPanel } from '../panels/GPUStatusPanel';
import { MissionPanel } from '../panels/MissionPanel';
import { SystemPanel } from '../panels/SystemPanel';
import { TaskQueuePanel } from '../panels/TaskQueuePanel';
import { AgentRosterPanel } from '../panels/AgentRosterPanel';

// ─── Interfaces (shared with panels via data contracts) ─────────────

interface SystemMetrics {
    cpu: number; memory: number;
    gpuLoad: number[]; gpuMemory: number[];
    uptime: number; mode: string;
    agents: number; models: number;
    tasks: { pending: number; inProgress: number; completed: number; failed: number };
    integrations: number; k8sPods: number;
    inference: {
        models: { name: string; tokPerSec: number; status: 'loaded' | 'idle' | 'error'; gpu: number }[];
        chromaDbEmbeddings: number;
        totalInferences: number;
        avgLatencyMs: number;
    };
}

// ─── Dashboard Scene (Thin Orchestrator) ────────────────────────────

export class DashboardScene extends Scene {
    private elapsed = 0;
    private metrics: SystemMetrics;

    // Demo mode
    private demoMode = false;
    private simulation: SimulationEngine | null = null;
    private demoUpdateTimer = 0;

    // Header UI
    private statusDot!: GameObjects.Arc;
    private modeLabel!: GameObjects.Text;

    // Modular panels
    private metricCards!: MetricCardsRow;
    private behavioralPanel!: BehavioralPanel;
    private gpuPanel!: GPUStatusPanel;
    private missionPanel!: MissionPanel;
    private systemPanel!: SystemPanel;
    private taskPanel!: TaskQueuePanel;
    private agentPanel!: AgentRosterPanel;

    private pollTimer!: Phaser.Time.TimerEvent;

    constructor() {
        super('DashboardScene');
        this.metrics = {
            cpu: 0, memory: 0, gpuLoad: [0, 0], gpuMemory: [0, 0],
            uptime: 0, mode: 'NORMAL', agents: 8, models: 11,
            tasks: { pending: 0, inProgress: 0, completed: 0, failed: 0 },
            integrations: 11, k8sPods: 9,
            inference: {
                models: [
                    { name: 'slate-coder', tokPerSec: 100, status: 'loaded', gpu: 0 },
                    { name: 'slate-fast', tokPerSec: 308, status: 'loaded', gpu: 1 },
                    { name: 'slate-planner', tokPerSec: 150, status: 'loaded', gpu: 0 },
                ],
                chromaDbEmbeddings: 10398, totalInferences: 0, avgLatencyMs: 0,
            },
        };
    }

    create(): void {
        try {
            this._create();
        } catch (err) {
            console.error('[DashboardScene] CRASH in create():', err);
            const { width, height } = this.scale;
            this.add.rectangle(width / 2, height / 2, width, height, 0x0D1117);
            this.add.text(width / 2, height / 2 - 30, '⚠ Dashboard Error', {
                fontFamily: FONTS.DISPLAY, fontSize: '24px', color: '#ff6b6b',
            }).setOrigin(0.5);
            this.add.text(width / 2, height / 2 + 10, String(err), {
                fontFamily: FONTS.MONO, fontSize: '12px', color: '#aaaaaa',
                wordWrap: { width: width - 100 },
            }).setOrigin(0.5, 0);
        }
    }

    private _create(): void {
        const { width, height } = this.scale;

        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 0, 0, 0);
        AuroraSliderBridge.wire(this, 'restart');

        // Subtle background grid
        this.drawGrid(width, height);

        // ─── Header bar ─────────────────────────────────────────
        const headerY = 30;
        this.add.text(30, headerY, 'SLATE TERMINAL', {
            fontFamily: FONTS.DISPLAY, fontSize: '24px', fontStyle: WEIGHT.BOLD,
            color: aurora.getTextPrimary(),
        });

        // Sub-status line showcasing the triad
        this.add.text(30, headerY + 32, 'HARDWARE: ONLINE  |  SOFTWARE: ONLINE  |  TOKENWARE: ACTIVE', {
            fontFamily: FONTS.MONO, fontSize: '10px',
            color: hexToCSS(aurora.getBrandColors('slate').accent), letterSpacing: 1,
        }).setAlpha(0.8);

        const greenColor = hslToHex(sampleAurora(0.33));
        this.statusDot = this.add.circle(width - 120, headerY + 8, 5, greenColor);
        this.modeLabel = this.add.text(width - 108, headerY + 1, 'NORMAL', {
            fontFamily: FONTS.MONO, fontSize: '12px', color: hexToCSS(greenColor),
        });

        // Refresh button
        this.createButton(width - 210, headerY - 6, '↻ Refresh', () => this.fetchAll());

        // ─── Compose modular panels ─────────────────────────────
        const isMobile = width < 800;

        // Mobile: Stack vertically with gaps
        // Desktop: Grid layout

        let currentY = isMobile ? headerY + 50 : 64;
        const gutter = isMobile ? 16 : 0;

        // Row 1: Metrics
        this.metricCards = new MetricCardsRow(this, {
            x: 30,
            y: currentY,
            width: width - 60,
            height: isMobile ? 80 : 50 // Taller on mobile for two rows if needed
        });
        this.metricCards.create();

        currentY += isMobile ? 90 + gutter : 56; // Grid row1 height + gap

        // Row 2: Engine + GPU
        if (isMobile) {
            // Stacked
            this.behavioralPanel = new BehavioralPanel(this, { x: 30, y: currentY, width: width - 60, height: 260 }); // Taller for touch
            this.behavioralPanel.init('⚙ BEHAVIORAL LOOP');
            this.behavioralPanel.onEngineAction = (action) => this.postBehavioral(action);
            currentY += 260 + gutter;

            this.gpuPanel = new GPUStatusPanel(this, { x: 30, y: currentY, width: width - 60, height: 200 });
            this.gpuPanel.init('GPU STATUS');
            currentY += 200 + gutter;
        } else {
            // Side by side
            const engineW = Math.floor(width * 0.55);
            const gpuW = width - engineW - 50;
            this.behavioralPanel = new BehavioralPanel(this, { x: 30, y: currentY, width: engineW, height: 200 });
            this.behavioralPanel.init('⚙ BEHAVIORAL LOOP ENGINE');
            this.behavioralPanel.onEngineAction = (action) => this.postBehavioral(action);

            this.gpuPanel = new GPUStatusPanel(this, { x: engineW + 40, y: currentY, width: gpuW, height: 200 });
            this.gpuPanel.init('GPU STATUS');
            currentY += 215; // Grid row2 height + gap
        }

        // Row 3: Missions, Tasks, Agents
        if (isMobile) {
            // Stacked
            this.missionPanel = new MissionPanel(this,
                { x: 30, y: currentY, width: width - 60, height: 180 },
                { x: 30, y: currentY + 190, width: width - 60, height: 80 } // Log usage
            );
            this.missionPanel.init('◉ MISSIONS');
            currentY += 280 + gutter; // Panel + Log + Gaps

            this.taskPanel = new TaskQueuePanel(this, { x: 30, y: currentY, width: width - 60, height: 180 });
            this.taskPanel.init('TASK QUEUE');
            currentY += 180 + gutter;

            this.agentPanel = new AgentRosterPanel(this, { x: 30, y: currentY, width: width - 60, height: 180 });
            this.agentPanel.init('AGENT ROSTER');
            currentY += 180 + gutter;

            // Row 4: System (Stacked)
            this.systemPanel = new SystemPanel(this,
                { x: 30, y: currentY, width: width - 60, height: 80 },
                { x: 30, y: currentY + 100, width: width - 60, height: 80 }
            );
            this.systemPanel.init('SYSTEM');

            // Mobile Inference Frame (Orchestrator draws)
            this.add.rectangle((width / 2), currentY + 100 + 40, width - 60, 80, aurora.getSurface(), 0.8)
                .setStrokeStyle(1, aurora.getBorderColor(), 0.3);
            this.add.text(45, currentY + 108, 'ML INFERENCE', {
                fontFamily: FONTS.MONO, fontSize: '10px',
                color: hexToCSS(ENGINEERING.DIMENSION_COLOR), letterSpacing: 2,
            });

            // Adjust footer position for scroll/length
            // Note: Phaser scene isn't scrollable by default unless we implement a camera or container scroll. 
            // For now, on mobile, we might just clip or need a taller world. 
            // Setting physics world bounds or camera bounds might be needed if it overflows.
            // But SlateConsolePlugin uses RESIZE.
            // DashboardScene might need to be scrollable on mobile if content exceeds 1080px height equivalents.

        } else {
            // Desktop Grid
            const col1W = Math.floor(width * 0.28);
            const col2W = Math.floor(width * 0.35);
            const col3W = width - col1W - col2W - 70;
            const row3Y = currentY;

            // Row 4 layout pre-calc
            const row4Y = row3Y + 190;
            const sysW = Math.floor(width * 0.25);
            const mlW = Math.floor(width * 0.35);
            const logW = width - sysW - mlW - 70;
            const logX = 50 + sysW + mlW;

            this.missionPanel = new MissionPanel(this,
                { x: 30, y: row3Y, width: col1W, height: 175 },
                { x: logX, y: row4Y, width: logW, height: 75 }
            );
            this.missionPanel.init('◉ MISSION CATEGORIES');

            this.taskPanel = new TaskQueuePanel(this, { x: 40 + col1W, y: row3Y, width: col2W, height: 175 });
            this.taskPanel.init('TASK QUEUE');

            this.agentPanel = new AgentRosterPanel(this, { x: 50 + col1W + col2W, y: row3Y, width: col3W, height: 175 });
            this.agentPanel.init('AGENT ROSTER');

            this.systemPanel = new SystemPanel(this,
                { x: 30, y: row4Y, width: sysW, height: 75 },
                { x: 40 + sysW, y: row4Y, width: mlW, height: 75 }
            );
            this.systemPanel.init('SYSTEM');

            // ML Inference frame
            this.add.rectangle(40 + sysW + mlW / 2, row4Y + 75 / 2, mlW, 75, aurora.getSurface(), 0.8)
                .setStrokeStyle(1, aurora.getBorderColor(), 0.3);
            this.add.text(40 + sysW + 15, row4Y + 8, 'ML INFERENCE', {
                fontFamily: FONTS.MONO, fontSize: '10px',
                color: hexToCSS(ENGINEERING.DIMENSION_COLOR), letterSpacing: 2,
            });

            // Mission log frame
            this.add.rectangle(logX + logW / 2, row4Y + 75 / 2, logW, 75, aurora.getSurface(), 0.8)
                .setStrokeStyle(1, aurora.getBorderColor(), 0.3);
            this.add.text(logX + 15, row4Y + 8, '⏱ RECENT MISSIONS', {
                fontFamily: FONTS.MONO, fontSize: '10px',
                color: hexToCSS(ENGINEERING.DIMENSION_COLOR), letterSpacing: 2,
            });
        }

        // ─── Footer ─────────────────────────────────────────────
        const footerY = Math.max(height - 18, currentY + 40);
        this.add.text(width / 2, footerY, 'S.L.A.T.E. v3.0.0 — Behavioral Loop Engine — 127.0.0.1', {
            fontFamily: FONTS.MONO, fontSize: '10px', color: aurora.getTextSecondary(), align: 'center',
        }).setOrigin(0.5);

        // ─── Scrolling Logic ────────────────────────────────────
        const contentHeight = footerY + 20;
        if (contentHeight > height) {
            this.cameras.main.setBounds(0, 0, width, contentHeight);

            // Mouse Wheel
            this.input.on('wheel', (pointer: any, gameObjects: any, deltaX: number, deltaY: number) => {
                this.cameras.main.scrollY += deltaY;
            });

            // Touch / Drag Scrolling
            let isDragging = false;
            let startY = 0;
            let startScrollY = 0;

            this.input.on('pointerdown', (pointer: Phaser.Input.Pointer) => {
                isDragging = true;
                startY = pointer.y;
                startScrollY = this.cameras.main.scrollY;
            });

            this.input.on('pointermove', (pointer: Phaser.Input.Pointer) => {
                if (isDragging) {
                    const dragY = pointer.y - startY;
                    this.cameras.main.scrollY = startScrollY - dragY;
                }
            });

            this.input.on('pointerup', () => { isDragging = false; });
            this.input.on('pointerout', () => { isDragging = false; });
        }

        // On GitHub Pages: skip all localhost API calls, go straight to demo
        if (isLocalDev()) {
            this.fetchAll();
            this.pollTimer = this.time.addEvent({ delay: 3000, loop: true, callback: () => this.fetchAll() });
        } else {
            this.enableDemoMode();
        }
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;

        // Pulse status dot
        this.statusDot.setAlpha(Math.sin(this.elapsed * 2) * 0.3 + 0.7);

        // Delegate to panels
        this.behavioralPanel.update(delta);

        // Demo mode tick
        if (this.demoMode && this.simulation) {
            this.simulation.tick(delta / 1000);
            this.demoUpdateTimer += delta / 1000;
            if (this.demoUpdateTimer >= 2.0) {
                this.demoUpdateTimer = 0;
                this.applyDemoData();
            }
        }
    }

    // ─── Data fetching ──────────────────────────────────────────

    private async fetchAll(): Promise<void> {
        await Promise.all([
            this.fetchMetrics(),
            this.fetchBehavioral(),
        ]);
    }

    private async fetchBehavioral(): Promise<void> {
        try {
            const [statusRes, metricsRes, hbRes] = await Promise.all([
                fetch(`${LANDING_CONFIG.API_ENDPOINT}/api/behavioral/status`, { signal: AbortSignal.timeout(3000) }).catch(() => null),
                fetch(`${LANDING_CONFIG.API_ENDPOINT}/api/behavioral/metrics`, { signal: AbortSignal.timeout(3000) }).catch(() => null),
                fetch(`${LANDING_CONFIG.API_ENDPOINT}/api/behavioral/heartbeat`, { signal: AbortSignal.timeout(2000) }).catch(() => null),
            ]);

            const behavioral = statusRes?.ok ? await statusRes.json() : undefined;
            const metricsData = metricsRes?.ok ? await metricsRes.json() : undefined;
            const heartbeat = hbRes?.ok ? await hbRes.json() : undefined;

            this.behavioralPanel.applyData({ behavioral, heartbeat });
            if (metricsData) {
                this.missionPanel.applyData({
                    categories: metricsData.categories,
                    history: metricsData.missionResults,
                });
            }
        } catch { /* offline */ }
    }

    private async fetchMetrics(): Promise<void> {
        try {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 3000);

            const [statusRes, workflowRes] = await Promise.all([
                fetch(`${LANDING_CONFIG.API_ENDPOINT}/api/status`, { signal: controller.signal }).catch(() => null),
                fetch(`${LANDING_CONFIG.API_ENDPOINT}/api/tasks`, { signal: controller.signal }).catch(() => null),
            ]);
            clearTimeout(timeoutId);

            if (statusRes?.ok) {
                const data = await statusRes.json();
                this.metrics.mode = data.mode ?? data.operating_mode ?? 'NORMAL';
                this.metrics.agents = data.agents ?? 8;
                this.metrics.models = data.models ?? 11;
                this.metrics.k8sPods = data.k8s_pods ?? data.pods ?? 9;
                this.metrics.integrations = data.integrations_count ?? 11;
                this.metrics.uptime = data.uptime_hours ?? 0;
                this.metrics.cpu = data.cpu_percent ?? 0;
                this.metrics.memory = data.memory_percent ?? 0;
                if (data.gpus) {
                    this.metrics.gpuLoad = data.gpus.map((g: any) => g.load ?? 0);
                    this.metrics.gpuMemory = data.gpus.map((g: any) => g.memory_percent ?? 0);
                }
                if (data.inference) {
                    if (data.inference.models) this.metrics.inference.models = data.inference.models;
                    this.metrics.inference.chromaDbEmbeddings = data.inference.chromadb_embeddings ?? data.chromadb_embeddings ?? 10398;
                }
            }

            let tasks: any[] = [];
            if (workflowRes?.ok) {
                const data = await workflowRes.json();
                tasks = data.tasks ?? [];
                this.metrics.tasks = {
                    pending: tasks.filter((t: any) => t.status === 'pending').length,
                    inProgress: tasks.filter((t: any) => t.status === 'in_progress' || t.status === 'in-progress').length,
                    completed: tasks.filter((t: any) => t.status === 'completed').length,
                    failed: tasks.filter((t: any) => t.status === 'failed').length,
                };
            }

            this.applyMetricsToUI(tasks);
        } catch {
            if (!this.demoMode) this.enableDemoMode();
        }
    }

    private applyMetricsToUI(tasks: any[]): void {
        const m = this.metrics;

        // Mode indicator
        const greenColor = hslToHex(sampleAurora(0.33));
        const amberColor = hslToHex(sampleAurora(0.12));
        const redColor = hslToHex(sampleAurora(0.0));
        this.modeLabel.setText(m.mode);
        const modeColor = m.mode === 'NORMAL' ? greenColor : m.mode === 'DEGRADED' ? amberColor : redColor;
        this.modeLabel.setColor(hexToCSS(modeColor));
        this.statusDot.setFillStyle(modeColor);

        // Delegate to panels
        this.metricCards.applyData({
            agents: m.agents, models: m.models, k8sPods: m.k8sPods,
            totalTasks: m.tasks.pending + m.tasks.inProgress + m.tasks.completed + m.tasks.failed,
            integrations: m.integrations, uptime: m.uptime,
        });
        this.gpuPanel.applyData({ gpuLoad: m.gpuLoad, gpuMemory: m.gpuMemory });
        this.systemPanel.applyData({ cpu: m.cpu, memory: m.memory, models: m.inference.models, chromaDbEmbeddings: m.inference.chromaDbEmbeddings });
        this.taskPanel.applyData({ tasks });
    }

    // ─── Demo mode ──────────────────────────────────────────────

    private enableDemoMode(): void {
        this.demoMode = true;
        this.simulation = new SimulationEngine();
        const blueColor = hslToHex(sampleAurora(0.55));
        this.modeLabel.setText('DEMO');
        this.modeLabel.setColor(hexToCSS(blueColor));
        this.statusDot.setFillStyle(blueColor);
        if (this.pollTimer) this.pollTimer.remove();
        this.applyDemoData();
    }

    private applyDemoData(): void {
        if (!this.simulation) return;
        this.metrics = this.simulation.getMetrics();
        this.applyMetricsToUI(this.simulation.getTasks() as any);
        this.behavioralPanel.applyData({
            behavioral: this.simulation.getBehavioral() as any,
            heartbeat: this.simulation.getHeartbeat() as any,
        });
        this.missionPanel.applyData({
            categories: this.simulation.getCategoryMetrics() as any,
            history: this.simulation.getMissionHistory() as any,
        });
    }

    private async postBehavioral(action: 'start' | 'stop' | 'single'): Promise<void> {
        if (!isLocalDev()) return; // No localhost calls on GH Pages
        try {
            const res = await fetch(`${LANDING_CONFIG.API_ENDPOINT}/api/behavioral/${action}`, { method: 'POST' });
            if (res.ok) this.time.delayedCall(500, () => this.fetchBehavioral());
        } catch { /* offline */ }
    }

    // ─── Shared helpers ─────────────────────────────────────────

    private drawGrid(w: number, h: number): void {
        const g = this.add.graphics();
        g.lineStyle(1, aurora.getBorderColor(), 0.04);
        for (let x = 0; x < w; x += 40) { g.moveTo(x, 0); g.lineTo(x, h); }
        for (let y = 0; y < h; y += 40) { g.moveTo(0, y); g.lineTo(w, y); }
        g.strokePath();
    }

    private createButton(x: number, y: number, label: string, callback: () => void): GameObjects.Container {
        const bg = this.add.rectangle(0, 0, 80, 24, aurora.getSurface(), aurora.getSurfaceAlpha())
            .setStrokeStyle(1, aurora.getBorderColor(), 0.4)
            .setInteractive({ useHandCursor: true });
        const text = this.add.text(0, 0, label, {
            fontFamily: FONTS.BODY, fontSize: '11px',
            color: hexToCSS(aurora.getBrandColors('slate').accent),
        }).setOrigin(0.5);
        const container = this.add.container(x + 40, y + 12, [bg, text]);
        bg.on('pointerover', () => bg.setFillStyle(aurora.getSurface(), 0.8)); // Hover stays more visible
        bg.on('pointerout', () => bg.setFillStyle(aurora.getSurface(), aurora.getSurfaceAlpha()));
        bg.on('pointerdown', callback);
        return container;
    }
}
