// Modified: 2026-02-11T20:20:00-05:00 | Author: Gemini (Antigravity) | Change: Full design-tokens.json expansion + commercial config + SDK config
// Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Add SLATE_TOKENS aliases + DASHBOARD_CONFIG for dashboard mode
// NOTE: All AIs modifying this file must add a dated comment.
// Shared configuration matching design-tokens.json and SLATE design system

// ─── PRIMARY DESIGN TOKENS ──────────────────────────────────────────────────
// ALL colors from design-tokens.json — use as highlights on translucent surfaces

export const SLATE_TOKENS = {
    // Primary copper (Da Vinci warm tones)
    PRIMARY: 0xB85A3C,
    PRIMARY_LIGHT: 0xD4785A,
    PRIMARY_DARK: 0x8B4530,
    COPPER_PRIMARY: 0xB85A3C,
    COPPER_LIGHT: 0xD4785A,
    COPPER_DARK: 0x8B4530,

    // Primary containers
    PRIMARY_CONTAINER_LIGHT: 0xFFE4D9,
    PRIMARY_CONTAINER_DARK: 0x5C2E1E,
    ON_PRIMARY_LIGHT: 0xFFFFFF,
    ON_PRIMARY_DARK: 0x2A1508,

    // Blueprint depths (Turner atmospheric)
    BLUEPRINT_BG: 0x0D1B2A,
    BLUEPRINT_GRID: 0x1B3A4B,
    BLUEPRINT_ACCENT: 0x98C1D9,
    BLUEPRINT_NODE: 0xE0FBFC,

    // Surface
    SURFACE: 0x0A0A0A,
    SURFACE_ELEVATED: 0x1A1A1A,
    SURFACE_LIGHT: 0xFBF8F6,
    SURFACE_DARK: 0x1A1816,
    SURFACE_VARIANT_LIGHT: 0xF0EBE7,
    SURFACE_VARIANT_DARK: 0x2A2624,
    ON_SURFACE: 0xE7E0D8,
    ON_SURFACE_DIM: 0x78716C,
    ON_SURFACE_LIGHT: 0x1C1B1A,
    ON_SURFACE_VARIANT_LIGHT: 0x4D4845,
    ON_SURFACE_VARIANT_DARK: 0xCAC4BF,

    // Outline
    OUTLINE_LIGHT: 0x7D7873,
    OUTLINE_DARK: 0x968F8A,
    OUTLINE_VARIANT_LIGHT: 0xCFC8C3,
    OUTLINE_VARIANT_DARK: 0x4D4845,

    // Status jewels
    JEWEL_ACTIVE: 0x22C55E,
    JEWEL_PENDING: 0xD4A054,
    JEWEL_ERROR: 0xC47070,
    JEWEL_INACTIVE: 0x6B7280,

    // Step states
    STEP_ACTIVE: 0x3B82F6,
    STEP_COMPLETE: 0x22C55E,
    STEP_PENDING: 0x9CA3AF,
    STEP_ERROR: 0xEF4444,

    // Semantic status
    STATUS_ACTIVE: 0x4CAF50,
    STATUS_PENDING: 0xFF9800,
    STATUS_ERROR: 0xF44336,
    STATUS_INFO: 0x2196F3,

    // Watchmaker metals — premium accents
    WATCHMAKER_COPPER: 0xB87333,
    WATCHMAKER_BRASS: 0xC9A959,
    WATCHMAKER_STEEL: 0x71797E,
    WATCHMAKER_GOLD: 0xDAA520,
    JEWEL_RUBY: 0xE0115F,
    JEWEL_EMERALD: 0x50C878,
    JEWEL_SAPPHIRE: 0x0F52BA,

    // Slate stone texture
    STONE_ANTHRACITE: 0x2A2D2F,
    STONE_DEEP_SHADOW: 0x1E2022,
    STONE_MID_BLUE_GRAY: 0x3D4347,
    STONE_STRATIFICATION: 0x5A5E62,
    STONE_VEIN_LINE: 0x6B7075,
    STONE_WET_HIGHLIGHT: 0x848990,

    // Phaser-specific
    PARTICLE_GLOW: 0x98C1D9,
    GRID_LINE: 0x1B3A4B,
    NODE_RING: 0xB85A3C,
    CONNECTION_LINE: 0x2A4A5B,
} as const;

// Modified: 2026-02-12T01:23:00-05:00 | Author: Gemini (Antigravity)
// Change: CLEAR GLASS — panels now visibly frosted, not invisible
export const GLASS = {
    BG: 'rgba(255,255,255,0.10)',
    BG_HOVER: 'rgba(255,255,255,0.16)',
    BORDER: 'rgba(255,255,255,0.18)',
    BORDER_HOVER: 'rgba(184,90,60,0.55)',
    SHINE: 'rgba(255,255,255,0.12)',
    BLUR: 16,
    // Phaser numeric equivalents
    BG_ALPHA: 0.10,
    BG_HOVER_ALPHA: 0.16,
    BORDER_ALPHA: 0.18,
    BORDER_HOVER_ALPHA: 0.55,
    SHINE_ALPHA: 0.12,
} as const;

// ─── MOTION TOKENS ─────────────────────────────────────────────────────────

export const MOTION = {
    EASING: {
        STANDARD: 'Cubic.easeInOut',
        DECELERATE: 'Cubic.easeOut',
        ACCELERATE: 'Cubic.easeIn',
        SPRING: 'Back.easeOut',
        EXPO_OUT: 'Expo.easeOut',
        BOUNCE: 'Bounce.easeOut',
    },
    DURATION: {
        INSTANT: 50,
        FAST: 150,
        NORMAL: 250,
        SLOW: 400,
        GLACIAL: 600,
        AMBIENT: 3000,
        REVEAL: 800,
        MORPH: 1200,
    },
    STAGGER: {
        FAST: 30,
        NORMAL: 50,
        SLOW: 80,
        DRAMATIC: 120,
    },
} as const;

// ─── LANDING/GAME CONFIG ───────────────────────────────────────────────────

export const LANDING_CONFIG = {
    VERSION: '4.0.0',
    CANVAS_WIDTH: 1920,
    CANVAS_HEIGHT: 1080,

    // Agent node positions (normalized 0-1, scaled at runtime)
    AGENTS: [
        { id: 'alpha', name: 'ALPHA', role: 'Coding', icon: '⚡', color: 0xD4785A, x: 0.2, y: 0.35 },
        { id: 'beta', name: 'BETA', role: 'Testing', icon: '🧪', color: 0x22C55E, x: 0.35, y: 0.55 },
        { id: 'gamma', name: 'GAMMA', role: 'Planning', icon: '📐', color: 0x98C1D9, x: 0.5, y: 0.3 },
        { id: 'delta', name: 'DELTA', role: 'Bridge', icon: '🔌', color: 0xD4A054, x: 0.65, y: 0.55 },
        { id: 'copilot', name: 'COPILOT', role: 'Orchestrator', icon: '🤖', color: 0xB85A3C, x: 0.5, y: 0.5 },
        { id: 'antigrav', name: 'ANTIGRAVITY', role: 'Architect', icon: '🌌', color: 0x9333EA, x: 0.8, y: 0.35 },
        { id: 'claude', name: 'CLAUDE CODE', role: 'Inference', icon: '🧠', color: 0xF59E0B, x: 0.35, y: 0.3 },
        { id: 'ollama', name: 'OLLAMA', role: 'Local LLM', icon: '🦙', color: 0x6366F1, x: 0.65, y: 0.3 },
    ],

    // Connections between agents (adjacency)
    CONNECTIONS: [
        ['copilot', 'alpha'],
        ['copilot', 'beta'],
        ['copilot', 'gamma'],
        ['copilot', 'delta'],
        ['copilot', 'antigrav'],
        ['copilot', 'claude'],
        ['copilot', 'ollama'],
        ['alpha', 'beta'],
        ['gamma', 'claude'],
        ['delta', 'ollama'],
        ['antigrav', 'alpha'],
    ],

    // Particle config
    PARTICLE_COUNT: 80,
    GRID_SPACING: 60,
    GRID_ALPHA: 0.08,

    // SLATE API (for live status — ONLY used when running locally)
    API_ENDPOINT: 'http://127.0.0.1:8080',
    API_TIMEOUT_MS: 2000,
} as const;

/**
 * Returns true only when running on localhost (dev server).
 * When false, no fetch() calls to localhost should be made —
 * this prevents the "wants to access your local network" browser prompt
 * on the public GitHub Pages site.
 */
export function isLocalDev(): boolean {
    const host = window.location.hostname;
    return host === '127.0.0.1' || host === 'localhost';
}

// ─── DASHBOARD CONFIG ──────────────────────────────────────────────────────

export const DASHBOARD_CONFIG = {
    // Polling intervals (ms)
    STATUS_POLL_MS: 5000,
    GPU_POLL_MS: 2000,
    WORKFLOW_POLL_MS: 5000,

    // GPU history graph
    GPU_HISTORY_SECONDS: 60,
    GPU_HISTORY_SAMPLE_MS: 2000,

    // Workflow pagination
    WORKFLOW_PAGE_SIZE: 12,

    // Scene transitions
    SCENE_FADE_MS: 200,

    // NavBar height (reserved at bottom)
    NAV_BAR_HEIGHT: 40,
} as const;

// ─── COMMERCIAL MARKETING CONFIG ──────────────────────────────────────────

export const COMMERCIAL_CONFIG = {
    // Hero section
    HEADLINE: 'Your AI Agents. Working Together.',
    SUBHEADLINE: 'HARDWARE · SOFTWARE · TOKENWARE',
    VALUE_PROP: 'SLATE orchestrates Claude Code, GitHub Copilot, and Antigravity — on your local hardware, with zero cloud costs.',

    // CTA buttons
    CTAS: [
        { label: '⭐ Star on GitHub', url: 'https://github.com/SynchronizedLivingArchitecture/S.L.A.T.E', primary: true },
        { label: '◫ Live Console', scene: 'DashboardScene', primary: false },
        { label: '📖 Learn', scene: 'LearnScene', primary: false },
    ],

    // Features (5 cards — Miller's Law)
    FEATURES: [
        { icon: '🔗', title: 'Unify Agents', desc: 'Claude, Copilot, and Antigravity share context', color: 0xB87333 },
        { icon: '🖥️', title: 'Run Locally', desc: 'All inference on your GPU, zero cloud costs', color: 0xDAA520 },
        { icon: '🔒', title: 'Stay Private', desc: 'Your code never leaves your machine', color: 0x50C878 },
        { icon: '📊', title: 'See Everything', desc: 'GPU dashboard with live system metrics', color: 0x0F52BA },
        { icon: '🚀', title: 'Ship Faster', desc: 'Autonomous task routing to best agent', color: 0xE0115F },
    ],

    // GitHub public API
    GITHUB_REPO: 'SynchronizedLivingArchitecture/S.L.A.T.E',
    GITHUB_API: 'https://api.github.com/repos/SynchronizedLivingArchitecture/S.L.A.T.E',
} as const;

// ─── SDK CONFIG ────────────────────────────────────────────────────────────
// Integrations for Copilot, Claude Code, and Antigravity SDKs

export const SDK_CONFIG = {
    // Claude Code SDK (Spec 017)
    CLAUDE: {
        LABEL: 'Claude Code',
        COLOR: 0xF59E0B,
        ICON: '🧠',
        SDK: 'claude-agent-sdk',
        CAPABILITIES: ['MCP Tools', 'ActionGuard Hooks', 'Subagents', 'Session Mgmt'],
    },
    // GitHub Copilot SDK
    COPILOT: {
        LABEL: 'GitHub Copilot',
        COLOR: 0xB85A3C,
        ICON: '🤖',
        SDK: 'copilot-extensions-sdk',
        CAPABILITIES: ['Code Completion', 'Chat Extensions', 'Agent Mode', 'Workspace Context'],
    },
    // Antigravity SDK (Gemini)
    ANTIGRAVITY: {
        LABEL: 'Antigravity',
        COLOR: 0x9333EA,
        ICON: '🌌',
        SDK: 'antigravity-sdk',
        CAPABILITIES: ['Browser Agent', 'Terminal Agent', 'Task Boundary', 'Image Gen'],
    },
} as const;

// ─── TECH TREE CONFIG ──────────────────────────────────────────────────────
// Science/Research unlock tree
export const TECH_TREE = [
    {
        id: 'basic_agents', name: 'Basic Agents', icon: '🤖', description: 'Unlock core agent capabilities.',
        x: 0.5, y: 0.2, category: 'foundation', state: 'unlocked', cost: 0,
        children: ['memory', 'tools', 'perception']
    },
    {
        id: 'memory', name: 'Memory', icon: '🧠', description: 'Persistent vector database access.',
        x: 0.3, y: 0.4, category: 'ai', state: 'unlocked', cost: 100,
        children: ['long_term', 'reflection']
    },
    {
        id: 'tools', name: 'Tool Use', icon: '🛠️', description: 'Ability to execute external commands.',
        x: 0.5, y: 0.4, category: 'ai', state: 'unlocked', cost: 100,
        children: ['browser', 'terminal']
    },
    {
        id: 'perception', name: 'Perception', icon: '👁️', description: 'Multimodal input processing.',
        x: 0.7, y: 0.4, category: 'ai', state: 'locked', cost: 150,
        children: ['vision']
    },
    {
        id: 'long_term', name: 'Long Term', icon: '📚', description: 'Infinite context window simulation.',
        x: 0.2, y: 0.6, category: 'advanced', state: 'locked', cost: 300, children: []
    },
    {
        id: 'reflection', name: 'Reflection', icon: '🪞', description: 'Self-correction loops.',
        x: 0.35, y: 0.6, category: 'advanced', state: 'locked', cost: 300, children: []
    },
    {
        id: 'browser', name: 'Browser', icon: '🌐', description: 'Web interaction and scraping.',
        x: 0.5, y: 0.6, category: 'tools', state: 'locked', cost: 200, children: []
    },
    {
        id: 'terminal', name: 'Terminal', icon: '💻', description: 'System command execution.',
        x: 0.6, y: 0.6, category: 'tools', state: 'unlocked', cost: 200, children: ['security']
    },
    {
        id: 'security', name: 'Security', icon: '🔒', description: 'Sandboxed execution environment.',
        x: 0.6, y: 0.8, category: 'advanced', state: 'locked', cost: 500, children: []
    },
    {
        id: 'vision', name: 'Computer Vision', icon: '📷', description: 'Image analysis and understanding.',
        x: 0.8, y: 0.6, category: 'perception', state: 'locked', cost: 400, children: []
    },
] as const;
