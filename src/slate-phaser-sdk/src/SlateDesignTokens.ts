// Modified: 2026-02-12T06:00:00Z | Author: COPILOT | Change: SLATE design token system for Phaser — matches design-tokens.json

/**
 * SLATE Design Tokens as Phaser-compatible hex integers (0xRRGGBB).
 * Source of truth: design-tokens.json in workspace root.
 */
export const SLATE_COLORS = {
    // Primary copper (Da Vinci warm tones)
    PRIMARY:       0xB85A3C,
    PRIMARY_LIGHT: 0xD4785A,
    PRIMARY_DARK:  0x8B4530,

    // Blueprint depths (Turner atmospheric)
    BLUEPRINT_BG:     0x0D1B2A,
    BLUEPRINT_GRID:   0x1B3A4B,
    BLUEPRINT_ACCENT: 0x98C1D9,

    // Surface tones
    SURFACE:          0x0A0A0A,
    SURFACE_ELEVATED: 0x1A1A1A,
    ON_SURFACE:       0xE7E0D8,
    ON_SURFACE_DIM:   0x78716C,

    // Status jewels
    JEWEL_ACTIVE:   0x22C55E,
    JEWEL_PENDING:  0xD4A054,
    JEWEL_ERROR:    0xC47070,
    JEWEL_INACTIVE: 0x6B7280,

    // Phaser rendering
    PARTICLE_GLOW:   0x98C1D9,
    GRID_LINE:       0x1B3A4B,
    NODE_RING:       0xB85A3C,
    CONNECTION_LINE: 0x2A4A5B,

    // Agent colors (matches agent routing)
    AGENT_ALPHA:      0xD4785A,
    AGENT_BETA:       0x22C55E,
    AGENT_GAMMA:      0x98C1D9,
    AGENT_DELTA:      0xD4A054,
    AGENT_COPILOT:    0xB85A3C,
    AGENT_ANTIGRAVITY:0x9333EA,
    AGENT_CLAUDE:     0xF59E0B,
    AGENT_OLLAMA:     0x6366F1,
} as const;

/**
 * Utility class for applying SLATE design tokens in Phaser scenes.
 */
export class SlateDesignTokens {
    /**
     * Convert a SLATE hex integer to CSS hex string.
     */
    static toCSSHex(color: number): string {
        return `#${color.toString(16).padStart(6, '0')}`;
    }

    /**
     * Get Phaser text style matching SLATE design system.
     */
    static headingStyle(size: number = 48): Phaser.Types.GameObjects.Text.TextStyle {
        return {
            fontFamily: '"Segoe UI", system-ui, -apple-system, sans-serif',
            fontSize: `${size}px`,
            fontStyle: 'bold',
            color: SlateDesignTokens.toCSSHex(SLATE_COLORS.PRIMARY),
            stroke: SlateDesignTokens.toCSSHex(SLATE_COLORS.BLUEPRINT_BG),
            strokeThickness: 3,
        };
    }

    /**
     * Get Phaser text style for body/label text.
     */
    static bodyStyle(size: number = 14): Phaser.Types.GameObjects.Text.TextStyle {
        return {
            fontFamily: '"Segoe UI", system-ui, sans-serif',
            fontSize: `${size}px`,
            color: SlateDesignTokens.toCSSHex(SLATE_COLORS.ON_SURFACE),
        };
    }

    /**
     * Get Phaser text style for monospace/code text.
     */
    static monoStyle(size: number = 12): Phaser.Types.GameObjects.Text.TextStyle {
        return {
            fontFamily: '"Courier New", "Consolas", monospace',
            fontSize: `${size}px`,
            color: SlateDesignTokens.toCSSHex(SLATE_COLORS.BLUEPRINT_ACCENT),
        };
    }

    /**
     * Get the SLATE color for an agent by ID.
     */
    static agentColor(agentId: string): number {
        const map: Record<string, number> = {
            alpha: SLATE_COLORS.AGENT_ALPHA,
            beta: SLATE_COLORS.AGENT_BETA,
            gamma: SLATE_COLORS.AGENT_GAMMA,
            delta: SLATE_COLORS.AGENT_DELTA,
            copilot: SLATE_COLORS.AGENT_COPILOT,
            antigrav: SLATE_COLORS.AGENT_ANTIGRAVITY,
            antigravity: SLATE_COLORS.AGENT_ANTIGRAVITY,
            claude: SLATE_COLORS.AGENT_CLAUDE,
            ollama: SLATE_COLORS.AGENT_OLLAMA,
        };
        return map[agentId.toLowerCase()] ?? SLATE_COLORS.ON_SURFACE_DIM;
    }
}
