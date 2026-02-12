/**
 * ═══════════════════════════════════════════════════════════════════════════════
 * DEPRECATED — This custom engine is superseded by Phaser 3 (Spec 028 FR-001, FR-011)
 * ═══════════════════════════════════════════════════════════════════════════════
 *
 * Migration: npm create @phaserjs/game@latest forge-of-slate
 * New source: src/forge-of-slate/ (Phaser CLI + Vite project)
 * This directory (src/forge/) is retained as reference only.
 *
 * THE FORGE OF SLATE — AI-Driven 2.5D Dungeon Scroller
 * Spec 028 | S.L.A.T.E. Project File
 *
 * Art: 8-bit Da Vinci (sfumato dithering) + Turner (atmospheric fog)
 * Combat: D&D d20 mechanics with chemistry/engineering magic
 * AI: Local Ollama inference for NPC dialogue, narration, cutscenes
 * Death: Permanent. The timeline resets.
 *
 * Built with Spec-Kit | Theme-locked to SLATE Design System
 * ═══════════════════════════════════════════════════════════════════════════════
 */

var FORGE = FORGE || {};

// Version & build info
FORGE.VERSION = '0.1.0';
FORGE.SPEC = '028-project-dragon-game';
FORGE.BUILD_DATE = '2026-02-10';

// Runtime flags
FORGE.DEBUG = false;
FORGE.CONNECTED = false;
FORGE.OFFLINE_CONTENT = null;
FORGE.READY = false;

// SLATE Design Token mapping (from .slate_identity/design-tokens.json)
// These are the 16-color Da Vinci/Turner palette constrained to 8-bit
FORGE.TOKENS = {
    // Primary copper (Da Vinci warm tones)
    PRIMARY: '#B85A3C',
    PRIMARY_LIGHT: '#D4785A',
    PRIMARY_DARK: '#8B4530',

    // Blueprint depths (Turner atmospheric)
    BLUEPRINT_BG: '#0D1B2A',
    BLUEPRINT_GRID: '#1B3A4B',
    BLUEPRINT_ACCENT: '#98C1D9',

    // Surface & text (parchment)
    SURFACE: '#0A0A0A',
    SURFACE_ELEVATED: '#1A1A1A',
    ON_SURFACE: '#E7E0D8',
    ON_SURFACE_DIM: '#78716C',

    // Status jewels
    JEWEL_ACTIVE: '#22C55E',
    JEWEL_PENDING: '#D4A054',
    JEWEL_ERROR: '#C47070',
    JEWEL_INACTIVE: '#6B7280',

    // 8-bit game-specific
    PIXEL_SKIN: '#D4A574',
    PIXEL_CLOTH: '#5D5D74',
    PIXEL_NATURE: '#6B8E23',
};

// Game constants
FORGE.TILE_SIZE = 16;
FORGE.SPRITE_SIZE = 16;
FORGE.BOSS_SPRITE_SIZE = 32;
FORGE.CANVAS_SCALE = 3;  // Pixel-perfect upscaling
FORGE.TARGET_FPS = 60;
FORGE.SAVE_KEY = 'forge-save-v1';
FORGE.CHECKSUM_KEY = 'forge-checksum-v1';

// AI endpoint configuration
FORGE.AI_ENDPOINT = 'http://127.0.0.1:8080';
FORGE.AI_TIMEOUT_MS = 3000;
FORGE.OFFLINE_CONTENT_PATH = 'data/forge-content.json';

// Game balance constants
FORGE.MAX_INVENTORY = 20;
FORGE.MAX_ACTIVE_SKILLS = 4;
FORGE.XP_PER_LEVEL = function(level) {
    return Math.floor(100 * Math.pow(1.5, level - 1));
};
FORGE.ROOMS_PER_CHAPTER = [3, 3, 3, 3, 3]; // 15 rooms total, 5 chapters

// Permission tier mapping (matches SLATE permission_gate.py)
FORGE.PERMISSION_TIERS = {
    OBSERVER: 0,    // Sage NPC — read-only hints
    ADVISOR: 1,     // Alchemist NPC — suggests recipes
    COLLABORATOR: 2, // Blacksmith NPC — crafts items
    EXECUTOR: 3,    // (reserved)
    ARCHITECT: 4,   // Architect NPC — restructures dungeon
    AUTONOMOUS: 5,  // Dragon — full combat AI agency
};

// D&D dice constants
FORGE.D4 = 4;
FORGE.D6 = 6;
FORGE.D8 = 8;
FORGE.D10 = 10;
FORGE.D12 = 12;
FORGE.D20 = 20;

/**
 * Roll a die.
 * @param {number} sides - Number of sides (4, 6, 8, 10, 12, 20)
 * @returns {number} Roll result (1 to sides inclusive)
 */
FORGE.roll = function(sides) {
    return Math.floor(Math.random() * sides) + 1;
};

/**
 * Roll multiple dice and sum.
 * @param {number} count - Number of dice
 * @param {number} sides - Sides per die
 * @returns {number} Total
 */
FORGE.rollMultiple = function(count, sides) {
    var total = 0;
    for (var i = 0; i < count; i++) {
        total += FORGE.roll(sides);
    }
    return total;
};

/**
 * Simple string hash for save checksum.
 * @param {string} str
 * @returns {string} hex hash
 */
FORGE.hash = function(str) {
    var hash = 0;
    for (var i = 0; i < str.length; i++) {
        var chr = str.charCodeAt(i);
        hash = ((hash << 5) - hash) + chr;
        hash |= 0;
    }
    return Math.abs(hash).toString(16);
};
