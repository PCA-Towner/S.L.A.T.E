// Modified: 2026-02-12T06:00:00Z | Author: COPILOT | Change: SLATE API client for Phaser — bridges SLATE Python backend

import type {
    SlateSystemStatus,
    SlateAgentInfo,
    SlateWorkflowTask,
    SlateInferenceRequest,
    SlateInferenceResponse,
} from './types';

/**
 * HTTP client for the SLATE Python backend (FastAPI dashboard at 127.0.0.1:8080).
 * Used by SlatePlugin to fetch live system state for rendering in Phaser scenes.
 *
 * All requests include a timeout and graceful error handling — Phaser should
 * always render, even when the backend is offline.
 */
export class SlateAPIClient {
    private baseUrl: string;
    private timeoutMs: number;

    constructor(baseUrl: string = 'http://127.0.0.1:8080', timeoutMs: number = 3000) {
        this.baseUrl = baseUrl.replace(/\/+$/, '');
        this.timeoutMs = timeoutMs;
    }

    /**
     * Fetch system health status.
     */
    async getStatus(): Promise<SlateSystemStatus | null> {
        return this.get<SlateSystemStatus>('/api/health');
    }

    /**
     * Fetch all registered agents.
     */
    async getAgents(): Promise<SlateAgentInfo[]> {
        const result = await this.get<{ agents: SlateAgentInfo[] }>('/api/agents');
        return result?.agents ?? [];
    }

    /**
     * Fetch current workflow tasks.
     */
    async getTasks(): Promise<SlateWorkflowTask[]> {
        const result = await this.get<{ tasks: SlateWorkflowTask[] }>('/api/workflow/tasks');
        return result?.tasks ?? [];
    }

    /**
     * Run inference via the local Ollama backend.
     */
    async infer(request: SlateInferenceRequest): Promise<SlateInferenceResponse | null> {
        return this.post<SlateInferenceResponse>('/api/inference', request);
    }

    /**
     * Check if backend is reachable.
     */
    async isOnline(): Promise<boolean> {
        try {
            const status = await this.getStatus();
            return status !== null;
        } catch {
            return false;
        }
    }

    // ── Internal HTTP helpers ────────────────────────────────────────────────

    private async get<T>(path: string): Promise<T | null> {
        try {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), this.timeoutMs);

            const response = await fetch(`${this.baseUrl}${path}`, {
                method: 'GET',
                headers: { 'Accept': 'application/json' },
                signal: controller.signal,
            });
            clearTimeout(timeoutId);

            if (!response.ok) return null;
            return await response.json() as T;
        } catch {
            return null;
        }
    }

    private async post<T>(path: string, body: unknown): Promise<T | null> {
        try {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), this.timeoutMs);

            const response = await fetch(`${this.baseUrl}${path}`, {
                method: 'POST',
                headers: {
                    'Accept': 'application/json',
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(body),
                signal: controller.signal,
            });
            clearTimeout(timeoutId);

            if (!response.ok) return null;
            return await response.json() as T;
        } catch {
            return null;
        }
    }
}
