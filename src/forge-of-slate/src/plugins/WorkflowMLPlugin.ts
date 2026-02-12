// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: ML workflow learning plugin (replaces SlateAIPlugin)
// Spec 028 FR-008/FR-009: Capture interaction events, train local model

import Phaser from 'phaser';
import { SLATE } from '../config';
import type { WorkflowEvent, WorkflowPrediction, SystemStatus, AgentInfo, WorkflowTask, GPUInfo, TechTreeNode, ServiceInfo, DashboardCache } from '../types';

/** Generates ephemeral session ID (no PII) */
function generateSessionId(): string {
    const arr = new Uint8Array(8);
    crypto.getRandomValues(arr);
    return Array.from(arr, b => b.toString(16).padStart(2, '0')).join('');
}

export class WorkflowMLPlugin extends Phaser.Plugins.BasePlugin {
    // Connection state
    private _online = false;
    private ws: WebSocket | null = null;
    private wsReconnectDelay = 1000;

    // Cached data
    private _status: SystemStatus | null = null;
    private _agents: AgentInfo[] = [];
    private _tasks: WorkflowTask[] = [];
    private _gpus: GPUInfo[] = [];
    private _techTree: TechTreeNode[] = [];
    private _services: ServiceInfo[] = [];
    private _prediction: WorkflowPrediction | null = null;

    // ML event buffer
    private sessionId: string = generateSessionId();
    private eventBuffer: WorkflowEvent[] = [];
    private lastActionTime: number = Date.now();
    private flushTimer?: Phaser.Time.TimerEvent;
    private pollTimer?: Phaser.Time.TimerEvent;

    constructor(pluginManager: Phaser.Plugins.PluginManager) {
        super(pluginManager);
    }

    // ── Lifecycle ────────────────────────────────────────────────────

    start(): void {
        this.loadCache();
        this.pollAll();
        this.connectWebSocket();

        // Set up polling and ML flush timers once a scene exists
        if (this.game.scene.scenes.length > 0) {
            const scene = this.game.scene.scenes[0];
            this.pollTimer = scene.time.addEvent({
                delay: SLATE.POLL_INTERVAL_MS,
                loop: true,
                callback: () => this.pollAll(),
            });
            this.flushTimer = scene.time.addEvent({
                delay: SLATE.ML_FLUSH_INTERVAL_MS,
                loop: true,
                callback: () => this.flushEvents(),
            });
        }
    }

    stop(): void {
        this.flushEvents();
        this.pollTimer?.destroy();
        this.flushTimer?.destroy();
        this.ws?.close();
    }

    // ── Public API ───────────────────────────────────────────────────

    get online(): boolean { return this._online; }
    get status(): SystemStatus | null { return this._status; }
    get agents(): AgentInfo[] { return this._agents; }
    get tasks(): WorkflowTask[] { return this._tasks; }
    get gpus(): GPUInfo[] { return this._gpus; }
    get techTree(): TechTreeNode[] { return this._techTree; }
    get services(): ServiceInfo[] { return this._services; }
    get prediction(): WorkflowPrediction | null { return this._prediction; }

    /** Record a user interaction event for ML learning */
    record(scene: string, action: WorkflowEvent['action'], target: string, context: Record<string, unknown> = {}): void {
        const now = Date.now();
        this.eventBuffer.push({
            timestamp: new Date().toISOString(),
            session_id: this.sessionId,
            scene,
            action,
            target,
            context,
            duration_ms: now - this.lastActionTime,
        });
        this.lastActionTime = now;
    }

    /** Request ML prediction for current context */
    async predict(scene: string): Promise<WorkflowPrediction | null> {
        if (!this._online) return null;
        try {
            const resp = await this.fetchJSON<WorkflowPrediction>(`/api/ml/workflow/predict?scene=${scene}`);
            this._prediction = resp;
            this.game.events.emit('slate:prediction', resp);
            return resp;
        } catch {
            return null;
        }
    }

    /** Create a task via API */
    async createTask(title: string, priority: string = 'medium'): Promise<boolean> {
        if (!this._online) return false;
        try {
            const resp = await this.postJSON('/api/tasks', { title, priority, status: 'pending', assigned_to: 'workflow' });
            if (resp) {
                this.record('WorkflowScene', 'create_task', title, { priority });
                await this.fetchTasks();
                return true;
            }
        } catch { /* fall through */ }
        return false;
    }

    /** Dispatch a GitHub Actions workflow */
    async dispatch(workflowName: string): Promise<boolean> {
        if (!this._online) return false;
        try {
            const resp = await this.postJSON(`/api/dispatch/${workflowName}`, {});
            if (resp) {
                this.record('WorkflowScene', 'dispatch', workflowName);
                return true;
            }
        } catch { /* fall through */ }
        return false;
    }

    /** Execute a control panel action */
    async executeAction(actionId: string): Promise<boolean> {
        if (!this._online) return false;
        try {
            const resp = await this.postJSON(`/api/control-panel/execute/${actionId}`, {});
            if (resp) {
                this.record('ControlPanelScene', 'execute', actionId);
                return true;
            }
        } catch { /* fall through */ }
        return false;
    }

    // ── Polling ──────────────────────────────────────────────────────

    private async pollAll(): Promise<void> {
        const results = await Promise.allSettled([
            this.fetchStatus(),
            this.fetchAgents(),
            this.fetchTasks(),
            this.fetchGPUs(),
            this.fetchTechTree(),
            this.fetchServices(),
        ]);

        const wasOnline = this._online;
        this._online = results.some(r => r.status === 'fulfilled' && r.value);

        if (this._online) this.saveCache();

        if (!wasOnline && this._online) this.game.events.emit('slate:online');
        else if (wasOnline && !this._online) this.game.events.emit('slate:offline');

        this.game.events.emit('slate:update');
    }

    private async fetchStatus(): Promise<boolean> {
        const data = await this.fetchJSON<SystemStatus>('/api/status');
        if (data) { this._status = data; return true; }
        return false;
    }

    private async fetchAgents(): Promise<boolean> {
        const data = await this.fetchJSON<{ agents: AgentInfo[] }>('/api/agents');
        if (data?.agents) { this._agents = data.agents; return true; }
        return false;
    }

    private async fetchTasks(): Promise<boolean> {
        const data = await this.fetchJSON<{ tasks: WorkflowTask[] }>('/api/tasks');
        if (data?.tasks) { this._tasks = data.tasks; return true; }
        return false;
    }

    private async fetchGPUs(): Promise<boolean> {
        const data = await this.fetchJSON<{ gpus: GPUInfo[] }>('/api/system/gpu');
        if (data?.gpus) { this._gpus = data.gpus; return true; }
        return false;
    }

    private async fetchTechTree(): Promise<boolean> {
        const data = await this.fetchJSON<{ nodes: TechTreeNode[] }>('/api/tech-tree');
        if (data?.nodes) { this._techTree = data.nodes; return true; }
        return false;
    }

    private async fetchServices(): Promise<boolean> {
        const data = await this.fetchJSON<{ services: ServiceInfo[] }>('/api/services');
        if (data?.services) { this._services = data.services; return true; }
        return false;
    }

    // ── WebSocket ────────────────────────────────────────────────────

    private connectWebSocket(): void {
        try {
            this.ws = new WebSocket(SLATE.WS_ENDPOINT);
            this.ws.onopen = () => {
                this.wsReconnectDelay = 1000;
                this.game.events.emit('slate:ws-connected');
            };
            this.ws.onmessage = (event) => {
                try {
                    const msg = JSON.parse(event.data);
                    this.game.events.emit('slate:ws-message', msg);
                    if (msg.type === 'status_update') this.pollAll();
                } catch { /* ignore malformed */ }
            };
            this.ws.onclose = () => {
                this.game.events.emit('slate:ws-disconnected');
                // Exponential backoff reconnect
                setTimeout(() => this.connectWebSocket(), this.wsReconnectDelay);
                this.wsReconnectDelay = Math.min(this.wsReconnectDelay * 2, 30000);
            };
            this.ws.onerror = () => { this.ws?.close(); };
        } catch {
            setTimeout(() => this.connectWebSocket(), this.wsReconnectDelay);
        }
    }

    // ── ML Event Flush ───────────────────────────────────────────────

    private async flushEvents(): Promise<void> {
        if (this.eventBuffer.length === 0) return;
        const batch = [...this.eventBuffer];
        this.eventBuffer = [];

        if (!this._online) {
            // Store locally for later sync
            try {
                const stored = JSON.parse(localStorage.getItem('slate-ml-events') || '[]');
                stored.push(...batch);
                // Cap at 10000 events
                if (stored.length > 10000) stored.splice(0, stored.length - 10000);
                localStorage.setItem('slate-ml-events', JSON.stringify(stored));
            } catch { /* storage full, discard */ }
            return;
        }

        try {
            await this.postJSON('/api/ml/workflow/record', { events: batch });
        } catch {
            // Re-queue on failure
            this.eventBuffer.unshift(...batch);
        }
    }

    // ── Cache ────────────────────────────────────────────────────────

    private saveCache(): void {
        const cache: DashboardCache = {
            timestamp: new Date().toISOString(),
            status: this._status,
            agents: this._agents,
            tasks: this._tasks,
            gpus: this._gpus,
            techTree: this._techTree,
            services: this._services,
        };
        try {
            localStorage.setItem(SLATE.CACHE_KEY, JSON.stringify(cache));
        } catch { /* storage full */ }
    }

    private loadCache(): void {
        try {
            const raw = localStorage.getItem(SLATE.CACHE_KEY);
            if (!raw) return;
            const cache: DashboardCache = JSON.parse(raw);
            this._status = cache.status;
            this._agents = cache.agents || [];
            this._tasks = cache.tasks || [];
            this._gpus = cache.gpus || [];
            this._techTree = cache.techTree || [];
            this._services = cache.services || [];
        } catch { /* corrupt cache, ignore */ }
    }

    // ── HTTP Helpers ─────────────────────────────────────────────────

    private async fetchJSON<T>(path: string): Promise<T | null> {
        try {
            const controller = new AbortController();
            const timeout = setTimeout(() => controller.abort(), SLATE.API_TIMEOUT_MS);
            const resp = await fetch(`${SLATE.API_ENDPOINT}${path}`, {
                headers: { 'Accept': 'application/json' },
                signal: controller.signal,
            });
            clearTimeout(timeout);
            if (!resp.ok) return null;
            return await resp.json() as T;
        } catch { return null; }
    }

    private async postJSON<T>(path: string, body: unknown): Promise<T | null> {
        try {
            const controller = new AbortController();
            const timeout = setTimeout(() => controller.abort(), SLATE.API_TIMEOUT_MS);
            const resp = await fetch(`${SLATE.API_ENDPOINT}${path}`, {
                method: 'POST',
                headers: { 'Accept': 'application/json', 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
                signal: controller.signal,
            });
            clearTimeout(timeout);
            if (!resp.ok) return null;
            return await resp.json() as T;
        } catch { return null; }
    }
}
