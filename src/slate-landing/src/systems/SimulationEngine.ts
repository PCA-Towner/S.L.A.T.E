// Modified: 2026-02-11T22:43:00-05:00 | Author: Gemini (Antigravity) | Change: Create simulation engine for GH Pages demo mode
// NOTE: All AIs modifying this file must add a dated comment.
// Provides realistic animated demo data when the live SLATE API is unreachable.
// Used by DashboardScene to show a compelling preview instead of "OFFLINE".

// ─── Simulated Data Interfaces ─────────────────────────────────────────────

export interface SimulatedMetrics {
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
        models: SimulatedModel[];
        chromaDbEmbeddings: number;
        totalInferences: number;
        avgLatencyMs: number;
    };
}

export interface SimulatedModel {
    name: string;
    tokPerSec: number;
    status: 'loaded' | 'idle' | 'error';
    gpu: number;
}

export interface SimulatedBehavioral {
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

export interface SimulatedTask {
    id: string;
    title: string;
    status: string;
    agent?: string;
}

export interface SimulatedMission {
    mission: string;
    category: string;
    durationMs: number;
    success: boolean;
    timestamp?: string;
}

export interface SimulatedCategory {
    total: number;
    success: number;
    totalMs: number;
    avgMs: number;
    rate: string;
}

// ─── Simulation Engine ─────────────────────────────────────────────────────

const DEMO_MISSIONS = [
    'health_check_dashboard', 'validate_gpu_temps', 'sync_chromadb_index',
    'run_alignment_scan', 'check_docker_health', 'verify_ollama_models',
    'scan_security_perms', 'audit_agent_tokens', 'update_tech_tree',
    'optimize_inference_cache', 'validate_cicd_pipeline', 'rotate_log_files',
    'benchmark_tok_speed', 'test_mcp_endpoints', 'check_runner_status',
];

const DEMO_CATEGORIES = [
    'stability', 'execution', 'infrastructure',
    'security', 'alignment', 'cicd',
];

const DEMO_TASKS: SimulatedTask[] = [
    { id: 't-001', title: 'Update tech tree node: GPU Opt', status: 'completed', agent: 'ALPHA' },
    { id: 't-002', title: 'Run alignment scan #47', status: 'in_progress', agent: 'BETA' },
    { id: 't-003', title: 'Deploy dashboard v3.1', status: 'pending', agent: 'GAMMA' },
    { id: 't-004', title: 'Sync ChromaDB embeddings', status: 'in_progress', agent: 'DELTA' },
    { id: 't-005', title: 'Validate security permissions', status: 'completed', agent: 'ALPHA' },
    { id: 't-006', title: 'Benchmark Ollama tok/s', status: 'pending', agent: 'BETA' },
    { id: 't-007', title: 'Update AGENTS.md manifest', status: 'completed', agent: 'ANTIGRAV' },
];

const DEMO_MODELS: SimulatedModel[] = [
    { name: 'slate-coder', tokPerSec: 98, status: 'loaded', gpu: 0 },
    { name: 'slate-fast', tokPerSec: 305, status: 'loaded', gpu: 1 },
    { name: 'slate-planner', tokPerSec: 148, status: 'loaded', gpu: 0 },
];

export class SimulationEngine {
    private elapsed = 0;
    private missionIndex = 0;
    private missionTimer = 0;
    private totalMissions = 0;
    private completedMissions = 0;
    private failedMissions = 0;
    private missionHistory: SimulatedMission[] = [];
    private startTime: string;

    constructor() {
        this.startTime = new Date(Date.now() - 3600000).toISOString(); // 1hr ago
        // Pre-populate some mission history
        for (let i = 0; i < 5; i++) {
            this.tickMission();
        }
    }

    /** Advance simulation by deltaSeconds */
    tick(deltaSeconds: number): void {
        this.elapsed += deltaSeconds;
        this.missionTimer += deltaSeconds;

        // Cycle mission every 4-8 seconds
        if (this.missionTimer > 4 + Math.random() * 4) {
            this.tickMission();
            this.missionTimer = 0;
        }
    }

    private tickMission(): void {
        const mission = DEMO_MISSIONS[this.missionIndex % DEMO_MISSIONS.length];
        const category = DEMO_CATEGORIES[this.missionIndex % DEMO_CATEGORIES.length];
        const success = Math.random() > 0.12; // ~88% success rate
        const durationMs = 80 + Math.random() * 400;

        this.totalMissions++;
        if (success) this.completedMissions++;
        else this.failedMissions++;

        this.missionHistory.push({
            mission,
            category,
            durationMs,
            success,
            timestamp: new Date().toISOString(),
        });

        // Keep last 20
        if (this.missionHistory.length > 20) {
            this.missionHistory.shift();
        }

        this.missionIndex++;
    }

    // ─── Smooth wave helpers ─────────────────────────────────────────

    private wave(offset: number, speed: number, min: number, max: number): number {
        const range = max - min;
        return min + (Math.sin(this.elapsed * speed + offset) * 0.5 + 0.5) * range;
    }

    private jitter(base: number, amount: number): number {
        return base + (Math.random() - 0.5) * amount;
    }

    // ─── Data Generators ─────────────────────────────────────────────

    getMetrics(): SimulatedMetrics {
        return {
            cpu: this.wave(0, 0.3, 12, 45),
            memory: this.wave(1, 0.15, 38, 62),
            gpuLoad: [
                this.wave(2, 0.4, 15, 55),
                this.wave(3, 0.35, 20, 60),
            ],
            gpuMemory: [
                this.wave(4, 0.2, 25, 48),
                this.wave(5, 0.25, 30, 52),
            ],
            uptime: Math.floor(this.elapsed / 3600) + 1,
            mode: 'DEMO',
            agents: 8,
            models: 11,
            tasks: {
                pending: Math.floor(this.wave(6, 0.1, 1, 4)),
                inProgress: Math.floor(this.wave(7, 0.15, 1, 3)),
                completed: this.completedMissions,
                failed: this.failedMissions,
            },
            integrations: 11,
            k8sPods: 9,
            inference: {
                models: DEMO_MODELS.map((m, i) => ({
                    ...m,
                    tokPerSec: Math.round(this.jitter(m.tokPerSec, 15)),
                })),
                chromaDbEmbeddings: 10398 + Math.floor(this.elapsed * 0.2),
                totalInferences: this.totalMissions * 3 + Math.floor(this.elapsed),
                avgLatencyMs: this.wave(8, 0.5, 42, 120),
            },
        };
    }

    getBehavioral(): SimulatedBehavioral {
        const currentMission = DEMO_MISSIONS[this.missionIndex % DEMO_MISSIONS.length];
        const rate = this.totalMissions > 0
            ? `${Math.round(this.completedMissions / this.totalMissions * 100)}%`
            : 'N/A';
        const avgMs = this.missionHistory.length > 0
            ? `${Math.round(this.missionHistory.reduce((s, m) => s + m.durationMs, 0) / this.missionHistory.length)}ms`
            : '—';

        return {
            status: 'running',
            pid: 42847,
            process_alive: true,
            missions_attempted: this.totalMissions,
            missions_completed: this.completedMissions,
            missions_failed: this.failedMissions,
            success_rate: rate,
            avg_mission_ms: avgMs,
            total_runtime_sec: `${Math.floor(this.elapsed)}s`,
            current_mission: currentMission,
            last_mission_time: this.missionHistory.length > 0
                ? this.missionHistory[this.missionHistory.length - 1].timestamp!
                : null,
            freezes_recovered: Math.floor(this.elapsed / 120),
            faults_recovered: Math.floor(this.elapsed / 300),
            started_at: this.startTime,
        };
    }

    getTasks(): SimulatedTask[] {
        // Cycle task statuses for visual interest
        return DEMO_TASKS.map((t, i) => {
            const statuses = ['pending', 'in_progress', 'completed'];
            const idx = Math.floor((this.elapsed + i * 3) / 8) % statuses.length;
            return { ...t, status: statuses[idx] };
        });
    }

    getMissionHistory(): SimulatedMission[] {
        return this.missionHistory.slice(-10);
    }

    getCategoryMetrics(): Record<string, SimulatedCategory> {
        const result: Record<string, SimulatedCategory> = {};
        for (const cat of DEMO_CATEGORIES) {
            const missions = this.missionHistory.filter(m => m.category === cat);
            const successes = missions.filter(m => m.success);
            const totalMs = missions.reduce((s, m) => s + m.durationMs, 0);
            result[cat] = {
                total: missions.length || Math.floor(this.wave(cat.length, 0.1, 3, 12)),
                success: successes.length || Math.floor(this.wave(cat.length + 1, 0.1, 2, 10)),
                totalMs,
                avgMs: missions.length > 0 ? totalMs / missions.length : this.wave(cat.length + 2, 0.3, 80, 300),
                rate: missions.length > 0
                    ? `${Math.round(successes.length / missions.length * 100)}%`
                    : `${Math.floor(this.wave(cat.length + 3, 0.1, 75, 98))}%`,
            };
        }
        return result;
    }

    getHeartbeat() {
        return {
            status: 'active',
            active: true,
            lastPulse: new Date(Date.now() - 2000).toISOString(),
            currentMission: DEMO_MISSIONS[this.missionIndex % DEMO_MISSIONS.length],
            missionsRun: this.totalMissions,
            pid: 42847,
            loopState: 'running',
        };
    }
}
