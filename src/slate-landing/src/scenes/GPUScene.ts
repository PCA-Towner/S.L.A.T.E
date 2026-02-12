// Modified: 2026-02-13T04:00:00Z | Author: COPILOT | Change: Fix lifecycle for NavBar re-entry + nav-switch events + fade transitions
import { Scene, GameObjects } from 'phaser';
import { SLATE_TOKENS, LANDING_CONFIG, DASHBOARD_CONFIG } from '../config';

interface GpuData {
    name: string;
    load: number;
    memoryUsed: number;
    memoryTotal: number;
    temperature: number;
    fanSpeed: number;
    clockSpeed: number;
    powerDraw: number;
    role: string;
    models: string[];
}

export class GPUScene extends Scene {
    private elapsed = 0;
    private gpus: GpuData[] = [];
    private gpuPanels: Map<number, {
        loadBar: GameObjects.Rectangle;
        memBar: GameObjects.Rectangle;
        tempText: GameObjects.Text;
        loadText: GameObjects.Text;
        memText: GameObjects.Text;
        powerText: GameObjects.Text;
        modelTexts: GameObjects.Text[];
    }> = new Map();
    private historyPoints: number[][] = [[], []];
    private historyGraphics!: GameObjects.Graphics;

    constructor() {
        super('GPUScene');
    }

    create(): void {
        const { width, height } = this.scale;

        // Reset state for re-entry (NavBar stop/launch cycle)
        this.gpuPanels.clear();

        // Fade in for smooth transition
        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 7, 13, 26);

        // Header
        this.add.text(30, 20, '← GPU MONITOR', {
            fontFamily: '"Segoe UI", system-ui, sans-serif',
            fontSize: '18px', fontStyle: 'bold', color: '#B85A3C',
        }).setInteractive({ useHandCursor: true }).on('pointerdown', () => {
            this.game.events.emit('nav-switch', 0);
        });

        this.add.text(30, 48, '2× NVIDIA GeForce RTX 5070 Ti  ·  32 GB GDDR7  ·  Blackwell', {
            fontFamily: '"Courier New", monospace', fontSize: '11px', color: '#78716C',
        });

        // GPU panels
        const panelW = (width - 80) / 2;
        this.createGpuPanel(30, 80, panelW, 0, 'GPU 0 — Heavy Inference');
        this.createGpuPanel(50 + panelW, 80, panelW, 1, 'GPU 1 — Quick Tasks');

        // Load history graph
        const graphY = 360;
        this.createPanel(30, graphY, width - 60, 160, 'GPU LOAD HISTORY (60s)');
        this.historyGraphics = this.add.graphics();

        // Model assignment panel
        const modelY = 540;
        this.createPanel(30, modelY, width - 60, 90, 'MODEL ASSIGNMENT');
        this.createModelAssignments(50, modelY + 35, width - 100);

        // Poll data
        this.fetchGpuData();
        this.time.addEvent({ delay: 2000, loop: true, callback: () => this.fetchGpuData() });

        this.scale.on('resize', () => this.scene.restart());
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;
        this.drawHistoryGraph();
    }

    private createGpuPanel(x: number, y: number, w: number, idx: number, title: string): void {
        this.createPanel(x, y, w, 260, title);

        const innerX = x + 15;
        const innerW = w - 30;
        let cy = y + 35;

        // Temperature
        const tempText = this.add.text(innerX + innerW - 10, cy, '—°C', {
            fontFamily: '"Courier New", monospace', fontSize: '24px', fontStyle: 'bold', color: '#22C55E',
        }).setOrigin(1, 0);

        // GPU Load bar
        cy += 8;
        this.add.text(innerX, cy, 'LOAD', {
            fontFamily: '"Courier New", monospace', fontSize: '9px', color: '#78716C',
        });
        cy += 16;
        this.add.rectangle(innerX + innerW / 2, cy + 8, innerW, 20, 0x1A1A2E)
            .setStrokeStyle(1, SLATE_TOKENS.BLUEPRINT_GRID, 0.3);
        const loadBar = this.add.rectangle(innerX, cy + 8, 0, 18, SLATE_TOKENS.JEWEL_ACTIVE)
            .setOrigin(0, 0.5);
        const loadText = this.add.text(innerX + innerW / 2, cy + 8, '0%', {
            fontFamily: '"Segoe UI", sans-serif', fontSize: '12px', color: '#E7E0D8',
        }).setOrigin(0.5);

        // VRAM bar
        cy += 30;
        this.add.text(innerX, cy, 'VRAM', {
            fontFamily: '"Courier New", monospace', fontSize: '9px', color: '#78716C',
        });
        cy += 16;
        this.add.rectangle(innerX + innerW / 2, cy + 8, innerW, 20, 0x1A1A2E)
            .setStrokeStyle(1, SLATE_TOKENS.BLUEPRINT_GRID, 0.3);
        const memBar = this.add.rectangle(innerX, cy + 8, 0, 18, SLATE_TOKENS.JEWEL_PENDING)
            .setOrigin(0, 0.5);
        const memText = this.add.text(innerX + innerW / 2, cy + 8, '0 / 16 GB', {
            fontFamily: '"Segoe UI", sans-serif', fontSize: '12px', color: '#E7E0D8',
        }).setOrigin(0.5);

        // Power draw
        cy += 30;
        this.add.text(innerX, cy, 'POWER', {
            fontFamily: '"Courier New", monospace', fontSize: '9px', color: '#78716C',
        });
        const powerText = this.add.text(innerX + 50, cy, '— W', {
            fontFamily: '"Segoe UI", sans-serif', fontSize: '12px', color: '#E7E0D8',
        });

        // Models loaded
        cy += 25;
        this.add.text(innerX, cy, 'MODELS', {
            fontFamily: '"Courier New", monospace', fontSize: '9px', color: '#78716C',
        });
        const modelTexts: GameObjects.Text[] = [];
        for (let i = 0; i < 3; i++) {
            const mt = this.add.text(innerX + 55, cy + i * 16, '', {
                fontFamily: '"Courier New", monospace', fontSize: '10px', color: '#98C1D9',
            });
            modelTexts.push(mt);
        }

        this.gpuPanels.set(idx, { loadBar, memBar, tempText, loadText, memText, powerText, modelTexts });
    }

    private createPanel(x: number, y: number, w: number, h: number, title: string): void {
        this.add.rectangle(x + w / 2, y + h / 2, w, h, 0x0F1923, 0.8)
            .setStrokeStyle(1, SLATE_TOKENS.BLUEPRINT_GRID, 0.3);
        this.add.text(x + 15, y + 10, title, {
            fontFamily: '"Courier New", monospace',
            fontSize: '11px', color: '#78716C', letterSpacing: 2,
        });
    }

    private createModelAssignments(x: number, y: number, w: number): void {
        const assignments = [
            { model: 'slate-coder (12B)', gpu: 'GPU 0', speed: '~100 tok/s' },
            { model: 'slate-planner (7B)', gpu: 'GPU 0', speed: '~150 tok/s' },
            { model: 'slate-fast (3B)', gpu: 'GPU 1', speed: '~308 tok/s' },
        ];
        const colW = w / 3;
        for (let i = 0; i < assignments.length; i++) {
            const ix = x + i * colW;
            const a = assignments[i];
            this.add.circle(ix + 6, y + 6, 4, i < 2 ? 0x22C55E : 0x98C1D9);
            this.add.text(ix + 16, y, a.model, {
                fontFamily: '"Segoe UI", sans-serif', fontSize: '11px', color: '#E7E0D8',
            });
            this.add.text(ix + 16, y + 16, `${a.gpu} · ${a.speed}`, {
                fontFamily: '"Courier New", monospace', fontSize: '10px', color: '#78716C',
            });
        }
    }

    private drawHistoryGraph(): void {
        const { width } = this.scale;
        const gx = 50, gy = 395, gw = width - 100, gh = 110;
        this.historyGraphics.clear();

        // Grid lines
        this.historyGraphics.lineStyle(1, SLATE_TOKENS.BLUEPRINT_GRID, 0.1);
        for (let i = 0; i <= 4; i++) {
            const ly = gy + (gh * i) / 4;
            this.historyGraphics.moveTo(gx, ly); this.historyGraphics.lineTo(gx + gw, ly);
        }
        this.historyGraphics.strokePath();

        // Draw load lines for each GPU
        const colors = [SLATE_TOKENS.JEWEL_ACTIVE, SLATE_TOKENS.JEWEL_PENDING];
        for (let g = 0; g < 2; g++) {
            const pts = this.historyPoints[g];
            if (pts.length < 2) continue;
            this.historyGraphics.lineStyle(2, colors[g], 0.8);
            this.historyGraphics.beginPath();
            for (let i = 0; i < pts.length; i++) {
                const px = gx + (gw * i) / (pts.length - 1);
                const py = gy + gh - (gh * pts[i]) / 100;
                if (i === 0) this.historyGraphics.moveTo(px, py);
                else this.historyGraphics.lineTo(px, py);
            }
            this.historyGraphics.strokePath();
        }
    }

    private async fetchGpuData(): Promise<void> {
        try {
            const res = await fetch(`${LANDING_CONFIG.API_ENDPOINT}/api/status`, {
                signal: AbortSignal.timeout(3000),
            });
            if (!res.ok) return;
            const data = await res.json();
            if (data.gpus && Array.isArray(data.gpus)) {
                for (let i = 0; i < Math.min(data.gpus.length, 2); i++) {
                    const g = data.gpus[i];
                    const panel = this.gpuPanels.get(i);
                    if (!panel) continue;
                    const { width } = this.scale;
                    const panelW = (width - 80) / 2;
                    const innerW = panelW - 30;

                    const load = g.load ?? g.utilization ?? 0;
                    const memUsed = g.memory_used ?? g.vram_used ?? 0;
                    const memTotal = g.memory_total ?? g.vram_total ?? 16384;
                    const memPct = (memUsed / memTotal) * 100;
                    const temp = g.temperature ?? g.temp ?? 0;
                    const power = g.power_draw ?? g.power ?? 0;

                    panel.loadBar.setSize(innerW * load / 100, 18);
                    panel.loadText.setText(`${Math.round(load)}%`);
                    panel.memBar.setSize(innerW * memPct / 100, 18);
                    panel.memText.setText(`${(memUsed / 1024).toFixed(1)} / ${(memTotal / 1024).toFixed(0)} GB`);
                    panel.tempText.setText(`${Math.round(temp)}°C`);
                    panel.tempText.setColor(temp > 80 ? '#C47070' : temp > 60 ? '#D4A054' : '#22C55E');
                    panel.powerText.setText(`${Math.round(power)} W`);

                    const models = g.models ?? [];
                    for (let m = 0; m < panel.modelTexts.length; m++) {
                        panel.modelTexts[m].setText(m < models.length ? models[m] : '');
                    }

                    // History
                    this.historyPoints[i].push(load);
                    if (this.historyPoints[i].length > 30) this.historyPoints[i].shift();
                }
            }
        } catch {
            // Offline — keep last state
        }
    }
}
