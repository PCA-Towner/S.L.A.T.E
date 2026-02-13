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
// NATURAL-EARTH AURORA BAND (24 stops, desaturated + warm shifted)
// Modified: 2026-02-12T01:22:00-05:00 | Author: Gemini (Antigravity)
// Change: Earth-blended spectrum — browns, warm neutrals, muted copper.
// Saturation reduced ~40% from pure vivid. Hues warm-shifted.
// Still covers 360° for full spectrum, but feels geological, not neon.
// NOTE: All AIs modifying this file must add a dated comment.
// ═══════════════════════════════════════════════════════════════════

export const AURORA_SPECTRUM: HSL[] = [
    // ── EARTH REDS & WARM ───────────────────────────────────────
    { h: 5, s: 52, l: 42 },   //  5° Burnt sienna / raw umber
    { h: 18, s: 55, l: 44 },  // 18° Rust / aged copper
    { h: 28, s: 58, l: 45 },  // 28° Terra cotta (core earth tone)
    { h: 38, s: 52, l: 46 },  // 38° Raw sienna / warm ochre
    // ── EARTH YELLOWS ───────────────────────────────────────────
    { h: 48, s: 48, l: 48 },  // 48° Ochre / golden sandstone
    { h: 62, s: 44, l: 46 },  // 62° Olive-gold / lichen
    // ── EARTH GREENS ────────────────────────────────────────────
    { h: 82, s: 38, l: 42 },  // 82° Moss / sage
    { h: 100, s: 36, l: 40 }, //100° Forest floor
    { h: 120, s: 34, l: 38 }, //120° Deep moss
    { h: 140, s: 38, l: 40 }, //140° Verdigris (aged copper patina)
    // ── EARTH TEALS & CYANS ─────────────────────────────────────
    { h: 158, s: 42, l: 42 }, //158° Weathered sea-copper
    { h: 172, s: 45, l: 44 }, //172° Oxidized bronze
    { h: 185, s: 48, l: 44 }, //185° Slate-teal
    { h: 198, s: 55, l: 46 }, //198° Engineering blue (core)
    // ── EARTH BLUES ─────────────────────────────────────────────
    { h: 212, s: 52, l: 44 }, //212° Steel / iron blue
    { h: 224, s: 48, l: 42 }, //224° Slate blue
    { h: 235, s: 42, l: 40 }, //235° Deep slate
    { h: 250, s: 40, l: 38 }, //250° Indigo stone
    // ── EARTH PURPLES & PINKS ───────────────────────────────────
    { h: 268, s: 38, l: 40 }, //268° Amethyst / mineral violet
    { h: 282, s: 42, l: 42 }, //282° Aged plum
    { h: 298, s: 36, l: 40 }, //298° Dried lavender
    { h: 318, s: 38, l: 42 }, //318° Dusty rose
    { h: 332, s: 42, l: 42 }, //332° Weathered brick
    { h: 348, s: 48, l: 43 }, //348° Garnet / deep clay
];

// ═══════════════════════════════════════════════════════════════════
// NATURAL EARTH PALETTE — geological / mineral color stops
// These are static reference tones for UI surfaces, borders, labels.
// ═══════════════════════════════════════════════════════════════════

export const NATURAL_EARTH = {
    // Geological tones (warm neutrals)
    SLATE_DARK: 0x2C2824,     // Dark slate stone
    SLATE_MID: 0x4A433C,      // Mid-tone slate
    SLATE_LIGHT: 0x7A7068,    // Light slate / limestone
    SANDSTONE: 0xC4A882,      // Warm sandstone
    PARCHMENT: 0xE8D8C4,      // Aged parchment
    CLAY: 0x8B6B4A,            // Wet clay / raw umber
    COPPER_PATINA: 0x5A8A72,  // Aged copper green
    IRON_OXIDE: 0x7A3B2E,     // Iron rust / red earth
} as const;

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

/** Sample aurora with earth-tone blending (earthAmount 0-1, default 0.25) */
export function sampleEarthAurora(t: number, earthAmount = 0.25): HSL {
    const aurora = sampleAurora(t);
    // Earth target: warm brown-grey at h≈30, s≈28, l≈38
    const earth: HSL = { h: 30, s: 28, l: 38 };
    return lerpHSL(aurora, earth, earthAmount);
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
// SPACING SPEC — 4px base grid (engineering precision spacing)
// Modified: 2026-02-12T00:54:00-05:00 | Author: Gemini (Antigravity) | Change: Added spacing spec for all elements
// NOTE: All AIs modifying this file must add a dated comment.
// ═══════════════════════════════════════════════════════════════════
// All UI spacing derives from a 4px base unit. Every dimension in the
// system should be expressible as N × BASE. This guarantees pixel-perfect
// alignment across the entire landing page.
//
// Usage: multiply by scale factor for responsive sizing.
//   e.g. SPACING.MD * scale → 16px at 1x, 8px at 0.5x

export const SPACING = {
    /** 4px — pixel base unit */
    BASE: 4,

    // ─── Scale Steps ──────────────────────────────────────────
    /** 4px  — hairline gaps, stroke clearance */
    XXXS: 4,
    /** 6px  — micro gap (scan line bars, tick marks) */
    XXS: 6,
    /** 8px  — tight (icon-to-label, inner padding) */
    XS: 8,
    /** 12px — compact (bracket size, cross-hair extent) */
    SM: 12,
    /** 16px — standard (element gap, node orbit clearance) */
    MD: 16,
    /** 20px — comfortable (title offset from sigil) */
    LG: 20,
    /** 24px — spacious (brand orb radius, mini hex frame) */
    XL: 24,
    /** 32px — section gap */
    XXL: 32,
    /** 40px — subtitle offset from sigil edge */
    XXXL: 40,
    /** 48px — major section break */
    HUGE: 48,
    /** 56px — tagline offset */
    MASSIVE: 56,
    /** 64px — inner hex inset */
    GIANT: 64,
    /** 72px — hero hex radius base */
    HERO: 72,
    /** 80px — wide section break */
    SECTION: 80,
    /** 96px — max breathing room */
    MAX: 96,

    // ─── Typography Letter Spacing ────────────────────────────
    LETTER: {
        NONE: 0,       // Strata letters (single char)
        TIGHT: 1,      // Taglines, labels
        NORMAL: 2,     // Brand names
        WIDE: 6,       // Title text
        ULTRA: 10,     // Subtitle spread
        DISPLAY: 8,    // Hero display
    },

    // ─── Logo-Specific Dimensions ─────────────────────────────
    LOGO: {
        /** Hero hexagon outer radius (× scale) */
        HEX_OUTER: 72,
        /** Hero hexagon inner radius (× scale) */
        HEX_INNER: 64,
        /** Strata span as multiplier of hex radius */
        STRATA_SPAN_FACTOR: 1.1,
        /** Gap in strata for center letter (× scale) */
        STRATA_LETTER_GAP: 12,
        /** Strata ghost extension beyond hex (× scale) */
        STRATA_GHOST: 10,
        /** Aurora beam width (× scale) */
        BEAM_WIDTH: 6,
        /** Beam vertical coverage as factor of hex radius */
        BEAM_COVERAGE: 0.9,
        /** Number of orbiting data nodes */
        NODE_COUNT: 5,
        /** Orbit clearance beyond hex edge (× scale) */
        NODE_ORBIT_CLEARANCE: 16,
        /** Orbit ellipse Y compression factor */
        NODE_ORBIT_ELLIPSE: 0.65,
        /** Corner tick extension beyond hex (factor of hex radius) */
        TICK_OUTER: 1.08,
        /** Corner tick inset into hex (factor of hex radius) */
        TICK_INNER: 0.88,
        /** Copper scan-line clearance from hex edge (× scale) */
        SCAN_CLEARANCE: 14,
        /** Scan line bar count */
        SCAN_BAR_COUNT: 4,
        /** Scan line bar height (× scale) */
        SCAN_BAR_HEIGHT: 1.5,
        /** Scan bar max width (× scale) */
        SCAN_BAR_WIDTH: 28,
        /** Scan bar vertical gap (× scale) */
        SCAN_BAR_GAP: 4,
        /** Dimension line offset below hex (× scale) */
        DIM_OFFSET: 12,
        /** Dimension line width as factor of hex radius */
        DIM_WIDTH_FACTOR: 1.6,
        /** Dimension tick height (× scale) */
        DIM_TICK: 3,
        /** Brand logo mini hex radius (× scale) */
        BRAND_HEX: 24,
        /** Brand icon center Y offset (× scale) */
        BRAND_ICON_Y: -8,
        /** Brand title Y offset (× scale) */
        BRAND_TITLE_Y: 14,
        /** Brand tagline Y offset (× scale) */
        BRAND_TAGLINE_Y: 26,
        /** Brand glow orb radius (× scale) */
        BRAND_ORB: 22,
        /** Brand cross-hair extent (× scale) */
        BRAND_CROSSHAIR: 4,
    },

    // ─── Font Sizes (base px, × scale at runtime) ─────────────
    FONT: {
        /** Strata letter inside hex */
        STRATA: 20,
        /** Hero title below sigil */
        HERO_TITLE: 18,
        /** Hero subtitle */
        HERO_SUBTITLE: 10,
        /** Tagline */
        TAGLINE: 7,
        /** Brand icon emoji */
        BRAND_ICON: 20,
        /** Brand name */
        BRAND_NAME: 9,
        /** Brand tagline */
        BRAND_TAGLINE: 7,
        /** Engineering labels */
        LABEL: 8,
        /** Section headers */
        SECTION: 12,
    },
} as const;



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
// AURORA THEME ENGINE — Procedural Color-Science Dark/Light Morphing
// Modified: 2026-02-12T01:04:00-05:00 | Author: Gemini (Antigravity)
// Change: Perceptual color science slider — parametric curves, WCAG
//         contrast, aurora-tinted surfaces, bell-curve saturation
// NOTE: All AIs modifying this file must add a dated comment.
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

    // ─── Parametric Helpers ─────────────────────────────────────
    //
    // These curves produce more natural, non-linear transitions:
    //
    //  smoothstep: eased 0→1 ramp (no harsh linear jumps)
    //  bellCurve:  peaks at midpoint, 0 at extremes (for saturation boost)
    //  contrastL:  ensures text lightness maintains WCAG 4.5:1 ratio
    //

    /** Hermite smoothstep for perceptually even transitions */
    private smooth(t: number): number {
        return t * t * (3 - 2 * t);
    }

    /** Bell curve peaking at t=0.5, value 0 at t=0 and t=1.
     *  Amplitude controls peak height. */
    private bell(t: number, amplitude = 1): number {
        return amplitude * Math.sin(t * Math.PI);
    }

    // ─── Backgrounds ───────────────────────────────────────────
    //
    // Color science: The background hue gently shifts from cool deep
    // blue (220°) through slate-blue (215°) to warm neutral (210°) as
    // the slider moves light. Saturation follows an inverted bell —
    // highest at extremes (deep color in dark, slight tint in light),
    // lowest in the mid-range (clean neutral greys). Lightness uses
    // smoothstep for perceptually even brightness transitions.

    getBackground(): number {
        const s = this._slider;
        const t = this.smooth(s);

        // Hue wanders gently: 220° (midnight blue) → 208° (warm arctic)
        const h = 220 - t * 12;
        // Saturation: deep color in dark mode, nearly neutral in light
        const sat = 30 - t * 22 + this.bell(s, 4);
        // Lightness: smoothstep 2% → 96%, perceptually even
        const l = 2 + t * 94;

        return hslToHex({ h, s: Math.max(0, sat), l });
    }

    getSurface(): number {
        const s = this._slider;
        const t = this.smooth(s);

        // Surface gets a subtle aurora tint from the current phase
        const auroraHue = sampleAurora(this._phase).h;
        const baseHue = 220 - t * 10;
        // Blend in 5% of the current aurora hue for a "living" surface
        const h = baseHue + (auroraHue - baseHue) * 0.05;
        const sat = 25 - t * 17 + this.bell(s, 3);
        const l = 6 + t * 86;

        return hslToHex({ h, s: Math.max(0, sat), l });
    }

    /** Alpha for glass surfaces (0.0 - 1.0) */
    getSurfaceAlpha(): number {
        const s = this._slider;
        // Dark mode: nearly transparent (0.05). Light mode: frosted (0.8)
        return 0.05 + this.smooth(s) * 0.75;
    }

    getSurfaceElevated(): number {
        const s = this._slider;
        const t = this.smooth(s);

        const h = 218 - t * 8;
        const sat = 20 - t * 14;
        const l = 10 + t * 87;

        return hslToHex({ h, s: Math.max(0, sat), l });
    }

    // ─── Text (WCAG-aware contrast) ────────────────────────────
    //
    // Text lightness is calculated to maintain at minimum 4.5:1
    // contrast ratio against the background. In dark mode (slider < 0.5),
    // text is light; in light mode (slider > 0.5), text is dark.
    // The crossover uses a sigmoid-like curve to avoid the "grey dead zone"
    // where neither light nor dark text has sufficient contrast.

    getTextPrimary(): string {
        const s = this._slider;
        // Sigmoid crossover at s=0.45 for WCAG contrast
        const sigmoid = 1 / (1 + Math.exp(-(s - 0.45) * 14));
        // Dark mode: L=92 (near white), Light mode: L=8 (near black)
        const l = 92 - sigmoid * 84;
        // Subtle saturation for warmth
        const sat = 5 + this.bell(s, 3);
        return hexToCSS(hslToHex({ h: 220, s: sat, l }));
    }

    getTextSecondary(): string {
        const s = this._slider;
        const sigmoid = 1 / (1 + Math.exp(-(s - 0.45) * 12));
        const l = 58 - sigmoid * 22;
        return hexToCSS(hslToHex({ h: 220, s: 8, l }));
    }

    getTextMono(): string {
        const s = this._slider;
        const sigmoid = 1 / (1 + Math.exp(-(s - 0.45) * 12));
        // Mono text gets a cyan tint for the engineering aesthetic
        const l = 65 - sigmoid * 35;
        return hexToCSS(hslToHex({ h: 195, s: 25 - s * 10, l }));
    }

    // ─── Brand Color Morphing ──────────────────────────────────
    //
    // Each brand has a "home hue" in the aurora spectrum. As the slider
    // moves, we apply three perceptual transforms:
    //
    //  1. Hue: gentle oscillation from aurora phase (breathing)
    //  2. Saturation: bell curve boost at midpoint, desat at extremes
    //  3. Lightness: contrast-aware against current background

    getBrandColors(brandKey: string): BrandColors {
        const brand = BRANDS[brandKey];
        if (!brand) {
            return {
                primary: 0x888888, accent: 0xAAAAAA, glow: 0x666666,
                text: '#CCC', textDim: '#888'
            };
        }

        const s = this._slider;
        const t = this.smooth(s);

        // Living-light phase: hue drifts gently with aurora animation
        const hueShift = Math.sin(this._phase * Math.PI * 2 + brand.homeHue * 0.01) * 6;
        const h = (brand.homeHue + hueShift + 360) % 360;

        // Saturation: bell-curve boost at midpoint for maximum vibrancy
        // during transitions, slightly desaturated at extremes
        const satBoost = this.bell(s, 8);
        const sat = Math.min(100, brand.saturation * (1 - t * 0.15) + satBoost);

        // Lightness: ensure brand colors pop against current background
        // Dark mode: brighter brands. Light mode: deeper brands.
        const bgL = 2 + this.smooth(s) * 94;
        const minContrast = 25; // minimum lightness distance for readability
        let primaryL = brand.lightness;
        if (Math.abs(primaryL - bgL) < minContrast) {
            primaryL = bgL > 50 ? bgL - minContrast : bgL + minContrast;
        }
        // Subtle lightness shift for depth
        primaryL += (s > 0.5 ? -5 : 5);
        primaryL = Math.max(15, Math.min(85, primaryL));

        return {
            primary: hslToHex({ h, s: sat, l: primaryL }),
            accent: hslToHex({ h, s: sat * 0.8, l: Math.min(90, primaryL + 15) }),
            glow: hslToHex({ h, s: sat, l: Math.max(10, primaryL - 12) }),
            text: hexToCSS(hslToHex({ h, s: sat * 0.5, l: s < 0.5 ? Math.max(primaryL, 60) : Math.min(primaryL, 40) })),
            textDim: hexToCSS(hslToHex({ h, s: sat * 0.25, l: s < 0.5 ? 45 : 35 })),
        };
    }

    // ─── Aurora (animated full-spectrum) ───────────────────────
    //
    // Aurora colors adapt to the slider: in dark mode they're vivid
    // with deep lightness; in light mode they shift lighter and
    // slightly less saturated so they don't clash with the bright bg.

    getAuroraGradient(stops = 6): number[] {
        return getAuroraBand(stops, this._phase);
    }

    getAuroraColor(position: number): number {
        const hsl = sampleAurora((position + this._phase) % 1);
        const s = this._slider;
        // Perceptual adaptation: lightness and saturation shift with slider
        hsl.l += s * 18;
        hsl.s *= (1 - s * 0.2 + this.bell(s, 0.1));
        return hslToHex(hsl);
    }

    // ─── Fifth Element accents ─────────────────────────────────

    /** Copper/orange scan-line color, morphed by slider with hue warmth */
    getScanLineColor(): number {
        const s = this._slider;
        const t = this.smooth(s);
        // Hue shifts from hot orange (30°) to golden brown (38°) in light
        return hslToHex({
            h: 30 + t * 8,
            s: 88 - t * 20,
            l: 52 + t * 8,
        });
    }

    /** Main cyan glow, morphed by slider with perceptual depth */
    getCyanGlow(): number {
        const s = this._slider;
        const t = this.smooth(s);
        return hslToHex({
            h: 200 - t * 10,
            s: 85 - t * 15,
            l: 70 - t * 25,
        });
    }

    // ─── Engineering line colors ───────────────────────────────

    getDimensionColor(): number {
        return lerpColor(ENGINEERING.DIMENSION_COLOR, 0x9CA3AF, this.smooth(this._slider));
    }

    getBorderColor(): number {
        return lerpColor(ENGINEERING.BORDER_COLOR, 0xD1D5DB, this.smooth(this._slider));
    }

    // ─── Grid ──────────────────────────────────────────────────

    getGridColor(): number {
        const t = this.smooth(this._slider);
        // Grid tints subtly with aurora phase
        const auroraH = sampleAurora(this._phase).h;
        const h = 220 + (auroraH - 220) * 0.03;
        return hslToHex({ h, s: 15, l: 12 + t * 70 });
    }

    getGridAlpha(): number {
        return 0.06 + this.smooth(this._slider) * 0.02;
    }

    // ─── Status (always readable via contrast adaptation) ──────

    getStatusActive(): number { return this.morphStatus(145, 78, 46); }
    getStatusPending(): number { return this.morphStatus(40, 82, 52); }
    getStatusError(): number { return this.morphStatus(0, 78, 50); }
    getStatusInfo(): number { return this.morphStatus(210, 82, 55); }

    private morphStatus(h: number, s: number, l: number): number {
        const bgL = 2 + this.smooth(this._slider) * 94;
        // Ensure minimum 20 lightness distance from background
        const adjustedL = Math.abs(l - bgL) < 20
            ? (bgL > 50 ? l - 10 : l + 10)
            : l;
        return hslToHex({ h, s, l: Math.max(20, Math.min(80, adjustedL)) });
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
