// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: Dashboard config replacing game config (spec 028 v2 pivot)

import type { NavNode } from './types';

/** SLATE Design Token mapping — locked to .slate_identity/design-tokens.json */
export const SLATE = {
    // Canvas — 16:9 at high density for 244Hz target
    CANVAS_WIDTH: 1280,
    CANVAS_HEIGHT: 720,

    // Version
    VERSION: '2.0.0',
    SPEC: '028-phaser-dashboard',

    // API
    API_ENDPOINT: 'http://127.0.0.1:8080',
    API_TIMEOUT_MS: 3000,
    WS_ENDPOINT: 'ws://127.0.0.1:8080/ws',
    POLL_INTERVAL_MS: 10000,
    ML_FLUSH_INTERVAL_MS: 30000,

    // Design Tokens (bidirectional with design-tokens.json)
    COLOR: {
        PRIMARY:          0xB85A3C,
        PRIMARY_LIGHT:    0xD4785A,
        PRIMARY_DARK:     0x8B4530,
        BLUEPRINT_BG:     0x0D1B2A,
        BLUEPRINT_GRID:   0x1B3A4B,
        BLUEPRINT_ACCENT: 0x98C1D9,
        SURFACE:          0x0A0A0A,
        SURFACE_ELEVATED: 0x1A1A1A,
        ON_SURFACE:       0xE7E0D8,
        ON_SURFACE_DIM:   0x78716C,
        JEWEL_ACTIVE:     0x22C55E,
        JEWEL_PENDING:    0xD4A054,
        JEWEL_ERROR:      0xC47070,
        JEWEL_INACTIVE:   0x6B7280,
        PARTICLE_GLOW:    0x98C1D9,
        GRID_LINE:        0x1B3A4B,
        NODE_RING:        0xB85A3C,
        CONNECTION:       0x2A4A5B,
    },

    // CSS hex versions for Phaser text styles
    HEX: {
        PRIMARY:          '#B85A3C',
        PRIMARY_LIGHT:    '#D4785A',
        PRIMARY_DARK:     '#8B4530',
        BLUEPRINT_BG:     '#0D1B2A',
        BLUEPRINT_ACCENT: '#98C1D9',
        ON_SURFACE:       '#E7E0D8',
        ON_SURFACE_DIM:   '#78716C',
        JEWEL_ACTIVE:     '#22C55E',
        JEWEL_PENDING:    '#D4A054',
        JEWEL_ERROR:      '#C47070',
        JEWEL_INACTIVE:   '#6B7280',
    },

    // Typography
    FONT: {
        HEADING: '"Inter", "Segoe UI", system-ui, sans-serif',
        BODY:    '"Inter", "Segoe UI", system-ui, sans-serif',
        MONO:    '"JetBrains Mono", "Cascadia Code", "Consolas", monospace',
    },

    // Grid
    GRID_UNIT: 4,
    GRID_SIZE: 32,

    // Tactile feedback durations (ms)
    TACTILE: {
        HOVER_SCALE:    50,
        CLICK_DEPRESS:  80,
        CLICK_RELEASE:  120,
        GLOW_PULSE:     600,
        SHAKE_DURATION: 200,
        SHAKE_INTENSITY: 4,
        TRANSITION:     300,
    },

    // Performance
    TARGET_FPS: 244,

    // Cache key
    CACHE_KEY: 'slate-dashboard-cache-v1',
} as const;

/** Navigation nodes for HubScene hexagonal layout */
export const NAV_NODES: NavNode[] = [
    { key: 'workflow',  label: 'Workflow',   icon: '\u2699', scene: 'WorkflowScene',     statusKey: 'tasks' },
    { key: 'agents',    label: 'Agents',     icon: '\u2726', scene: 'AgentScene',        statusKey: 'agents' },
    { key: 'techtree',  label: 'Tech Tree',  icon: '\u2B22', scene: 'TechTreeScene',     statusKey: 'specs' },
    { key: 'inference', label: 'Inference',  icon: '\u269B', scene: 'InferenceScene',    statusKey: 'models' },
    { key: 'analytics', label: 'Analytics',  icon: '\u2261', scene: 'AnalyticsScene',    statusKey: 'analytics' },
    { key: 'control',   label: 'Control',    icon: '\u2630', scene: 'ControlPanelScene', statusKey: 'services' },
];

/** Status color mapping */
export function statusColor(status: string): number {
    switch (status) {
        case 'healthy': case 'running': case 'active': case 'complete':
            return SLATE.COLOR.JEWEL_ACTIVE;
        case 'degraded': case 'pending': case 'in_progress': case 'idle':
            return SLATE.COLOR.JEWEL_PENDING;
        case 'offline': case 'error': case 'failed': case 'stopped':
            return SLATE.COLOR.JEWEL_ERROR;
        default:
            return SLATE.COLOR.JEWEL_INACTIVE;
    }
}

/** URL hash → Phaser scene mapping for deep linking */
export const HASH_ROUTES: Record<string, string> = {
    '':           'LandingScene',
    'landing':    'LandingScene',
    'home':       'LandingScene',
    'about':      'AboutScene',
    'how':        'AboutScene',
    'architecture': 'AboutScene',
    'brand':      'BrandScene',
    'design':     'BrandScene',
    'learn':      'LearnScene',
    'getting-started': 'LearnScene',
    'hub':        'HubScene',
    'dashboard':  'HubScene',
    'workflow':   'WorkflowScene',
    'tasks':      'WorkflowScene',
    'agents':     'AgentScene',
    'techtree':   'TechTreeScene',
    'tech-tree':  'TechTreeScene',
    'inference':  'InferenceScene',
    'models':     'InferenceScene',
    'analytics':  'AnalyticsScene',
    'control':    'ControlPanelScene',
    'settings':   'ControlPanelScene',
};

/** Status color CSS hex */
export function statusHex(status: string): string {
    switch (status) {
        case 'healthy': case 'running': case 'active': case 'complete':
            return SLATE.HEX.JEWEL_ACTIVE;
        case 'degraded': case 'pending': case 'in_progress': case 'idle':
            return SLATE.HEX.JEWEL_PENDING;
        case 'offline': case 'error': case 'failed': case 'stopped':
            return SLATE.HEX.JEWEL_ERROR;
        default:
            return SLATE.HEX.JEWEL_INACTIVE;
    }
}
