// Modified: 2026-02-12T06:00:00Z | Author: COPILOT | Change: SlatePlugin — Phaser 3 plugin bridging SLATE backend to game scenes

import { SlateAPIClient } from './SlateAPIClient';
import { SlateDesignTokens, SLATE_COLORS } from './SlateDesignTokens';
import type { SlateSystemStatus, SlateAgentInfo, SlateWorkflowTask } from './types';

/**
 * SlatePlugin — drops into any Phaser 3 game to provide:
 *   - Live system status polling
 *   - Agent state management
 *   - Design token utilities
 *   - Event bus for SLATE state changes
 *
 * Usage:
 *   // In game config:
 *   plugins: {
 *       global: [{ key: 'SlatePlugin', plugin: SlatePlugin, start: true, data: { apiUrl: '...' } }]
 *   }
 *
 *   // In any scene:
 *   const slate = this.plugins.get('SlatePlugin') as SlatePlugin;
 *   const status = slate.getStatus();
 */
export class SlatePlugin extends Phaser.Plugins.BasePlugin {
    private client!: SlateAPIClient;
    private pollTimer?: Phaser.Time.TimerEvent;
    private _status: SlateSystemStatus | null = null;
    private _agents: SlateAgentInfo[] = [];
    private _tasks: SlateWorkflowTask[] = [];
    private _online = false;
    private pollIntervalMs = 10000;

    // ── Lifecycle ──────────────────────────────────────────────────────

    init(data?: { apiUrl?: string; pollInterval?: number }): void {
        const apiUrl = data?.apiUrl ?? 'http://127.0.0.1:8080';
        this.pollIntervalMs = data?.pollInterval ?? 10000;
        this.client = new SlateAPIClient(apiUrl);
    }

    start(): void {
        // Initial fetch
        this.pollStatus();

        // Periodic polling
        if (this.game.scene.scenes.length > 0) {
            const scene = this.game.scene.scenes[0];
            this.pollTimer = scene.time.addEvent({
                delay: this.pollIntervalMs,
                loop: true,
                callback: () => this.pollStatus(),
            });
        }
    }

    stop(): void {
        this.pollTimer?.destroy();
        this.pollTimer = undefined;
    }

    // ── Public API ─────────────────────────────────────────────────────

    /** Current system status (null if never fetched). */
    getStatus(): SlateSystemStatus | null {
        return this._status;
    }

    /** Registered agents. */
    getAgents(): SlateAgentInfo[] {
        return this._agents;
    }

    /** Current workflow tasks. */
    getTasks(): SlateWorkflowTask[] {
        return this._tasks;
    }

    /** Is SLATE backend reachable? */
    isOnline(): boolean {
        return this._online;
    }

    /** Design token utilities. */
    get tokens(): typeof SlateDesignTokens {
        return SlateDesignTokens;
    }

    /** Color palette. */
    get colors(): typeof SLATE_COLORS {
        return SLATE_COLORS;
    }

    /** Direct API client access for custom calls. */
    getClient(): SlateAPIClient {
        return this.client;
    }

    // ── Events ────────────────────────────────────────────────────────
    // Emit on the Phaser event bus whenever state changes.

    private async pollStatus(): Promise<void> {
        try {
            const [status, agents, tasks] = await Promise.all([
                this.client.getStatus(),
                this.client.getAgents(),
                this.client.getTasks(),
            ]);

            const wasOnline = this._online;
            this._online = status !== null;
            this._status = status;
            this._agents = agents;
            this._tasks = tasks;

            // Emit events for scene reactivity
            this.game.events.emit('slate:status', this._status);
            this.game.events.emit('slate:agents', this._agents);
            this.game.events.emit('slate:tasks', this._tasks);

            if (!wasOnline && this._online) {
                this.game.events.emit('slate:online');
            } else if (wasOnline && !this._online) {
                this.game.events.emit('slate:offline');
            }
        } catch {
            if (this._online) {
                this._online = false;
                this.game.events.emit('slate:offline');
            }
        }
    }
}
