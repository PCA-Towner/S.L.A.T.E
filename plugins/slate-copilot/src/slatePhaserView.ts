// Modified: 2026-02-12T06:00:00Z | Author: COPILOT | Change: Phaser-powered VS Code webview — agent visualization as Phaser canvas inside sidebar
import * as vscode from 'vscode';

/**
 * SlatePhaserViewProvider — renders an interactive Phaser 3 canvas inside the
 * VS Code sidebar (slate-explorer activity bar). This brings the same Phaser-
 * powered agent visualization from the landing page into the editor.
 *
 * Architecture:
 *   - Webview loads a self-contained HTML page with inline Phaser
 *   - Phaser scenes render the agent constellation, status indicators
 *   - Messages between webview ↔ extension for live data updates
 *   - Falls back to static SVG if Phaser fails to initialize
 */
export class SlatePhaserViewProvider implements vscode.WebviewViewProvider {
    public static readonly viewType = 'slate.phaserView';

    private _view?: vscode.WebviewView;
    private _pollTimer?: NodeJS.Timeout;

    constructor(
        private readonly _extensionUri: vscode.Uri,
        private readonly _context: vscode.ExtensionContext,
    ) {}

    public resolveWebviewView(
        webviewView: vscode.WebviewView,
        _resolveContext: vscode.WebviewViewResolveContext,
        _token: vscode.CancellationToken,
    ): void {
        this._view = webviewView;

        webviewView.webview.options = {
            enableScripts: true,
            localResourceRoots: [this._extensionUri],
        };

        webviewView.webview.html = this._getHtml();

        // Handle messages from the Phaser webview
        webviewView.webview.onDidReceiveMessage(async (message) => {
            switch (message.type) {
                case 'ready':
                    this._sendStatusUpdate();
                    break;
                case 'agentClick':
                    vscode.commands.executeCommand('workbench.action.chat.open', {
                        query: `@slate /status ${message.agentId}`,
                    });
                    break;
                case 'refresh':
                    this._sendStatusUpdate();
                    break;
            }
        });

        // Poll for status updates every 15s
        this._pollTimer = setInterval(() => this._sendStatusUpdate(), 15000);

        webviewView.onDidDispose(() => {
            if (this._pollTimer) {
                clearInterval(this._pollTimer);
                this._pollTimer = undefined;
            }
        });
    }

    public refresh(): void {
        this._sendStatusUpdate();
    }

    private async _sendStatusUpdate(): Promise<void> {
        if (!this._view) return;

        // Try to get live status from SLATE backend
        try {
            const { getDashboardUrl } = await import('./extension');
            const url = `${getDashboardUrl()}/api/health`;
            const controller = new AbortController();
            const timeout = setTimeout(() => controller.abort(), 3000);

            // Note: fetch may not be available in all VS Code versions;
            // fall back to http module
            const http = await import('http');
            const data = await new Promise<string>((resolve, reject) => {
                const req = http.get(url, { timeout: 3000 }, (res) => {
                    let body = '';
                    res.on('data', (chunk: Buffer) => body += chunk.toString());
                    res.on('end', () => resolve(body));
                });
                req.on('error', reject);
                req.on('timeout', () => { req.destroy(); reject(new Error('timeout')); });
            });
            clearTimeout(timeout);

            const status = JSON.parse(data);
            this._view.webview.postMessage({ type: 'status', data: status });
        } catch {
            // Offline — send fallback data
            this._view.webview.postMessage({
                type: 'status',
                data: {
                    status: 'offline',
                    agents: 8,
                    gpus: 2,
                    models: 11,
                    mode: 'OFFLINE',
                },
            });
        }
    }

    private _getHtml(): string {
        // Inline Phaser from CDN for the webview (lighter than bundling)
        return `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SLATE Phaser View</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            background: #0D1B2A;
            overflow: hidden;
            font-family: 'Segoe UI', system-ui, sans-serif;
        }
        #game-container {
            width: 100%;
            height: 100vh;
        }
        #game-container canvas {
            width: 100% !important;
            height: 100% !important;
        }
        .fallback {
            display: none;
            color: #98C1D9;
            text-align: center;
            padding: 20px;
            font-size: 12px;
        }
        .fallback.active { display: block; }
    </style>
</head>
<body>
    <div id="game-container"></div>
    <div id="fallback" class="fallback">
        <p>⚡ SLATE Agent Constellation</p>
        <p style="color: #78716C; margin-top: 8px;">Phaser loading...</p>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/phaser@3.88.2/dist/phaser.min.js"></script>
    <script>
    (function() {
        const vscode = acquireVsCodeApi();
        const COLORS = {
            BG: 0x0D1B2A,
            GRID: 0x1B3A4B,
            PRIMARY: 0xB85A3C,
            ACCENT: 0x98C1D9,
            ACTIVE: 0x22C55E,
            PENDING: 0xD4A054,
            ERROR: 0xC47070,
            INACTIVE: 0x6B7280,
        };

        const AGENTS = [
            { id: 'alpha',    name: 'ALPHA',       color: 0xD4785A, x: 0.15, y: 0.25 },
            { id: 'beta',     name: 'BETA',        color: 0x22C55E, x: 0.35, y: 0.45 },
            { id: 'gamma',    name: 'GAMMA',       color: 0x98C1D9, x: 0.5,  y: 0.2  },
            { id: 'delta',    name: 'DELTA',       color: 0xD4A054, x: 0.65, y: 0.45 },
            { id: 'copilot',  name: 'COPILOT',     color: 0xB85A3C, x: 0.5,  y: 0.5  },
            { id: 'antigrav', name: 'ANTIGRAVITY', color: 0x9333EA, x: 0.85, y: 0.25 },
            { id: 'claude',   name: 'CLAUDE',      color: 0xF59E0B, x: 0.3,  y: 0.2  },
            { id: 'ollama',   name: 'OLLAMA',      color: 0x6366F1, x: 0.7,  y: 0.2  },
        ];

        const CONNECTIONS = [
            ['copilot','alpha'],['copilot','beta'],['copilot','gamma'],
            ['copilot','delta'],['copilot','antigrav'],['copilot','claude'],
            ['copilot','ollama'],['alpha','beta'],['gamma','claude'],
        ];

        let statusData = null;

        class AgentScene extends Phaser.Scene {
            constructor() { super('AgentScene'); }

            create() {
                const w = this.scale.width;
                const h = this.scale.height;

                // Grid
                const gfx = this.add.graphics();
                gfx.lineStyle(1, COLORS.GRID, 0.06);
                for (let x = 0; x < w; x += 30) { gfx.moveTo(x, 0); gfx.lineTo(x, h); }
                for (let y = 0; y < h; y += 30) { gfx.moveTo(0, y); gfx.lineTo(w, y); }
                gfx.strokePath();

                // Connections
                const connGfx = this.add.graphics();
                connGfx.lineStyle(1, COLORS.ACCENT, 0.15);
                for (const [fromId, toId] of CONNECTIONS) {
                    const from = AGENTS.find(a => a.id === fromId);
                    const to = AGENTS.find(a => a.id === toId);
                    if (from && to) {
                        connGfx.moveTo(from.x * w, from.y * h);
                        connGfx.lineTo(to.x * w, to.y * h);
                    }
                }
                connGfx.strokePath();

                // Agent nodes
                for (const agent of AGENTS) {
                    const ax = agent.x * w;
                    const ay = agent.y * h;
                    const r = Math.min(w, h) * 0.03;

                    // Glow
                    const glow = this.add.circle(ax, ay, r * 2.5, agent.color, 0.08);
                    this.tweens.add({
                        targets: glow,
                        alpha: { from: 0.04, to: 0.12 },
                        duration: 2000 + Math.random() * 1000,
                        yoyo: true,
                        repeat: -1,
                    });

                    // Ring
                    const ring = this.add.graphics();
                    ring.lineStyle(1.5, agent.color, 0.6);
                    ring.strokeCircle(ax, ay, r + 2);

                    // Core
                    const core = this.add.circle(ax, ay, r, agent.color, 0.9);

                    // Label
                    this.add.text(ax, ay + r + 8, agent.name, {
                        fontSize: '8px',
                        color: '#' + agent.color.toString(16).padStart(6, '0'),
                        align: 'center',
                    }).setOrigin(0.5, 0);

                    // Interactivity
                    core.setInteractive({ useHandCursor: true });
                    core.on('pointerover', () => {
                        this.tweens.add({ targets: core, scaleX: 1.3, scaleY: 1.3, duration: 200 });
                    });
                    core.on('pointerout', () => {
                        this.tweens.add({ targets: core, scaleX: 1, scaleY: 1, duration: 200 });
                    });
                    core.on('pointerdown', () => {
                        vscode.postMessage({ type: 'agentClick', agentId: agent.id });
                    });
                }

                // Status text at bottom
                this.statusText = this.add.text(w * 0.5, h - 12, 'Connecting...', {
                    fontSize: '9px',
                    color: '#6B7280',
                    align: 'center',
                }).setOrigin(0.5, 1);

                // Particles
                for (let i = 0; i < 20; i++) {
                    const px = Math.random() * w;
                    const py = Math.random() * h;
                    const dot = this.add.circle(px, py, 1.5, COLORS.ACCENT, 0.15);
                    this.tweens.add({
                        targets: dot,
                        x: px + (Math.random() - 0.5) * 60,
                        y: py + (Math.random() - 0.5) * 60,
                        alpha: { from: 0.08, to: 0.25 },
                        duration: 4000 + Math.random() * 3000,
                        yoyo: true,
                        repeat: -1,
                    });
                }

                this.scale.on('resize', (gameSize) => {
                    // Recreate on resize (simple approach for sidebar)
                    this.scene.restart();
                });
            }

            updateStatus(data) {
                if (this.statusText && data) {
                    const dot = data.status === 'offline' ? '○' : '●';
                    const color = data.status === 'offline' ? '#C47070' : '#22C55E';
                    this.statusText.setText(dot + ' ' + (data.mode || 'UNKNOWN') + ' | ' + (data.agents || 8) + ' agents | ' + (data.gpus || 2) + ' GPUs');
                    this.statusText.setColor(color);
                }
            }
        }

        // Initialize Phaser
        try {
            const game = new Phaser.Game({
                type: Phaser.AUTO,
                parent: 'game-container',
                backgroundColor: COLORS.BG,
                scale: {
                    mode: Phaser.Scale.RESIZE,
                    autoCenter: Phaser.Scale.CENTER_BOTH,
                },
                scene: [AgentScene],
                render: { antialias: true, pixelArt: false },
                audio: { noAudio: true },
                banner: false,
            });

            // Listen for status updates from extension
            window.addEventListener('message', (event) => {
                const msg = event.data;
                if (msg.type === 'status') {
                    statusData = msg.data;
                    const scene = game.scene.getScene('AgentScene');
                    if (scene && scene.updateStatus) {
                        scene.updateStatus(msg.data);
                    }
                }
            });

            // Tell extension we're ready
            vscode.postMessage({ type: 'ready' });
        } catch (e) {
            // Fallback if Phaser fails
            document.getElementById('fallback').classList.add('active');
            document.getElementById('game-container').style.display = 'none';
            vscode.postMessage({ type: 'ready' });
        }
    })();
    </script>
</body>
</html>`;
    }
}
