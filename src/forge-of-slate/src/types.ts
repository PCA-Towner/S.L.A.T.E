// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: Dashboard types replacing game types (spec 028 v2 pivot)

import type { WorkflowMLPlugin } from './plugins/WorkflowMLPlugin';

// Extend Phaser scene to include the globally-registered WorkflowMLPlugin
declare module 'phaser' {
    interface Scene {
        workflowML: WorkflowMLPlugin;
    }
}

/** System status from /api/status */
export interface SystemStatus {
    status: 'healthy' | 'degraded' | 'offline';
    version: string;
    mode: string;
    gpus: number;
    agents: number;
    models: number;
    uptime?: number;
    integrations?: Record<string, boolean>;
}

/** Agent info from /api/agents */
export interface AgentInfo {
    id: string;
    name: string;
    role: string;
    gpu: boolean;
    status: 'active' | 'idle' | 'offline';
    patterns: string[];
}

/** Workflow task from /api/tasks */
export interface WorkflowTask {
    id: string;
    title: string;
    status: 'pending' | 'in_progress' | 'completed' | 'failed';
    agent?: string;
    priority?: string;
    created: string;
    updated: string;
}

/** GPU info from /api/system/gpu */
export interface GPUInfo {
    index: number;
    name: string;
    memory_total: number;
    memory_used: number;
    memory_free: number;
    utilization: number;
    temperature: number;
}

/** Tech tree node from /api/tech-tree */
export interface TechTreeNode {
    id: string;
    name: string;
    status: 'complete' | 'in_progress' | 'pending' | 'locked';
    category: string;
    dependencies: string[];
    spec?: string;
    x?: number;
    y?: number;
}

/** Service info from /api/services */
export interface ServiceInfo {
    name: string;
    status: 'running' | 'stopped' | 'error';
    port?: number;
    url?: string;
}

/** ML workflow interaction event */
export interface WorkflowEvent {
    timestamp: string;
    session_id: string;
    scene: string;
    action: 'navigate' | 'click' | 'dispatch' | 'create_task' | 'execute' | 'hover' | 'dwell';
    target: string;
    context: Record<string, unknown>;
    duration_ms?: number;
}

/** ML workflow prediction */
export interface WorkflowPrediction {
    suggestion: string;
    confidence: number;
    action: string;
    target: string;
}

/** Dashboard navigation node definition */
export interface NavNode {
    key: string;
    label: string;
    icon: string;
    scene: string;
    statusKey?: string;
}

/** Cached dashboard state for offline mode */
export interface DashboardCache {
    timestamp: string;
    status: SystemStatus | null;
    agents: AgentInfo[];
    tasks: WorkflowTask[];
    gpus: GPUInfo[];
    techTree: TechTreeNode[];
    services: ServiceInfo[];
}
