// Modified: 2026-02-11T23:06:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora v2 — merge Fifth Element aesthetic + aurora smoke + engineering drawings
// NOTE: All AIs modifying this file must add a dated comment.
//
// AURORA THEME ENGINE v2
// ═══════════════════════════════════════════════════════════════════
// Design DNA fused from three sources:
//
// 1. FIFTH ELEMENT AESTHETIC:
//    - Deep cyan monochrome + hot copper/orange accents
//    - Halftone stipple dot patterns for texture
//    - Horizontal scan-line bars radiating outward
//    - Geometric block typography with inline details
//    - Particle star field on pure black
//    - Extreme luminance contrast
//
// 2. AURORA BOREALIS (EVERY COLOR):
//    - Full visible spectrum flowing organically
//    - Colors bleeding at junctions (volumetric glow)
//    - Organic smoke-like movement on black
//    - Alive, breathing, dynamic
//
// 3. ENGINEERING DRAWINGS:
//    - Blueprint dimension lines with measurements
//    - Section view markers (A—A, B—B)
//    - Callout leaders pointing to subsystems
//    - Title blocks with revision numbers
//    - Center lines (long-short-long dash)
//    - Cross-hatching for sections
//    - Parts lists / BOM tables
//    - Tolerance markings (±0.01)
//
// The dark/light slider (0=midnight, 1=arctic day) morphs ALL colors
// through perceptual HSL interpolation while preserving brand identity.

// ─── HSL Utilities ─────────────────────────────────────────────────────────

export interface HSL {
    h: number; // 0-360
    s: number; // 0-100
    l: number; // 0-100
}

/** Convert hex (0xRRGGBB) to HSL */
export function hexToHSL(hex: number): HSL {
    const r = ((hex >> 16) & 0xFF) / 255;
    const g = ((hex >> 8) & 0xFF) / 255;
    const b = (hex & 0xFF) / 255;
    const max = Math.max(r, g, b);
    const min = Math.min(r, g, b);
    const d = max - min;
    let h = 0;
    const l = (max + min) / 2;
    const s = d === 0 ? 0 : d / (1 - Math.abs(2 * l - 1));
    if (d !== 0) {
        if (max === r) h = ((g - b) / d + (g < b ? 6 : 0)) * 60;
        else if (max === g) h = ((b - r) / d + 2) * 60;
        else h = ((r - g) / d + 4) * 60;
    }
    return { h, s: s * 100, l: l * 100 };
}

/** Convert HSL to hex (0xRRGGBB) */
export function hslToHex(hsl: HSL): number {
    const s = hsl.s / 100;
    const l = hsl.l / 100;
    const c = (1 - Math.abs(2 * l - 1)) * s;
    const x = c * (1 - Math.abs((hsl.h / 60) % 2 - 1));
    const m = l - c / 2;
    let r = 0, g = 0, b = 0;
    const h = ((hsl.h % 360) + 360) % 360;
    if (h < 60) { r = c; g = x; }
    else if (h < 120) { r = x; g = c; }
    else if (h < 180) { g = c; b = x; }
    else if (h < 240) { g = x; b = c; }
    else if (h < 300) { r = x; b = c; }
    else { r = c; b = x; }
    return (Math.round((r + m) * 255) << 16) |
        (Math.round((g + m) * 255) << 8) |
        Math.round((b + m) * 255);
}

/** Convert hex to CSS color string */
export function hexToCSS(hex: number): string {
    return `#${hex.toString(16).padStart(6, '0')}`;
}

/** Shortest-arc HSL interpolation */
export function lerpHSL(a: HSL, b: HSL, t: number): HSL {
    let dh = b.h - a.h;
    if (dh > 180) dh -= 360;
    if (dh < -180) dh += 360;
    return {
        h: ((a.h + dh * t) % 360 + 360) % 360,
        s: a.s + (b.s - a.s) * t,
        l: a.l + (b.l - a.l) * t,
    };
}

/** Lerp two hex colors via HSL */
export function lerpColor(a: number, b: number, t: number): number {
    return hslToHex(lerpHSL(hexToHSL(a), hexToHSL(b), t));
}

// ═══════════════════════════════════════════════════════════════════
// FULL-SPECTRUM AURORA BAND (24 stops — EVERY COLOR, 15° intervals)
// Complete 360° hue wheel with zero gaps. Every visible colour.
// ═══════════════════════════════════════════════════════════════════

export const AURORA_SPECTRUM: HSL[] = [
    // ── REDS & WARM ─────────────────────────────────────────────
    { h: 0, s: 88, l: 52 },  //  0° Red (pure)
    { h: 15, s: 90, l: 52 },  // 15° Vermilion / red-orange
    { h: 30, s: 92, l: 52 },  // 30° Orange (Fifth Element copper zone)
    { h: 45, s: 90, l: 52 },  // 45° Amber / deep gold
    // ── YELLOWS ─────────────────────────────────────────────────
    { h: 60, s: 88, l: 52 },  // 60° Yellow (pure)
    { h: 75, s: 85, l: 50 },  // 75° Yellow-chartreuse
    // ── GREENS ──────────────────────────────────────────────────
    { h: 90, s: 82, l: 48 },  // 90° Chartreuse / lime
    { h: 105, s: 80, l: 46 },  //105° Yellow-green
    { h: 120, s: 78, l: 46 },  //120° Green (pure)
    { h: 135, s: 80, l: 46 },  //135° Spring green
    // ── TEALS & CYANS ───────────────────────────────────────────
    { h: 150, s: 82, l: 46 },  //150° Mint / sea green
    { h: 165, s: 85, l: 48 },  //165° Teal
    { h: 180, s: 88, l: 48 },  //180° Cyan (pure)
    { h: 195, s: 92, l: 50 },  //195° Light cyan (core aurora glow)
    // ── BLUES ───────────────────────────────────────────────────
    { h: 210, s: 90, l: 52 },  //210° Azure / sky blue
    { h: 225, s: 88, l: 52 },  //225° Blue (Fifth Element)
    { h: 240, s: 85, l: 52 },  //240° Blue (pure)
    { h: 255, s: 85, l: 50 },  //255° Blue-indigo
    // ── PURPLES & PINKS ─────────────────────────────────────────
    { h: 270, s: 85, l: 52 },  //270° Indigo / violet
    { h: 285, s: 88, l: 52 },  //285° Purple
    { h: 300, s: 82, l: 52 },  //300° Magenta (pure)
    { h: 315, s: 82, l: 52 },  //315° Magenta-rose
    { h: 330, s: 85, l: 52 },  //330° Rose / hot pink
    { h: 345, s: 88, l: 52 },  //345° Crimson / rose-red
];

/** Sample the aurora at position t (0-1, wraps seamlessly) */
export function sampleAurora(t: number): HSL {
    const w = ((t % 1) + 1) % 1;
    const idx = w * AURORA_SPECTRUM.length;
    const i = Math.floor(idx);
    const frac = idx - i;
    return lerpHSL(
        AURORA_SPECTRUM[i % AURORA_SPECTRUM.length],
        AURORA_SPECTRUM[(i + 1) % AURORA_SPECTRUM.length],
        frac,
    );
}

/** Get N evenly-spaced aurora colors */
export function getAuroraBand(count: number, offset = 0): number[] {
    return Array.from({ length: count }, (_, i) =>
        hslToHex(sampleAurora((i / count + offset) % 1))
    );
}

// ═══════════════════════════════════════════════════════════════════
// FIFTH ELEMENT TOKENS — cinematic cyber-noir palette
// ═══════════════════════════════════════════════════════════════════

export const FIFTH = {
    // Monochromatic blue spectrum (the face)
    CYAN_DEEP: 0x0A1929,  // Deepest shadow
    CYAN_DARK: 0x0D2847,  // Dark midtone
    CYAN_MID: 0x1565C0,  // Core blue
    CYAN_BRIGHT: 0x42A5F5,  // Highlights
    CYAN_GLOW: 0x90CAF9,  // Peak glow
    CYAN_WHITE: 0xE3F2FD,  // Near-white cyan

    // Copper/orange accent (scan lines, typography borders)
    COPPER_DARK: 0x8B4513,  // Deep copper
    COPPER_MID: 0xD4785A,  // Mid copper
    COPPER_BRIGHT: 0xF4A460,  // Bright copper/amber
    COPPER_HOT: 0xFF8C42,  // Hot orange accent
    COPPER_NEON: 0xFFAB40,  // Neon orange (scan line glow)

    // Halftone / stipple dots
    DOT_SIZE_MIN: 0.5,
    DOT_SIZE_MAX: 2.5,
    DOT_SPACING: 4,          // px between dot centers
    DOT_ALPHA: 0.15,       // base alpha for stipple field

    // Scan lines (horizontal bars radiating from focal point)
    SCAN_WIDTH: 60,         // px width of each bar
    SCAN_HEIGHT: 3,          // px height
    SCAN_GAP: 8,          // px between bars
    SCAN_ALPHA: 0.7,        // copper bar alpha
    SCAN_GLOW: 12,         // px glow radius

    // Star field
    STAR_COUNT: 200,
    STAR_SIZE_MIN: 0.5,
    STAR_SIZE_MAX: 1.5,
    STAR_ALPHA: 0.4,
} as const;

// ═══════════════════════════════════════════════════════════════════
// ENGINEERING DRAWING TOKENS
// ═══════════════════════════════════════════════════════════════════

export const ENGINEERING = {
    // Line styles
    DIMENSION_COLOR: 0x6B7280,   // Gray dimension lines
    DIMENSION_ALPHA: 0.5,
    DIMENSION_WIDTH: 1,          // px stroke width

    CENTERLINE_COLOR: 0x4B5563,   // Long-short-long dash
    CENTERLINE_ALPHA: 0.3,
    CENTERLINE_DASH: [20, 5, 5, 5],  // dash pattern [long, gap, short, gap]

    SECTION_MARKER_SIZE: 16,         // diameter of section circles (A, B)
    SECTION_COLOR: 0x98C1D9,
    SECTION_FONT: '12px',

    CALLOUT_COLOR: 0x78716C,   // Leader line to component label
    CALLOUT_ALPHA: 0.6,
    CALLOUT_ARROW_SIZE: 6,

    CROSSHATCH_ANGLE: 45,         // degrees
    CROSSHATCH_SPACING: 6,          // px
    CROSSHATCH_COLOR: 0x374151,
    CROSSHATCH_ALPHA: 0.15,

    TOLERANCE_FONT: '8px',
    TOLERANCE_COLOR: 0x6B7280,

    // Title block (bottom-right engineering drawing standard)
    TITLE_BLOCK: {
        WIDTH: 280,
        HEIGHT: 60,
        BORDER: 0x4B5563,
        BG: 0x0A0A0A,
        BG_ALPHA: 0.8,
        TITLE_TEXT: 'S.L.A.T.E. AURORA',
        REV: 'REV 5.0',
        SCALE_TEXT: 'SCALE: 1:1 @ 4K',
        DATE: 'FEB 2026',
        DRAWN_BY: 'AURORA ENGINE',
    },

    // Border frame
    BORDER_MARGIN: 20,     // px from canvas edge
    BORDER_COLOR: 0x374151,
    BORDER_ALPHA: 0.3,
    BORDER_WIDTH: 1,

    // Registration marks (corner targets)
    REG_SIZE: 12,
    REG_COLOR: 0x4B5563,
    REG_ALPHA: 0.4,
} as const;

// ═══════════════════════════════════════════════════════════════════
// ANIMATION SPEC — Interface Motion Language
// ═══════════════════════════════════════════════════════════════════

export const MOTION = {
    EASING: {
        STANDARD: 'Cubic.easeInOut',
        DECELERATE: 'Cubic.easeOut',
        ACCELERATE: 'Cubic.easeIn',
        SPRING: 'Back.easeOut',
        EXPO_OUT: 'Expo.easeOut',
        BOUNCE: 'Bounce.easeOut',
        CINEMATIC: 'Sine.easeInOut',  // Slow, dramatic reveals
    },
    DURATION: {
        INSTANT: 50,
        FAST: 150,
        NORMAL: 250,
        SLOW: 400,
        GLACIAL: 600,
        AMBIENT: 3000,
        REVEAL: 800,     // Element reveal
        MORPH: 1200,    // Color morph
        CINEMATIC: 2000,    // Dramatic title reveal
        SCAN: 100,     // Scan line sweep
    },
    STAGGER: {
        FAST: 30,
        NORMAL: 50,
        SLOW: 80,
        DRAMATIC: 120,
        BOOT: 200,     // Boot sequence stagger between stages
    },
} as const;

// ═══════════════════════════════════════════════════════════════════
// BRAND IDENTITY — Home hues in the aurora spectrum
// ═══════════════════════════════════════════════════════════════════

export interface BrandColors {
    primary: number;
    accent: number;
    glow: number;
    text: string;
    textDim: string;
}

export interface BrandDef {
    name: string;
    homeHue: number;
    saturation: number;
    lightness: number;
    icon: string;
    tagline: string;
}

export const BRANDS: Record<string, BrandDef> = {
    slate: {
        name: 'S.L.A.T.E. AURORA',
        homeHue: 195,
        saturation: 90,
        lightness: 52,
        icon: '◈',
        tagline: 'Synchronized Living Architecture for Technological Evolution',
    },
    antigravity: {
        name: 'ANTIGRAVITY',
        homeHue: 280,
        saturation: 85,
        lightness: 50,
        icon: '🌌',
        tagline: 'Agentic AI by Google DeepMind',
    },
    claude: {
        name: 'CLAUDE CODE',
        homeHue: 35,
        saturation: 88,
        lightness: 55,
        icon: '🧠',
        tagline: 'Anthropic MCP Inference',
    },
    copilot: {
        name: 'GITHUB COPILOT',
        homeHue: 160,
        saturation: 78,
        lightness: 48,
        icon: '🤖',
        tagline: 'AI Pair Programmer',
    },
    ollama: {
        name: 'OLLAMA',
        homeHue: 240,
        saturation: 78,
        lightness: 55,
        icon: '🦙',
        tagline: 'Local LLM Inference Engine',
    },
    phaser: {
        name: 'PHASER',
        homeHue: 340,
        saturation: 82,
        lightness: 50,
        icon: '⚡',
        tagline: 'HTML5 Game Framework',
    },
};

// ═══════════════════════════════════════════════════════════════════
// AURORA THEME ENGINE — Procedural Dark/Light Morphing
// ═══════════════════════════════════════════════════════════════════

export class AuroraTheme {
    /** 0.0 = midnight dark, 1.0 = arctic daylight */
    private _slider = 0.0;

    /** Animated aurora phase (continuous rotation through spectrum) */
    private _phase = 0;

    /** Phase rotation speed */
    readonly PHASE_SPEED = 0.05;

    get slider(): number { return this._slider; }
    set slider(v: number) { this._slider = Math.max(0, Math.min(1, v)); }

    get phase(): number { return this._phase; }

    tick(deltaSec: number): void {
        this._phase = (this._phase + deltaSec * this.PHASE_SPEED) % 1;
    }

    // ─── Backgrounds ───────────────────────────────────────────

    getBackground(): number {
        return hslToHex(lerpHSL(
            { h: 220, s: 30, l: 2 },   // Near-pure-black with blue tint
            { h: 220, s: 15, l: 95 },   // Cool white
            this._slider,
        ));
    }

    getSurface(): number {
        return hslToHex(lerpHSL(
            { h: 220, s: 25, l: 6 },
            { h: 220, s: 10, l: 92 },
            this._slider,
        ));
    }

    getSurfaceElevated(): number {
        return hslToHex(lerpHSL(
            { h: 220, s: 20, l: 10 },
            { h: 220, s: 8, l: 97 },
            this._slider,
        ));
    }

    // ─── Text ──────────────────────────────────────────────────

    getTextPrimary(): string {
        const l = this._slider < 0.5
            ? 88 + this._slider * 15
            : 12 - (this._slider - 0.5) * 10;
        return hexToCSS(hslToHex({ h: 220, s: 5, l }));
    }

    getTextSecondary(): string {
        return hexToCSS(hslToHex({ h: 220, s: 8, l: this._slider < 0.5 ? 50 : 40 }));
    }

    getTextMono(): string {
        return hexToCSS(hslToHex({ h: 195, s: 25, l: this._slider < 0.5 ? 65 : 30 }));
    }

    // ─── Brand Color Morphing ──────────────────────────────────

    getBrandColors(brandKey: string): BrandColors {
        const brand = BRANDS[brandKey];
        if (!brand) {
            return {
                primary: 0x888888, accent: 0xAAAAAA, glow: 0x666666,
                text: '#CCC', textDim: '#888'
            };
        }

        const s = this._slider;

        // Living-light phase shift: hue drifts gently with aurora animation
        const hueShift = Math.sin(this._phase * Math.PI * 2 + brand.homeHue * 0.01) * 6;
        const h = (brand.homeHue + hueShift + 360) % 360;

        // Saturation: vivid in dark, slightly muted in light
        const sat = brand.saturation * (1 - s * 0.18);

        // Lightness: bright against dark bg, deeper against light bg
        const primaryL = brand.lightness + (s > 0.5 ? -8 : 5);

        return {
            primary: hslToHex({ h, s: sat, l: primaryL }),
            accent: hslToHex({ h, s: sat * 0.8, l: primaryL + 15 }),
            glow: hslToHex({ h, s: sat, l: primaryL - 12 }),
            text: hexToCSS(hslToHex({ h, s: sat * 0.5, l: s < 0.5 ? Math.max(primaryL, 60) : Math.min(primaryL, 40) })),
            textDim: hexToCSS(hslToHex({ h, s: sat * 0.25, l: s < 0.5 ? 45 : 35 })),
        };
    }

    // ─── Aurora (animated full-spectrum) ───────────────────────

    getAuroraGradient(stops = 6): number[] {
        return getAuroraBand(stops, this._phase);
    }

    getAuroraColor(position: number): number {
        const hsl = sampleAurora((position + this._phase) % 1);
        hsl.l += this._slider * 18;
        hsl.s *= (1 - this._slider * 0.25);
        return hslToHex(hsl);
    }

    // ─── Fifth Element accents ─────────────────────────────────

    /** Copper/orange scan-line color, morphed by slider */
    getScanLineColor(): number {
        return lerpColor(FIFTH.COPPER_HOT, 0x8B6914, this._slider);
    }

    /** Main cyan glow, morphed by slider */
    getCyanGlow(): number {
        return lerpColor(FIFTH.CYAN_GLOW, 0x1565C0, this._slider);
    }

    // ─── Engineering line colors ───────────────────────────────

    getDimensionColor(): number {
        return lerpColor(ENGINEERING.DIMENSION_COLOR, 0x9CA3AF, this._slider);
    }

    getBorderColor(): number {
        return lerpColor(ENGINEERING.BORDER_COLOR, 0xD1D5DB, this._slider);
    }

    // ─── Grid ──────────────────────────────────────────────────

    getGridColor(): number {
        return hslToHex({ h: 220, s: 15, l: this._slider < 0.5 ? 12 : 82 });
    }

    getGridAlpha(): number { return this._slider < 0.5 ? 0.06 : 0.08; }

    // ─── Status (always readable) ──────────────────────────────

    getStatusActive(): number { return this.morphStatus(145, 78, 46); }
    getStatusPending(): number { return this.morphStatus(40, 82, 52); }
    getStatusError(): number { return this.morphStatus(0, 78, 50); }
    getStatusInfo(): number { return this.morphStatus(210, 82, 55); }

    private morphStatus(h: number, s: number, l: number): number {
        return hslToHex({ h, s, l: l + (this._slider > 0.5 ? -8 : 0) });
    }

    // ─── CSS Export ────────────────────────────────────────────

    toCSSVars(): string {
        const brand = this.getBrandColors('slate');
        return [
            `--aurora-bg: ${hexToCSS(this.getBackground())}`,
            `--aurora-surface: ${hexToCSS(this.getSurface())}`,
            `--aurora-surface-el: ${hexToCSS(this.getSurfaceElevated())}`,
            `--aurora-text: ${this.getTextPrimary()}`,
            `--aurora-text-dim: ${this.getTextSecondary()}`,
            `--aurora-text-mono: ${this.getTextMono()}`,
            `--aurora-primary: ${hexToCSS(brand.primary)}`,
            `--aurora-accent: ${hexToCSS(brand.accent)}`,
            `--aurora-grid: ${hexToCSS(this.getGridColor())}`,
            `--aurora-slider: ${this._slider}`,
        ].join('; ');
    }
}

// Singleton
export const aurora = new AuroraTheme();

// ═══════════════════════════════════════════════════════════════════
// TYPOGRAPHY — Unique fonts, no system defaults
// ═══════════════════════════════════════════════════════════════════

export const FONTS = {
    /** Display / hero / titles — geometric sans with authority */
    DISPLAY: '"Outfit", "Inter", sans-serif',
    /** Body / UI text — clean proportional */
    BODY: '"Inter", sans-serif',
    /** Code / terminal / engineering labels */
    MONO: '"JetBrains Mono", "Fira Code", monospace',
    /** Labels / tags / small caps */
    LABEL: '"Outfit", "Inter", sans-serif',
} as const;

export const WEIGHT = {
    LIGHT: '300',
    REGULAR: '400',
    MEDIUM: '500',
    SEMIBOLD: '600',
    BOLD: '700',
    BLACK: '900',
} as const;

// ═══════════════════════════════════════════════════════════════════
// SOUND CUES — UI audio event definitions
// ═══════════════════════════════════════════════════════════════════

export const SOUND_CUES = {
    BOOT_STAGE: { freq: 440, type: 'sine' as OscillatorType, duration: 80, gain: 0.08 },
    BOOT_DONE: { freq: 880, type: 'sine' as OscillatorType, duration: 200, gain: 0.12 },
    CLICK: { freq: 1200, type: 'square' as OscillatorType, duration: 30, gain: 0.04 },
    HOVER: { freq: 800, type: 'sine' as OscillatorType, duration: 20, gain: 0.02 },
    SLIDER_TICK: { freq: 600, type: 'triangle' as OscillatorType, duration: 15, gain: 0.03 },
    STATUS_OK: { freq: 520, type: 'sine' as OscillatorType, duration: 100, gain: 0.06 },
    STATUS_WARN: { freq: 330, type: 'sawtooth' as OscillatorType, duration: 150, gain: 0.05 },
    STATUS_ERROR: { freq: 220, type: 'sawtooth' as OscillatorType, duration: 300, gain: 0.08 },
    SCAN_SWEEP: { freq: 2000, type: 'sine' as OscillatorType, duration: 500, gain: 0.02 },
} as const;

/** Play a UI sound cue using Web Audio API */
export function playSoundCue(cue: typeof SOUND_CUES[keyof typeof SOUND_CUES]): void {
    try {
        const ctx = new (window.AudioContext || (window as any).webkitAudioContext)();
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = cue.type;
        osc.frequency.setValueAtTime(cue.freq, ctx.currentTime);
        osc.frequency.exponentialRampToValueAtTime(
            cue.freq * 0.5, ctx.currentTime + cue.duration / 1000,
        );
        gain.gain.setValueAtTime(cue.gain, ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + cue.duration / 1000);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start();
        osc.stop(ctx.currentTime + cue.duration / 1000);
    } catch {
        // Audio not available — silent fallback
    }
}
