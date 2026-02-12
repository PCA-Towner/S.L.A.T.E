// Modified: 2026-02-14T04:00:00Z | Author: COPILOT | Change: Full rewrite — add behavioral loop engine panel with start/stop/single, VS Code heartbeat controls, mission categories, recent mission log
// Modified: 2026-02-13T04:00:00Z | Author: COPILOT | Change: Fix lifecycle for NavBar stop/launch re-entry + fade transitions
// Modified: 2026-02-11T22:00:00Z | Author: COPILOT | Change: Add ML inference metrics panel with model tok/s, ChromaDB stats, and inference health
// Modified: 2026-02-11T22:43:00-05:00 | Author: Gemini (Antigravity) | Change: Add SimulationEngine demo mode for GH Pages + mobile-responsive layout + genericized GPU labels
// NOTE: All AIs modifying this file must add a dated comment.
import { Scene, GameObjects } from 'phaser';
import { SLATE_TOKENS, LANDING_CONFIG, DASHBOARD_CONFIG } from '../config';
import { SimulationEngine } from '../systems/SimulationEngine';

// ─── Interfaces ─────────────────────────────────────────────────────────────

interface ModelMetric {
    name: string;
    tokPerSec: number;
    status: 'loaded' | 'idle' | 'error';
    gpu: number;
}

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

interface CategoryMetric {
    total: number;
    success: number;
    totalMs: number;
    avgMs: number;
    rate: string;
}

interface MissionResult {
    mission: string;
    category: string;
    durationMs: number;
    success: boolean;
    error?: string;
    timestamp?: string;
}

interface SystemMetrics {
    cpu: number;
    memory: number;
    gpuLoad: number[];
    gpuMemory: number[];
    uptime: number;
    mode: string;
    agents: number;
    models: number;
    tasks: { pending: number; inProgress: number; completed: number; failed: number };
    integrations: number;
    k8sPods: number;
    inference: {
        models: ModelMetric[];
        chromaDbEmbeddings: number;
        totalInferences: number;
        avgLatencyMs: number;
    };
}

interface TaskItem {
    id: string;
    title: string;
    status: string;
    agent?: string;
}

// ─── Dashboard Scene ────────────────────────────────────────────────────────

export class DashboardScene extends Scene {
    private elapsed = 0;
    private metrics: SystemMetrics;
    private behavioralStatus: BehavioralStatus | null = null;
    private heartbeat: HeartbeatData | null = null;
    private missionHistory: MissionResult[] = [];
    private categoryMetrics: Record<string, CategoryMetric> = {};

    // ── Demo mode (SimulationEngine) ──────────────────────────────
    private demoMode = false;
    private simulation: SimulationEngine | null = null;
    private demoUpdateTimer = 0;

    // System UI elements
    private statusDot!: GameObjects.Arc;
    private modeLabel!: GameObjects.Text;
    private metricsTexts: Map<string, GameObjects.Text> = new Map();
    private taskListTexts: GameObjects.Text[] = [];
    private gpuBars: GameObjects.Rectangle[] = [];
    private gpuBarBgs: GameObjects.Rectangle[] = [];
    private modelTexts: GameObjects.Text[] = [];
    private pollTimer!: Phaser.Time.TimerEvent;

    // Behavioral loop UI elements
    private loopStatusDot!: GameObjects.Arc;
    private loopStatusText!: GameObjects.Text;
    private loopMissionText!: GameObjects.Text;
    private loopStatsTexts: Map<string, GameObjects.Text> = new Map();
    private heartbeatPulse!: GameObjects.Arc;
    private heartbeatText!: GameObjects.Text;
    private categoryTexts: GameObjects.Text[] = [];
    private missionLogTexts: GameObjects.Text[] = [];
    private startBtn!: GameObjects.Container;
    private stopBtn!: GameObjects.Container;
    private refreshButton!: GameObjects.Container;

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
                chromaDbEmbeddings: 10398,
                totalInferences: 0,
                avgLatencyMs: 0,
            },
        };
    }

    create(): void {
        const { width, height } = this.scale;

        // Reset state for re-entry (NavBar stop/launch cycle)
        this.gpuBars = [];
        this.gpuBarBgs = [];
        this.taskListTexts = [];
        this.modelTexts = [];
        this.categoryTexts = [];
        this.missionLogTexts = [];
        this.metricsTexts.clear();
        this.loopStatsTexts.clear();

        // Fade in for smooth transition
        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 7, 13, 26);

        // Background grid (subtle)
        this.drawSubtleGrid(width, height);

        // ─── Header bar ─────────────────────────────────────────────────
        const headerY = 30;
        this.add.text(30, headerY, 'S.L.A.T.E.', {
            fontFamily: '"Segoe UI", system-ui, sans-serif',
            fontSize: '24px', fontStyle: 'bold',
            color: '#B85A3C',
        });
        this.add.text(170, headerY + 6, 'COMMAND CENTER', {
            fontFamily: '"Segoe UI", system-ui, sans-serif',
            fontSize: '12px', color: '#78716C', letterSpacing: 4,
        });

        // Status indicator dot
        this.statusDot = this.add.circle(width - 120, headerY + 8, 5, SLATE_TOKENS.JEWEL_ACTIVE);
        this.modeLabel = this.add.text(width - 108, headerY + 1, 'NORMAL', {
            fontFamily: '"Courier New", monospace',
            fontSize: '12px', color: '#22C55E',
        });

        // Refresh button
        this.createButton(width - 210, headerY - 6, '↻ Refresh', () => {
            this.fetchAll();
        });

        // ─── Metric cards row ───────────────────────────────────────────
        const cardsY = 64;
        const cardW = (width - 80) / 6;
        this.createMetricCard(30, cardsY, cardW - 8, 'AGENTS', '8', 'agents');
        this.createMetricCard(30 + cardW, cardsY, cardW - 8, 'MODELS', '11', 'models');
        this.createMetricCard(30 + cardW * 2, cardsY, cardW - 8, 'K8s PODS', '9/9', 'k8sPods');
        this.createMetricCard(30 + cardW * 3, cardsY, cardW - 8, 'TASKS', '0', 'totalTasks');
        this.createMetricCard(30 + cardW * 4, cardsY, cardW - 8, 'INTEGRATIONS', '11', 'integrations');
        this.createMetricCard(30 + cardW * 5, cardsY, cardW - 8, 'UPTIME', '0h', 'uptime');

        // ─── Row 2: Behavioral Loop Engine (left) + GPU Status (right) ──
        const row2Y = 120;
        const engineW = Math.floor(width * 0.55);
        const gpuW = width - engineW - 50;

        this.createPanel(30, row2Y, engineW, 200, '⚙ BEHAVIORAL LOOP ENGINE');
        this.createBehavioralPanel(30, row2Y, engineW);

        this.createPanel(engineW + 40, row2Y, gpuW, 200, 'GPU STATUS');
        this.createGpuBars(engineW + 55, row2Y + 35, gpuW - 30);

        // ─── Row 3: Mission Categories | Task Queue | Agent Roster ──────
        const row3Y = 335;
        const col1W = Math.floor(width * 0.28);
        const col2W = Math.floor(width * 0.35);
        const col3W = width - col1W - col2W - 70;

        this.createPanel(30, row3Y, col1W, 175, '◉ MISSION CATEGORIES');
        this.createCategoryPanel(45, row3Y + 32);

        this.createPanel(40 + col1W, row3Y, col2W, 175, 'TASK QUEUE');
        this.createTaskList(55 + col1W, row3Y + 32, col2W - 30);

        this.createPanel(50 + col1W + col2W, row3Y, col3W, 175, 'AGENT ROSTER');
        this.createAgentRoster(65 + col1W + col2W, row3Y + 32, col3W - 30);

        // ─── Row 4: System | ML Inference | Recent Missions ─────────────
        const row4Y = 525;
        const sysW = Math.floor(width * 0.25);
        const mlW = Math.floor(width * 0.35);
        const logW = width - sysW - mlW - 70;

        this.createPanel(30, row4Y, sysW, 75, 'SYSTEM');
        this.createSystemBar(45, row4Y + 38, sysW - 30);

        this.createPanel(40 + sysW, row4Y, mlW, 75, 'ML INFERENCE');
        this.createModelMetrics(55 + sysW, row4Y + 35, mlW - 30);

        this.createPanel(50 + sysW + mlW, row4Y, logW, 75, '⏱ RECENT MISSIONS');
        this.createMissionLog(65 + sysW + mlW, row4Y + 32, logW - 30);

        // ─── Footer ────────────────────────────────────────────────────
        this.add.text(width / 2, height - 18, 'S.L.A.T.E. v3.0.0 — Behavioral Loop Engine — 127.0.0.1', {
            fontFamily: '"Courier New", monospace',
            fontSize: '10px', color: '#4B5563', align: 'center',
        }).setOrigin(0.5);

        // ─── Resize + Polling ──────────────────────────────────────────
        this.scale.on('resize', () => this.scene.restart());
        this.fetchAll();
        this.pollTimer = this.time.addEvent({
            delay: 3000, loop: true,
            callback: () => this.fetchAll(),
        });
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;

        // Pulse system status dot
        const pulse = Math.sin(this.elapsed * 2) * 0.3 + 0.7;
        this.statusDot.setAlpha(pulse);

        // ── Demo mode: tick simulation and refresh UI ─────────────
        if (this.demoMode && this.simulation) {
            this.simulation.tick(delta / 1000);
            this.demoUpdateTimer += delta / 1000;
            if (this.demoUpdateTimer >= 2.0) {
                this.demoUpdateTimer = 0;
                this.applyDemoData();
            }
        }

        // Pulse heartbeat indicator when engine is running
        if (this.heartbeatPulse) {
            const isActive = this.behavioralStatus?.status === 'running'
                && this.behavioralStatus?.process_alive;
            if (isActive) {
                const hbPulse = Math.sin(this.elapsed * 4) * 0.4 + 0.6;
                this.heartbeatPulse.setAlpha(hbPulse);
                this.heartbeatPulse.setFillStyle(SLATE_TOKENS.JEWEL_ACTIVE);
            } else {
                this.heartbeatPulse.setAlpha(0.3);
                this.heartbeatPulse.setFillStyle(SLATE_TOKENS.JEWEL_INACTIVE);
            }
        }

        // Pulse loop status dot when running
        if (this.loopStatusDot) {
            const isRunning = this.behavioralStatus?.status === 'running'
                && this.behavioralStatus?.process_alive;
            if (isRunning) {
                const lp = Math.sin(this.elapsed * 3) * 0.3 + 0.7;
                this.loopStatusDot.setAlpha(lp);
            }
        }
    }

    // ═══════════════════════════════════════════════════════════════════
    //  BEHAVIORAL LOOP ENGINE PANEL
    // ═══════════════════════════════════════════════════════════════════

    private createBehavioralPanel(panelX: number, panelY: number, panelW: number): void {
        const x = panelX + 15;
        const y = panelY + 30;

        // ── Status row ──────────────────────────────────────────────
        this.loopStatusDot = this.add.circle(x + 6, y + 8, 6, SLATE_TOKENS.JEWEL_INACTIVE);
        this.loopStatusText = this.add.text(x + 18, y, 'STOPPED', {
            fontFamily: '"Courier New", monospace',
            fontSize: '13px', fontStyle: 'bold', color: '#6B7280',
        });
        this.loopMissionText = this.add.text(x + 18, y + 18, 'No active mission', {
            fontFamily: '"Segoe UI", system-ui, sans-serif',
            fontSize: '10px', color: '#78716C',
        });

        // ── Control buttons (START / STOP / SINGLE) ─────────────────
        const btnX = x + panelW * 0.42;
        const btnY = y - 4;
        this.startBtn = this.createEngineButton(btnX, btnY, '▶ START', 0x1A4D2E, 0x22C55E,
            () => this.postBehavioral('start'));
        this.stopBtn = this.createEngineButton(btnX + 100, btnY, '■ STOP', 0x4D1A1A, 0xC47070,
            () => this.postBehavioral('stop'));
        this.createEngineButton(btnX + 200, btnY, '▷ SINGLE', 0x1A3D4D, 0x98C1D9,
            () => this.postBehavioral('single'));

        // ── VS Code heartbeat commands ──────────────────────────────
        const cmdY = y + 38;
        this.add.text(x, cmdY, 'VS CODE', {
            fontFamily: '"Courier New", monospace',
            fontSize: '8px', color: '#4B5563', letterSpacing: 2,
        });
        this.createVsCodeButton(x + 60, cmdY - 4, '♥ Heartbeat Status', 'slate.heartbeatStatus');
        this.createVsCodeButton(x + 200, cmdY - 4, '🛡 Arm Monitor', 'slate.heartbeatArm');
        this.createVsCodeButton(x + 330, cmdY - 4, '⊘ Disarm', 'slate.heartbeatDisarm');

        // ── Heartbeat indicator ─────────────────────────────────────
        const hbY = y + 58;
        this.heartbeatPulse = this.add.circle(x + 6, hbY + 6, 5, SLATE_TOKENS.JEWEL_INACTIVE, 0.3);
        this.heartbeatText = this.add.text(x + 18, hbY - 2, 'Heartbeat: Waiting...', {
            fontFamily: '"Courier New", monospace',
            fontSize: '10px', color: '#6B7280',
        });

        // ── Stats grid (MISSIONS / SUCCESS / AVG TIME / RUNTIME) ────
        const statsY = y + 80;
        const statsSpacing = (panelW - 30) / 4;
        const statDefs = [
            { key: 'attempted', label: 'MISSIONS', initial: '0' },
            { key: 'successRate', label: 'SUCCESS', initial: 'N/A' },
            { key: 'avgMs', label: 'AVG TIME', initial: '—' },
            { key: 'runtime', label: 'RUNTIME', initial: '0s' },
        ];
        for (let i = 0; i < statDefs.length; i++) {
            const sx = x + i * statsSpacing;
            this.add.text(sx, statsY, statDefs[i].label, {
                fontFamily: '"Courier New", monospace',
                fontSize: '8px', color: '#4B5563', letterSpacing: 1,
            });
            const valText = this.add.text(sx, statsY + 14, statDefs[i].initial, {
                fontFamily: '"Segoe UI", system-ui, sans-serif',
                fontSize: '16px', fontStyle: 'bold', color: '#E7E0D8',
            });
            this.loopStatsTexts.set(statDefs[i].key, valText);
        }

        // ── Recovery counters + PID ─────────────────────────────────
        const recY = statsY + 40;
        this.add.text(x, recY, 'RECOVERIES', {
            fontFamily: '"Courier New", monospace',
            fontSize: '8px', color: '#4B5563', letterSpacing: 1,
        });
        const freezeText = this.add.text(x + 90, recY, 'Freezes: 0', {
            fontFamily: '"Courier New", monospace', fontSize: '10px', color: '#D4A054',
        });
        this.loopStatsTexts.set('freezes', freezeText);

        const faultText = this.add.text(x + 190, recY, 'Faults: 0', {
            fontFamily: '"Courier New", monospace', fontSize: '10px', color: '#C47070',
        });
        this.loopStatsTexts.set('faults', faultText);

        const pidText = this.add.text(x + 290, recY, 'PID: —', {
            fontFamily: '"Courier New", monospace', fontSize: '10px', color: '#78716C',
        });
        this.loopStatsTexts.set('pid', pidText);
    }

    // ─── Engine Button Factory ──────────────────────────────────────────

    private createEngineButton(
        x: number, y: number, label: string,
        bgColor: number, textColor: number, callback: () => void
    ): GameObjects.Container {
        const bg = this.add.rectangle(0, 0, 90, 24, bgColor, 0.7)
            .setStrokeStyle(1, textColor, 0.5)
            .setInteractive({ useHandCursor: true });
        const text = this.add.text(0, 0, label, {
            fontFamily: '"Segoe UI", system-ui, sans-serif',
            fontSize: '11px', fontStyle: 'bold',
            color: `#${textColor.toString(16).padStart(6, '0')}`,
        }).setOrigin(0.5);
        const container = this.add.container(x + 45, y + 12, [bg, text]);
        bg.on('pointerover', () => { bg.setAlpha(1); bg.setStrokeStyle(2, textColor, 0.8); });
        bg.on('pointerout', () => { bg.setAlpha(0.7); bg.setStrokeStyle(1, textColor, 0.5); });
        bg.on('pointerdown', () => {
            this.tweens.add({
                targets: container, scaleX: 0.95, scaleY: 0.95,
                duration: 80, yoyo: true,
            });
            callback();
        });
        return container;
    }

    // ─── VS Code Command Button ────────────────────────────────────────

    private createVsCodeButton(
        x: number, y: number, label: string, _command: string
    ): GameObjects.Container {
        const bg = this.add.rectangle(0, 0, 120, 20, 0x1E1E2E, 0.6)
            .setStrokeStyle(1, 0x569CD6, 0.3)
            .setInteractive({ useHandCursor: true });
        const icon = this.add.text(-52, 0, '⌘', {
            fontFamily: '"Segoe UI Symbol", sans-serif',
            fontSize: '10px', color: '#569CD6',
        }).setOrigin(0, 0.5);
        const text = this.add.text(-40, 0, label, {
            fontFamily: '"Segoe UI", system-ui, sans-serif',
            fontSize: '9px', color: '#9CDCFE',
        }).setOrigin(0, 0.5);
        const container = this.add.container(x + 60, y + 10, [bg, icon, text]);

        bg.on('pointerover', () => {
            bg.setFillStyle(0x264F78, 0.5);
            bg.setStrokeStyle(1, 0x569CD6, 0.6);
        });
        bg.on('pointerout', () => {
            bg.setFillStyle(0x1E1E2E, 0.6);
            bg.setStrokeStyle(1, 0x569CD6, 0.3);
        });
        bg.on('pointerdown', () => {
            this.tweens.add({
                targets: container, scaleX: 0.95, scaleY: 0.95,
                duration: 60, yoyo: true,
            });
            text.setColor('#DCDCAA');
            this.time.delayedCall(300, () => text.setColor('#9CDCFE'));
            // Ping the behavioral API to confirm connectivity
            fetch(`${LANDING_CONFIG.API_ENDPOINT}/api/behavioral/status`)
                .catch(() => { /* offline — visual feedback only */ });
        });
        return container;
    }

    // ═══════════════════════════════════════════════════════════════════
    //  MISSION CATEGORIES PANEL
    // ═══════════════════════════════════════════════════════════════════

    private createCategoryPanel(x: number, y: number): void {
        const categories = [
            'stability', 'execution', 'infrastructure',
            'security', 'alignment', 'cicd',
        ];
        const catColors: Record<string, number> = {
            stability: 0x22C55E, execution: 0x3B82F6, infrastructure: 0xD4A054,
            security: 0xC47070, alignment: 0x9333EA, cicd: 0x98C1D9,
        };
        for (let i = 0; i < categories.length; i++) {
            const cy = y + i * 22;
            const cat = categories[i];
            this.add.circle(x + 4, cy + 6, 3, catColors[cat] ?? 0x6B7280, 0.8);
            const text = this.add.text(x + 14, cy, `${cat.toUpperCase()}: —`, {
                fontFamily: '"Courier New", monospace',
                fontSize: '10px', color: '#98C1D9',
            });
            this.categoryTexts.push(text);
        }
    }

    // ═══════════════════════════════════════════════════════════════════
    //  RECENT MISSIONS LOG
    // ═══════════════════════════════════════════════════════════════════

    private createMissionLog(x: number, y: number, w: number): void {
        for (let i = 0; i < 3; i++) {
            const text = this.add.text(x, y + i * 14, '—', {
                fontFamily: '"Courier New", monospace',
                fontSize: '9px', color: '#6B7280',
                wordWrap: { width: w, useAdvancedWrap: true },
            });
            this.missionLogTexts.push(text);
        }
    }

    // ═══════════════════════════════════════════════════════════════════
    //  ORIGINAL UI BUILDERS (grid, panel, cards, GPU, agents, tasks, …)
    // ═══════════════════════════════════════════════════════════════════

    private drawSubtleGrid(w: number, h: number): void {
        const g = this.add.graphics();
        g.lineStyle(1, SLATE_TOKENS.GRID_LINE, 0.04);
        for (let x = 0; x < w; x += 40) { g.moveTo(x, 0); g.lineTo(x, h); }
        for (let y = 0; y < h; y += 40) { g.moveTo(0, y); g.lineTo(w, y); }
        g.strokePath();
    }

    private createPanel(x: number, y: number, w: number, h: number, title: string): void {
        this.add.rectangle(x + w / 2, y + h / 2, w, h, 0x0F1923, 0.8)
            .setStrokeStyle(1, SLATE_TOKENS.BLUEPRINT_GRID, 0.3);
        this.add.text(x + 15, y + 8, title, {
            fontFamily: '"Courier New", monospace',
            fontSize: '10px', color: '#78716C', letterSpacing: 2,
        });
    }

    private createMetricCard(
        x: number, y: number, w: number,
        label: string, value: string, key: string
    ): void {
        this.add.rectangle(x + w / 2, y + 22, w, 44, 0x0F1923, 0.8)
            .setStrokeStyle(1, SLATE_TOKENS.BLUEPRINT_GRID, 0.2);
        this.add.text(x + w / 2, y + 6, label, {
            fontFamily: '"Courier New", monospace',
            fontSize: '8px', color: '#78716C', letterSpacing: 2, align: 'center',
        }).setOrigin(0.5, 0);
        const valText = this.add.text(x + w / 2, y + 22, value, {
            fontFamily: '"Segoe UI", system-ui, sans-serif',
            fontSize: '18px', fontStyle: 'bold', color: '#E7E0D8', align: 'center',
        }).setOrigin(0.5, 0);
        this.metricsTexts.set(key, valText);
    }

    private createGpuBars(x: number, y: number, w: number): void {
        const gpuNames = this.demoMode
            ? ['GPU 0 — Accelerator A', 'GPU 1 — Accelerator B']
            : ['GPU 0 — RTX 5070 Ti', 'GPU 1 — RTX 5070 Ti'];
        for (let i = 0; i < 2; i++) {
            const by = y + i * 72;
            this.add.text(x, by, gpuNames[i], {
                fontFamily: '"Segoe UI", system-ui, sans-serif',
                fontSize: '11px', color: '#98C1D9',
            });

            // Load bar
            this.add.text(x, by + 18, 'LOAD', {
                fontFamily: '"Courier New", monospace', fontSize: '8px', color: '#78716C',
            });
            const barW = w - 70;
            this.add.rectangle(x + 40 + barW / 2, by + 22, barW, 12, 0x1A1A2E)
                .setStrokeStyle(1, SLATE_TOKENS.BLUEPRINT_GRID, 0.3);
            this.gpuBarBgs.push(this.add.rectangle(0, 0, 0, 0));
            const loadBar = this.add.rectangle(x + 40, by + 22, 0, 10, SLATE_TOKENS.JEWEL_ACTIVE)
                .setOrigin(0, 0.5);
            this.gpuBars.push(loadBar);

            // VRAM bar
            this.add.text(x, by + 38, 'VRAM', {
                fontFamily: '"Courier New", monospace', fontSize: '8px', color: '#78716C',
            });
            this.add.rectangle(x + 40 + barW / 2, by + 42, barW, 12, 0x1A1A2E)
                .setStrokeStyle(1, SLATE_TOKENS.BLUEPRINT_GRID, 0.3);
            this.gpuBarBgs.push(this.add.rectangle(0, 0, 0, 0));
            const vramBar = this.add.rectangle(x + 40, by + 42, 0, 10, SLATE_TOKENS.JEWEL_PENDING)
                .setOrigin(0, 0.5);
            this.gpuBars.push(vramBar);
        }
    }

    private createAgentRoster(x: number, y: number, w: number): void {
        const agents = LANDING_CONFIG.AGENTS;
        for (let i = 0; i < agents.length; i++) {
            const ay = y + i * 18;
            this.add.circle(x + 5, ay + 5, 3, agents[i].color, 0.9);
            this.add.text(x + 14, ay - 1, agents[i].name, {
                fontFamily: '"Segoe UI", system-ui, sans-serif',
                fontSize: '10px', color: '#E7E0D8',
            });
            this.add.text(x + w, ay - 1, agents[i].role, {
                fontFamily: '"Courier New", monospace',
                fontSize: '9px', color: '#78716C',
            }).setOrigin(1, 0);
        }
    }

    private createTaskList(x: number, y: number, w: number): void {
        for (let i = 0; i < 7; i++) {
            const ty = y + i * 20;
            const text = this.add.text(x, ty, '—', {
                fontFamily: '"Segoe UI", system-ui, sans-serif',
                fontSize: '10px', color: '#6B7280',
                wordWrap: { width: w, useAdvancedWrap: true },
            });
            this.taskListTexts.push(text);
        }
    }

    private createSystemBar(x: number, y: number, w: number): void {
        const items = ['CPU', 'RAM', 'DISK', 'NET'];
        const spacing = w / items.length;
        for (let i = 0; i < items.length; i++) {
            const ix = x + i * spacing;
            this.add.text(ix, y - 10, items[i], {
                fontFamily: '"Courier New", monospace', fontSize: '8px', color: '#78716C',
            });
            const valText = this.add.text(ix + 32, y - 10, '—', {
                fontFamily: '"Segoe UI", system-ui, sans-serif',
                fontSize: '10px', color: '#E7E0D8',
            });
            this.metricsTexts.set(`sys_${items[i].toLowerCase()}`, valText);
        }
    }

    private createButton(
        x: number, y: number, label: string, callback: () => void
    ): GameObjects.Container {
        const bg = this.add.rectangle(0, 0, 80, 24, 0x1B3A4B, 0.6)
            .setStrokeStyle(1, SLATE_TOKENS.BLUEPRINT_ACCENT, 0.4)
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

    private createModelMetrics(x: number, y: number, w: number): void {
        const models = this.metrics.inference.models;
        const spacing = w / Math.max(models.length + 1, 4);
        for (let i = 0; i < models.length; i++) {
            const mx = x + i * spacing;
            const statusColor = models[i].status === 'loaded' ? '#22C55E' :
                models[i].status === 'idle' ? '#D4A054' : '#C47070';
            const mt = this.add.text(mx, y, `${models[i].name}\n${models[i].tokPerSec} tok/s`, {
                fontFamily: '"Courier New", monospace',
                fontSize: '9px', color: statusColor, lineSpacing: 2,
            });
            this.modelTexts.push(mt);
        }
        const chromaText = this.add.text(x + models.length * spacing, y,
            `ChromaDB\n${this.metrics.inference.chromaDbEmbeddings.toLocaleString()}`, {
            fontFamily: '"Courier New", monospace',
            fontSize: '9px', color: '#98C1D9', lineSpacing: 2,
        });
        this.metricsTexts.set('chromadb', chromaText);
    }

    // ═══════════════════════════════════════════════════════════════════
    //  BEHAVIORAL LOOP API CALLS
    // ═══════════════════════════════════════════════════════════════════

    private async postBehavioral(action: 'start' | 'stop' | 'single'): Promise<void> {
        try {
            const url = `${LANDING_CONFIG.API_ENDPOINT}/api/behavioral/${action}`;
            const res = await fetch(url, { method: 'POST' });
            if (res.ok) {
                // Refresh status after a short delay to let the engine spin up/down
                this.time.delayedCall(500, () => this.fetchBehavioralStatus());
            }
        } catch {
            // API offline — no-op
        }
    }

    // ═══════════════════════════════════════════════════════════════════
    //  DATA FETCHING (status, metrics, heartbeat, system)
    // ═══════════════════════════════════════════════════════════════════

    private async fetchAll(): Promise<void> {
        await Promise.all([
            this.fetchMetrics(),
            this.fetchBehavioralStatus(),
            this.fetchBehavioralMetrics(),
            this.fetchHeartbeat(),
        ]);
    }

    private async fetchBehavioralStatus(): Promise<void> {
        try {
            const res = await fetch(
                `${LANDING_CONFIG.API_ENDPOINT}/api/behavioral/status`,
                { signal: AbortSignal.timeout(3000) }
            );
            if (res.ok) {
                this.behavioralStatus = await res.json();
                this.updateBehavioralUI();
            }
        } catch { /* offline */ }
    }

    private async fetchBehavioralMetrics(): Promise<void> {
        try {
            const res = await fetch(
                `${LANDING_CONFIG.API_ENDPOINT}/api/behavioral/metrics`,
                { signal: AbortSignal.timeout(3000) }
            );
            if (res.ok) {
                const data = await res.json();
                this.missionHistory = data.missionResults ?? [];
                this.categoryMetrics = data.categories ?? {};
                this.updateCategoryUI();
                this.updateMissionLogUI();
            }
        } catch { /* offline */ }
    }

    private async fetchHeartbeat(): Promise<void> {
        try {
            const res = await fetch(
                `${LANDING_CONFIG.API_ENDPOINT}/api/behavioral/heartbeat`,
                { signal: AbortSignal.timeout(2000) }
            );
            if (res.ok) {
                this.heartbeat = await res.json();
                this.updateHeartbeatUI();
            }
        } catch { /* offline */ }
    }

    private async fetchMetrics(): Promise<void> {
        try {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 3000);

            const [statusRes, workflowRes] = await Promise.all([
                fetch(`${LANDING_CONFIG.API_ENDPOINT}/api/status`,
                    { signal: controller.signal }).catch(() => null),
                fetch(`${LANDING_CONFIG.API_ENDPOINT}/api/tasks`,
                    { signal: controller.signal }).catch(() => null),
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
                    if (data.inference.models) {
                        this.metrics.inference.models = data.inference.models;
                    }
                    this.metrics.inference.chromaDbEmbeddings =
                        data.inference.chromadb_embeddings ?? data.chromadb_embeddings ?? 10398;
                    this.metrics.inference.totalInferences =
                        data.inference.total_inferences ?? 0;
                    this.metrics.inference.avgLatencyMs =
                        data.inference.avg_latency_ms ?? 0;
                }
            }

            if (workflowRes?.ok) {
                const data = await workflowRes.json();
                const tasks: TaskItem[] = data.tasks ?? [];
                this.updateTaskList(tasks);
                this.metrics.tasks = {
                    pending: tasks.filter(t => t.status === 'pending').length,
                    inProgress: tasks.filter(
                        t => t.status === 'in_progress' || t.status === 'in-progress'
                    ).length,
                    completed: tasks.filter(t => t.status === 'completed').length,
                    failed: tasks.filter(t => t.status === 'failed').length,
                };
            }

            this.updateSystemUI();
        } catch {
            // API unreachable — activate demo mode with simulated data
            if (!this.demoMode) {
                this.enableDemoMode();
            }
        }
    }

    // ═══════════════════════════════════════════════════════════════════
    //  DEMO MODE (Simulation Engine)
    // ═══════════════════════════════════════════════════════════════════

    private enableDemoMode(): void {
        this.demoMode = true;
        this.simulation = new SimulationEngine();

        // Update mode label to DEMO (blue)
        this.modeLabel.setText('DEMO');
        this.modeLabel.setColor('#3B82F6');
        this.statusDot.setFillStyle(0x3B82F6);

        // Stop live polling — simulation drives UI now
        if (this.pollTimer) this.pollTimer.remove();

        // Initial population
        this.applyDemoData();
    }

    private applyDemoData(): void {
        if (!this.simulation) return;

        // Metrics
        const m = this.simulation.getMetrics();
        this.metrics = m;
        this.updateSystemUI();

        // Behavioral
        this.behavioralStatus = this.simulation.getBehavioral() as any;
        this.updateBehavioralUI();

        // Heartbeat
        this.heartbeat = this.simulation.getHeartbeat() as any;
        this.updateHeartbeatUI();

        // Tasks
        const tasks = this.simulation.getTasks();
        this.updateTaskList(tasks as any);

        // Mission categories
        this.categoryMetrics = this.simulation.getCategoryMetrics() as any;
        this.updateCategoryUI();

        // Mission log
        this.missionHistory = this.simulation.getMissionHistory() as any;
        this.updateMissionLogUI();
    }

    // ═══════════════════════════════════════════════════════════════════
    //  UI UPDATE METHODS
    // ═══════════════════════════════════════════════════════════════════

    private updateBehavioralUI(): void {
        const s = this.behavioralStatus;
        if (!s) return;

        const isRunning = s.status === 'running' && s.process_alive;

        // Status indicator
        this.loopStatusDot.setFillStyle(
            isRunning ? SLATE_TOKENS.JEWEL_ACTIVE : SLATE_TOKENS.JEWEL_INACTIVE
        );
        this.loopStatusText.setText(isRunning ? 'RUNNING' : s.status.toUpperCase());
        this.loopStatusText.setColor(isRunning ? '#22C55E' : '#C47070');

        // Current mission
        this.loopMissionText.setText(
            s.current_mission ? `Mission: ${s.current_mission}` : 'No active mission'
        );
        this.loopMissionText.setColor(s.current_mission ? '#98C1D9' : '#78716C');

        // Stats
        this.loopStatsTexts.get('attempted')?.setText(String(s.missions_attempted));
        this.loopStatsTexts.get('successRate')?.setText(s.success_rate);
        this.loopStatsTexts.get('avgMs')?.setText(s.avg_mission_ms);
        this.loopStatsTexts.get('runtime')?.setText(s.total_runtime_sec);

        // Recoveries + PID
        this.loopStatsTexts.get('freezes')?.setText(`Freezes: ${s.freezes_recovered}`);
        this.loopStatsTexts.get('faults')?.setText(`Faults: ${s.faults_recovered}`);
        this.loopStatsTexts.get('pid')?.setText(`PID: ${s.pid ?? '—'}`);

        // Dim START when running, dim STOP when stopped
        if (this.startBtn) this.startBtn.setAlpha(isRunning ? 0.3 : 1.0);
        if (this.stopBtn) this.stopBtn.setAlpha(isRunning ? 1.0 : 0.3);
    }

    private updateHeartbeatUI(): void {
        const hb = this.heartbeat;
        if (!hb) return;

        const isActive = hb.status === 'active' || hb.active;
        this.heartbeatPulse.setFillStyle(
            isActive ? SLATE_TOKENS.JEWEL_ACTIVE : SLATE_TOKENS.JEWEL_INACTIVE
        );
        this.heartbeatPulse.setAlpha(isActive ? 0.8 : 0.3);

        if (isActive && hb.lastPulse) {
            const ago = this.timeAgo(hb.lastPulse);
            this.heartbeatText.setText(
                `♥ Heartbeat: ${ago} ago | Missions: ${hb.missionsRun ?? 0}`
            );
            this.heartbeatText.setColor('#22C55E');
        } else {
            this.heartbeatText.setText('♥ Heartbeat: Inactive');
            this.heartbeatText.setColor('#6B7280');
        }
    }

    private updateCategoryUI(): void {
        const categories = [
            'stability', 'execution', 'infrastructure',
            'security', 'alignment', 'cicd',
        ];
        for (let i = 0; i < categories.length && i < this.categoryTexts.length; i++) {
            const cat = categories[i];
            const data = this.categoryMetrics[cat];
            if (data) {
                this.categoryTexts[i].setText(
                    `${cat.toUpperCase()}: ${data.success}/${data.total} ` +
                    `(${data.rate}) avg ${data.avgMs?.toFixed(0) ?? '?'}ms`
                );
                const rate = data.total > 0 ? data.success / data.total : 0;
                this.categoryTexts[i].setColor(
                    rate >= 0.8 ? '#22C55E' : rate >= 0.5 ? '#D4A054' : '#C47070'
                );
            } else {
                this.categoryTexts[i].setText(`${cat.toUpperCase()}: —`);
                this.categoryTexts[i].setColor('#6B7280');
            }
        }
    }

    private updateMissionLogUI(): void {
        const recent = this.missionHistory.slice(-3).reverse();
        for (let i = 0; i < this.missionLogTexts.length; i++) {
            if (i < recent.length) {
                const m = recent[i];
                const icon = m.success ? '✓' : '✕';
                const color = m.success ? '#22C55E' : '#C47070';
                const name = (m.mission ?? '').substring(0, 28);
                this.missionLogTexts[i].setText(
                    `${icon} ${name} (${m.durationMs?.toFixed(0) ?? '?'}ms)`
                );
                this.missionLogTexts[i].setColor(color);
            } else {
                this.missionLogTexts[i].setText('');
            }
        }
    }

    private updateSystemUI(): void {
        const m = this.metrics;
        const { width } = this.scale;

        // Mode
        this.modeLabel.setText(m.mode);
        const modeColor = m.mode === 'NORMAL' ? '#22C55E' :
            m.mode === 'DEGRADED' ? '#D4A054' : '#C47070';
        this.modeLabel.setColor(modeColor);
        this.statusDot.setFillStyle(
            m.mode === 'NORMAL' ? SLATE_TOKENS.JEWEL_ACTIVE :
                m.mode === 'DEGRADED' ? SLATE_TOKENS.JEWEL_PENDING :
                    SLATE_TOKENS.JEWEL_ERROR
        );

        // Metric cards
        this.metricsTexts.get('agents')?.setText(String(m.agents));
        this.metricsTexts.get('models')?.setText(String(m.models));
        this.metricsTexts.get('k8sPods')?.setText(`${m.k8sPods}/9`);
        this.metricsTexts.get('totalTasks')?.setText(
            String(m.tasks.pending + m.tasks.inProgress +
                m.tasks.completed + m.tasks.failed)
        );
        this.metricsTexts.get('integrations')?.setText(String(m.integrations));
        this.metricsTexts.get('uptime')?.setText(`${Math.round(m.uptime)}h`);

        // GPU bars
        const engineW = Math.floor(width * 0.55);
        const gpuBarMaxW = (width - engineW - 50) - 100;
        for (let i = 0; i < 2; i++) {
            const loadBar = this.gpuBars[i * 2];
            const vramBar = this.gpuBars[i * 2 + 1];
            if (loadBar) loadBar.setSize(
                gpuBarMaxW * (m.gpuLoad[i] ?? 0) / 100, 10
            );
            if (vramBar) vramBar.setSize(
                gpuBarMaxW * (m.gpuMemory[i] ?? 0) / 100, 10
            );
        }

        // System bar
        this.metricsTexts.get('sys_cpu')?.setText(`${Math.round(m.cpu)}%`);
        this.metricsTexts.get('sys_ram')?.setText(`${Math.round(m.memory)}%`);
        this.metricsTexts.get('sys_disk')?.setText('—');
        this.metricsTexts.get('sys_net')?.setText('127.0.0.1');

        // ML inference
        for (let i = 0; i < this.modelTexts.length &&
            i < m.inference.models.length; i++) {
            const model = m.inference.models[i];
            const statusColor = model.status === 'loaded' ? '#22C55E' :
                model.status === 'idle' ? '#D4A054' : '#C47070';
            this.modelTexts[i].setText(
                `${model.name}\n${model.tokPerSec} tok/s`
            );
            this.modelTexts[i].setColor(statusColor);
        }
        this.metricsTexts.get('chromadb')?.setText(
            `ChromaDB\n${m.inference.chromaDbEmbeddings.toLocaleString()}`
        );
    }

    private updateTaskList(tasks: TaskItem[]): void {
        const statusIcon: Record<string, string> = {
            pending: '○', in_progress: '◐', 'in-progress': '◐',
            completed: '●', failed: '✕',
        };
        const statusColor: Record<string, string> = {
            pending: '#D4A054', in_progress: '#98C1D9', 'in-progress': '#98C1D9',
            completed: '#22C55E', failed: '#C47070',
        };
        for (let i = 0; i < this.taskListTexts.length; i++) {
            if (i < tasks.length) {
                const t = tasks[i];
                const icon = statusIcon[t.status] ?? '○';
                const color = statusColor[t.status] ?? '#6B7280';
                this.taskListTexts[i].setText(
                    `${icon} ${t.title.substring(0, 30)}`
                );
                this.taskListTexts[i].setColor(color);
            } else {
                this.taskListTexts[i].setText('');
            }
        }
    }

    // ─── Utilities ──────────────────────────────────────────────────────

    private timeAgo(isoString: string): string {
        try {
            const diff = Date.now() - new Date(isoString).getTime();
            const secs = Math.floor(diff / 1000);
            if (secs < 60) return `${secs}s`;
            if (secs < 3600) return `${Math.floor(secs / 60)}m`;
            return `${Math.floor(secs / 3600)}h`;
        } catch {
            return '?';
        }
    }
}
