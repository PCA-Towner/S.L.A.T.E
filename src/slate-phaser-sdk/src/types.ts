// Modified: 2026-02-12T06:00:00Z | Author: COPILOT | Change: SLATE type definitions for Phaser SDK

export interface SlateSystemStatus {
    status: 'healthy' | 'degraded' | 'offline';
    version: string;
    mode: string;
    gpus: number;
    agents: number;
    models: number;
    uptime?: number;
    integrations?: Record<string, boolean>;
}

export interface SlateAgentInfo {
    id: string;
    name: string;
    role: string;
    gpu: boolean;
    status: 'active' | 'idle' | 'offline';
    patterns: string[];
}

export interface SlateWorkflowTask {
    id: string;
    title: string;
    status: 'pending' | 'in_progress' | 'completed' | 'failed';
    agent?: string;
    created: string;
    updated: string;
}

export interface SlateBenchmarkResult {
    name: string;
    value: number;
    unit: string;
    timestamp: string;
}

export interface SlateInferenceRequest {
    prompt: string;
    model?: string;
    max_tokens?: number;
    temperature?: number;
}

export interface SlateInferenceResponse {
    text: string;
    model: string;
    tokens_used: number;
    duration_ms: number;
}
