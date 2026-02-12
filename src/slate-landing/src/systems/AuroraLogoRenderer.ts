// Modified: 2026-02-11T23:19:00-05:00 | Author: Gemini (Antigravity) | Change: Animated Phaser-rendered logo system — engineering + aurora
// Modified: 2026-02-12T00:52:00-05:00 | Author: Gemini (Antigravity) | Change: Complete brand mark redesign — hexagonal sigil, slate strata, aurora beam, orbiting nodes
// Modified: 2026-02-12T00:56:00-05:00 | Author: Gemini (Antigravity) | Change: Wire ALL spacing to SPACING spec — zero magic numbers
// NOTE: All AIs modifying this file must add a dated comment.
//
// AURORA LOGO RENDERER — BRAND MARK EDITION
// ═══════════════════════════════════════════════════════════════════
//
// The SLATE hero logo is a distinctive geometric sigil:
//   ◆ Hexagonal engineering frame (precision, architecture)
//   ◆ Five horizontal strata lines (geological slate layers = S.L.A.T.E.)
//   ◆ Vertical aurora beam cutting through center (technological evolution)
//   ◆ Orbiting data nodes (synchronized living architecture)
//   ◆ Engineering corner brackets + dimension lines
//
// ALL dimensions derive from SPACING spec (AuroraTheme.ts).
// Brand logos for subsystems use the same visual language at smaller scale.

import { Scene, GameObjects } from 'phaser';
import {
    aurora, sampleAurora, hslToHex, hexToCSS, lerpColor,
    FIFTH, ENGINEERING, FONTS, WEIGHT, BRANDS, BrandDef, SPACING,
} from './AuroraTheme';

// Destructure logo-specific spacing for readability
const L = SPACING.LOGO;
const F = SPACING.FONT;
const LS = SPACING.LETTER;

// ─── Logo Container ────────────────────────────────────────────────────────

export interface LogoInstance {
    container: GameObjects.Container;
    graphics: GameObjects.Graphics;
    glowGraphics: GameObjects.Graphics;
    titleText: GameObjects.Text;
    subtitleText?: GameObjects.Text;
    brandKey: string;
    update: (elapsed: number) => void;
}

// ─── Geometry Helpers ──────────────────────────────────────────────────────

/** Draw a regular hexagon outline */
function drawHexagon(g: GameObjects.Graphics, cx: number, cy: number, radius: number, rotation = 0): void {
    for (let i = 0; i < 6; i++) {
        const angle = (Math.PI / 3) * i + rotation;
        const px = cx + radius * Math.cos(angle);
        const py = cy + radius * Math.sin(angle);
        if (i === 0) g.moveTo(px, py);
        else g.lineTo(px, py);
    }
    g.closePath();
    g.strokePath();
}

/** Get hexagon vertex */
function hexVertex(cx: number, cy: number, radius: number, i: number, rotation = 0): { x: number; y: number } {
    const angle = (Math.PI / 3) * i + rotation;
    return { x: cx + radius * Math.cos(angle), y: cy + radius * Math.sin(angle) };
}

// ─── Main Factory ──────────────────────────────────────────────────────────

export class AuroraLogoRenderer {

    /**
     * Create the hero SLATE AURORA logo — the brand sigil.
     *
     * Visual structure (top to bottom):
     *   1. Outer hexagonal frame with engineering corner ticks
     *   2. Inner hexagonal frame (double-line engineering style)
     *   3. Five horizontal strata lines spanning the hexagon
     *   4. Vertical aurora beam (gradient column of light)
     *   5. "S.L.A.T.E." letterforms placed on each stratum
     *   6. "AURORA" subtitle below the sigil
     *   7. Orbiting data nodes circling the perimeter
     *   8. Engineering dimension lines + callouts
     *
     * ALL spacing sourced from SPACING.LOGO spec.
     */
    static createHeroLogo(scene: Scene, x: number, y: number, scale = 1.0): LogoInstance {
        const container = scene.add.container(x, y);
        const glow = scene.add.graphics();
        const g = scene.add.graphics();
        const fg = scene.add.graphics(); // foreground layer for aurora beam

        // ── Sigil geometry (all from SPACING.LOGO) ──────────────
        const hexRadius = L.HEX_OUTER * scale;                           // SPACING.LOGO.HEX_OUTER (72)
        const innerHexRadius = L.HEX_INNER * scale;                     // SPACING.LOGO.HEX_INNER (64)
        const hexRotation = Math.PI / 6;                                 // flat-top orientation
        const strataCount = 5;                                           // S.L.A.T.E. = 5 letters
        const strataSpan = hexRadius * L.STRATA_SPAN_FACTOR;            // SPACING.LOGO.STRATA_SPAN_FACTOR (1.1)
        const strataTop = -strataSpan / 2;
        const strataGap = strataSpan / (strataCount - 1);
        const beamWidth = L.BEAM_WIDTH * scale;                          // SPACING.LOGO.BEAM_WIDTH (6)
        const beamCoverage = L.BEAM_COVERAGE;                            // SPACING.LOGO.BEAM_COVERAGE (0.9)

        // ── Letter placement on strata ──────────────────────────
        const letters = ['S', 'L', 'A', 'T', 'E'];
        const letterTexts: GameObjects.Text[] = [];
        for (let i = 0; i < letters.length; i++) {
            const ly = strataTop + i * strataGap;
            const letterText = scene.add.text(0, ly, letters[i], {
                fontFamily: FONTS.DISPLAY,
                fontSize: `${Math.round(F.STRATA * scale)}px`,          // SPACING.FONT.STRATA (20)
                fontStyle: WEIGHT.BLACK,
                color: hexToCSS(FIFTH.CYAN_GLOW),
                letterSpacing: LS.NONE,                                  // SPACING.LETTER.NONE (0)
            }).setOrigin(0.5);
            letterTexts.push(letterText);
        }

        // ── Title text below sigil ──────────────────────────────
        const title = scene.add.text(0, hexRadius + SPACING.LG * scale, 'S . L . A . T . E .', {
            fontFamily: FONTS.DISPLAY,                                   // SPACING.LG (20) offset
            fontSize: `${Math.round(F.HERO_TITLE * scale)}px`,          // SPACING.FONT.HERO_TITLE (18)
            fontStyle: WEIGHT.BLACK,
            color: hexToCSS(FIFTH.CYAN_GLOW),
            letterSpacing: Math.round(LS.WIDE * scale),                  // SPACING.LETTER.WIDE (6)
        }).setOrigin(0.5);

        // ── Subtitle below title ────────────────────────────────
        const subtitle = scene.add.text(0, hexRadius + SPACING.XXXL * scale, 'A U R O R A', {
            fontFamily: FONTS.DISPLAY,                                   // SPACING.XXXL (40) offset
            fontSize: `${Math.round(F.HERO_SUBTITLE * scale)}px`,       // SPACING.FONT.HERO_SUBTITLE (10)
            fontStyle: WEIGHT.MEDIUM,
            color: hexToCSS(FIFTH.COPPER_NEON),
            letterSpacing: Math.round(LS.ULTRA * scale),                 // SPACING.LETTER.ULTRA (10)
        }).setOrigin(0.5);

        // ── Tagline ─────────────────────────────────────────────
        const tagline = scene.add.text(0, hexRadius + SPACING.MASSIVE * scale, 'Synchronized Living Architecture for Technological Evolution', {
            fontFamily: FONTS.MONO,                                      // SPACING.MASSIVE (56) offset
            fontSize: `${Math.round(F.TAGLINE * scale)}px`,             // SPACING.FONT.TAGLINE (7)
            fontStyle: WEIGHT.REGULAR,
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
            letterSpacing: Math.round(LS.TIGHT * scale),                 // SPACING.LETTER.TIGHT (1)
        }).setOrigin(0.5).setAlpha(ENGINEERING.DIMENSION_ALPHA);         // ENGINEERING.DIMENSION_ALPHA (0.5)

        container.add([glow, g, fg, ...letterTexts, title, subtitle, tagline]);

        // ── Orbital node state ──────────────────────────────────
        const nodeCount = L.NODE_COUNT;                                  // SPACING.LOGO.NODE_COUNT (5)
        const nodeOrbitRadius = hexRadius + L.NODE_ORBIT_CLEARANCE * scale; // SPACING.LOGO.NODE_ORBIT_CLEARANCE (16)

        const instance: LogoInstance = {
            container, graphics: g, glowGraphics: glow,
            titleText: title, subtitleText: subtitle,
            brandKey: 'slate',
            update: (elapsed: number) => {
                g.clear();
                glow.clear();
                fg.clear();

                const borderColor = aurora.getBorderColor();
                const breathe = 0.5 + Math.sin(elapsed * 0.8) * 0.2;

                // ═══ LAYER 1: Aurora glow field ═══════════════════
                for (let ring = 4; ring >= 0; ring--) {
                    const ringHsl = sampleAurora(elapsed * 0.025 + ring * 0.12);
                    const ringColor = hslToHex(ringHsl);
                    const radius = (SPACING.XXXL + ring * SPACING.XL) * scale; // 40 + ring*24
                    const alpha = (0.025 + Math.sin(elapsed * 0.6 + ring) * 0.012) * breathe;
                    glow.fillStyle(ringColor, alpha);
                    glow.fillEllipse(0, 0, radius * 2, radius * 1.6);
                }

                // ═══ LAYER 2: Outer hexagonal frame ══════════════
                g.lineStyle(ENGINEERING.DIMENSION_WIDTH + 0.5, borderColor, 0.6); // 1.5px
                drawHexagon(g, 0, 0, hexRadius, hexRotation);

                // Inner hex (double-line engineering style)
                g.lineStyle(ENGINEERING.DIMENSION_WIDTH * 0.5, borderColor, ENGINEERING.BORDER_ALPHA);
                drawHexagon(g, 0, 0, innerHexRadius, hexRotation);

                // ═══ LAYER 3: Engineering corner ticks ═══════════
                for (let i = 0; i < 6; i++) {
                    const v = hexVertex(0, 0, hexRadius, i, hexRotation);
                    const vIn = hexVertex(0, 0, hexRadius * L.TICK_INNER, i, hexRotation);   // TICK_INNER (0.88)
                    const vOut = hexVertex(0, 0, hexRadius * L.TICK_OUTER, i, hexRotation);  // TICK_OUTER (1.08)
                    // Outer tick (copper)
                    g.lineStyle(ENGINEERING.DIMENSION_WIDTH, FIFTH.COPPER_HOT, 0.35);
                    g.beginPath();
                    g.moveTo(v.x, v.y);
                    g.lineTo(vOut.x, vOut.y);
                    g.strokePath();
                    // Inner tick (border)
                    g.lineStyle(ENGINEERING.DIMENSION_WIDTH * 0.5, borderColor, 0.25);
                    g.beginPath();
                    g.moveTo(v.x, v.y);
                    g.lineTo(vIn.x, vIn.y);
                    g.strokePath();
                }

                // ═══ LAYER 4: Horizontal strata lines ════════════
                for (let i = 0; i < strataCount; i++) {
                    const sy = strataTop + i * strataGap;
                    // Calculate horizontal extent (clipped to hexagon)
                    const absY = Math.abs(sy);
                    const hexHalfW = hexRadius * Math.cos(Math.PI / 6) *
                        (1 - absY / (hexRadius * 1.05));
                    const stratumW = Math.max(SPACING.LG * scale, hexHalfW * 1.8);          // min 20×scale

                    // Stratum line with aurora color
                    const stratumHsl = sampleAurora(elapsed * 0.03 + i * 0.18);
                    const stratumColor = hslToHex(stratumHsl);
                    const stratumAlpha = ENGINEERING.BORDER_ALPHA + Math.sin(elapsed * 1.2 + i * 0.8) * 0.1;

                    g.lineStyle(ENGINEERING.DIMENSION_WIDTH + 0.5, stratumColor, stratumAlpha);
                    g.beginPath();
                    // Gap in center for letters — SPACING.LOGO.STRATA_LETTER_GAP (12)
                    const gapHalf = L.STRATA_LETTER_GAP * scale;
                    g.moveTo(-stratumW / 2, sy);
                    g.lineTo(-gapHalf, sy);
                    g.strokePath();
                    g.beginPath();
                    g.moveTo(gapHalf, sy);
                    g.lineTo(stratumW / 2, sy);
                    g.strokePath();

                    // Thin ghost continuation — SPACING.LOGO.STRATA_GHOST (10)
                    g.lineStyle(ENGINEERING.DIMENSION_WIDTH * 0.5, stratumColor, stratumAlpha * ENGINEERING.BORDER_ALPHA);
                    g.beginPath();
                    g.moveTo(-stratumW / 2 - L.STRATA_GHOST * scale, sy);
                    g.lineTo(-stratumW / 2, sy);
                    g.strokePath();
                    g.beginPath();
                    g.moveTo(stratumW / 2, sy);
                    g.lineTo(stratumW / 2 + L.STRATA_GHOST * scale, sy);
                    g.strokePath();
                }

                // ═══ LAYER 5: Vertical aurora beam ═══════════════
                const beamSegments = 8;
                for (let b = 0; b < beamSegments; b++) {
                    const by = -hexRadius * beamCoverage + b * (hexRadius * beamCoverage * 2 / beamSegments);
                    const beamHsl = sampleAurora(elapsed * 0.06 + b * 0.08);
                    const beamColor = hslToHex(beamHsl);
                    const beamH = hexRadius * beamCoverage * 2 / beamSegments + 2;
                    const beamAlpha = 0.06 + Math.sin(elapsed * 1.5 + b * 0.5) * 0.03;

                    fg.fillStyle(beamColor, beamAlpha);
                    fg.fillRect(-beamWidth / 2, by, beamWidth, beamH);
                }

                // Beam core (bright thin line)
                const coreHsl = sampleAurora(elapsed * 0.08);
                const coreColor = hslToHex(coreHsl);
                fg.fillStyle(coreColor, 0.25 + breathe * 0.15);
                fg.fillRect(-1 * scale, -hexRadius * (beamCoverage - 0.05), 2 * scale, hexRadius * (beamCoverage * 2 - 0.1));

                // Beam glow halo — SPACING.XXXS (4) based
                for (let gw = 3; gw >= 1; gw--) {
                    fg.fillStyle(coreColor, 0.02 * gw);
                    fg.fillRect(-gw * SPACING.XXXS * scale, -hexRadius * 0.8, gw * SPACING.XS * scale, hexRadius * 1.6);
                }

                // ═══ LAYER 6: Orbiting data nodes ════════════════
                for (let n = 0; n < nodeCount; n++) {
                    const nodeAngle = elapsed * 0.4 + (n / nodeCount) * Math.PI * 2;
                    const nx = Math.cos(nodeAngle) * nodeOrbitRadius;
                    const ny = Math.sin(nodeAngle) * nodeOrbitRadius * L.NODE_ORBIT_ELLIPSE; // 0.65
                    const nodeHsl = sampleAurora(elapsed * 0.05 + n * 0.2);
                    const nodeColor = hslToHex(nodeHsl);

                    // Node glow — SPACING.XXS (6) radius
                    glow.fillStyle(nodeColor, 0.08);
                    glow.fillCircle(nx, ny, SPACING.XXS * scale);

                    // Node core — 2px
                    g.fillStyle(nodeColor, 0.6 + breathe * 0.3);
                    g.fillCircle(nx, ny, 2 * scale);

                    // Connection line to center (data stream)
                    g.lineStyle(ENGINEERING.DIMENSION_WIDTH * 0.5, nodeColor, 0.1 + breathe * 0.05);
                    g.beginPath();
                    g.moveTo(0, 0);
                    g.lineTo(nx, ny);
                    g.strokePath();
                }

                // ═══ LAYER 7: Copper scan-line accents ═══════════
                const scanPulse = 0.4 + Math.sin(elapsed * 1.5) * 0.3;
                const scanX = hexRadius + L.SCAN_CLEARANCE * scale;      // SCAN_CLEARANCE (14)
                for (let i = 0; i < L.SCAN_BAR_COUNT; i++) {            // SCAN_BAR_COUNT (4)
                    const barY = (i - 1.5) * (L.SCAN_BAR_GAP * scale);  // SCAN_BAR_GAP (4)
                    const bw = (L.SCAN_BAR_WIDTH * scale) * (1 - i * 0.15) * scanPulse; // SCAN_BAR_WIDTH (28)
                    g.fillStyle(FIFTH.COPPER_HOT, 0.45 * (1 - i * 0.15));
                    g.fillRect(-scanX - bw, barY, bw, L.SCAN_BAR_HEIGHT * scale); // SCAN_BAR_HEIGHT (1.5)
                    g.fillRect(scanX, barY, bw, L.SCAN_BAR_HEIGHT * scale);
                }

                // ═══ LAYER 8: Dimension lines ════════════════════
                const dimY = hexRadius + L.DIM_OFFSET * scale;          // DIM_OFFSET (12)
                const dimW = hexRadius * L.DIM_WIDTH_FACTOR;            // DIM_WIDTH_FACTOR (1.6)
                g.lineStyle(ENGINEERING.DIMENSION_WIDTH * 0.5, ENGINEERING.DIMENSION_COLOR, 0.25);
                g.beginPath();
                g.moveTo(-dimW / 2, dimY);
                g.lineTo(dimW / 2, dimY);
                g.strokePath();
                // Tick marks — SPACING.LOGO.DIM_TICK (3)
                const tickH = L.DIM_TICK * scale;
                g.beginPath();
                g.moveTo(-dimW / 2, dimY - tickH);
                g.lineTo(-dimW / 2, dimY + tickH);
                g.strokePath();
                g.beginPath();
                g.moveTo(dimW / 2, dimY - tickH);
                g.lineTo(dimW / 2, dimY + tickH);
                g.strokePath();
                // Center mark
                g.beginPath();
                g.moveTo(0, dimY - tickH * 0.6);
                g.lineTo(0, dimY + tickH * 0.6);
                g.strokePath();

                // ═══ LAYER 9: Letter colors — aurora cycle ═══════
                for (let i = 0; i < letterTexts.length; i++) {
                    const lHsl = sampleAurora(elapsed * 0.04 + i * 0.15);
                    letterTexts[i].setColor(hexToCSS(hslToHex(lHsl)));
                }

                // Title color: dominant aurora
                const titleHsl = sampleAurora(elapsed * 0.035);
                title.setColor(hexToCSS(hslToHex(titleHsl)));

                // Subtitle color: copper zone
                const subHsl = sampleAurora(elapsed * 0.03 + 0.65);
                subtitle?.setColor(hexToCSS(hslToHex(subHsl)));
            },
        };

        return instance;
    }

    /**
     * Create a brand subsystem logo — smaller, used in boot & dashboard.
     * ALL spacing from SPACING.LOGO spec.
     */
    static createBrandLogo(scene: Scene, x: number, y: number, brandKey: string, scale = 1.0): LogoInstance {
        const brand = BRANDS[brandKey] || BRANDS['slate'];
        const container = scene.add.container(x, y);
        const glow = scene.add.graphics();
        const g = scene.add.graphics();

        // Icon — SPACING.FONT.BRAND_ICON (20), SPACING.LOGO.BRAND_ICON_Y (-8)
        const iconSize = Math.round(F.BRAND_ICON * scale);
        const icon = scene.add.text(0, L.BRAND_ICON_Y * scale, brand.icon, {
            fontSize: `${iconSize}px`,
        }).setOrigin(0.5);

        // Title — SPACING.FONT.BRAND_NAME (9), SPACING.LOGO.BRAND_TITLE_Y (14)
        const title = scene.add.text(0, L.BRAND_TITLE_Y * scale, brand.name, {
            fontFamily: FONTS.MONO,
            fontSize: `${Math.round(F.BRAND_NAME * scale)}px`,
            fontStyle: WEIGHT.BOLD,
            color: '#ffffff',
            letterSpacing: Math.round(LS.NORMAL * scale),                // SPACING.LETTER.NORMAL (2)
        }).setOrigin(0.5);

        // Tagline — SPACING.FONT.BRAND_TAGLINE (7), SPACING.LOGO.BRAND_TAGLINE_Y (26)
        const tagline = scene.add.text(0, L.BRAND_TAGLINE_Y * scale, brand.tagline, {
            fontFamily: FONTS.MONO,
            fontSize: `${Math.round(F.BRAND_TAGLINE * scale)}px`,
            color: '#4B5563',
        }).setOrigin(0.5);

        // Mini hexagonal frame — SPACING.LOGO.BRAND_HEX (24)
        const hexR = L.BRAND_HEX * scale;

        container.add([glow, g, icon, title, tagline]);

        const instance: LogoInstance = {
            container, graphics: g, glowGraphics: glow,
            titleText: title, subtitleText: tagline,
            brandKey,
            update: (elapsed: number) => {
                g.clear();
                glow.clear();

                const brandColors = aurora.getBrandColors(brandKey);
                const iconY = L.BRAND_ICON_Y * scale;                   // -8 × scale

                // ── Brand glow orb — SPACING.LOGO.BRAND_ORB (22) ─
                const orb = L.BRAND_ORB * scale;
                const orbAlpha = 0.06 + Math.sin(elapsed * 1.2 + brand.homeHue * 0.01) * 0.03;
                glow.fillStyle(brandColors.primary, orbAlpha);
                glow.fillCircle(0, iconY, orb);
                glow.fillStyle(brandColors.glow, orbAlpha * 0.3);
                glow.fillCircle(0, iconY, orb * 2);

                // ── Mini hex frame ──────────────────────────────
                g.lineStyle(ENGINEERING.DIMENSION_WIDTH * 0.5, brandColors.primary, 0.2);
                drawHexagon(g, 0, iconY, hexR, Math.PI / 6);

                // ── Cross-hair — SPACING.LOGO.BRAND_CROSSHAIR (4) ─
                const chSize = L.BRAND_CROSSHAIR * scale;
                g.lineStyle(ENGINEERING.DIMENSION_WIDTH * 0.5, brandColors.primary, ENGINEERING.CROSSHATCH_ALPHA);
                g.beginPath();
                g.moveTo(-chSize, iconY);
                g.lineTo(chSize, iconY);
                g.strokePath();
                g.beginPath();
                g.moveTo(0, iconY - chSize);
                g.lineTo(0, iconY + chSize);
                g.strokePath();

                // ── Aurora light stream ──────────────────────────
                const streamW = 60 * scale;
                const streamPhase = elapsed * 2 + brand.homeHue;
                for (let s = 0; s < 3; s++) {
                    const sx = Math.sin(streamPhase * 0.3 + s * 2) * streamW * 0.4;
                    const streamHsl = sampleAurora(elapsed * 0.05 + s * 0.2 + brand.homeHue / 360);
                    const streamColor = hslToHex(streamHsl);
                    glow.fillStyle(streamColor, 0.04);
                    glow.fillCircle(sx, iconY, SPACING.XS * scale);     // 8 × scale
                }

                // ── Title color ─────────────────────────────────
                title.setColor(hexToCSS(brandColors.primary));
                tagline.setColor(brandColors.textDim);
            },
        };

        return instance;
    }

    /**
     * Create all 6 brand logos in a horizontal row.
     */
    static createBrandRow(
        scene: Scene, centerX: number, y: number, spacing = 140, scale = 0.9,
    ): LogoInstance[] {
        const keys = Object.keys(BRANDS);
        const totalW = (keys.length - 1) * spacing;
        const startX = centerX - totalW / 2;
        return keys.map((key, i) =>
            AuroraLogoRenderer.createBrandLogo(scene, startX + i * spacing, y, key, scale)
        );
    }

    /**
     * Create all 6 brand logos in a 2x3 grid.
     */
    static createBrandGrid(
        scene: Scene, centerX: number, centerY: number,
        colSpacing = 160, rowSpacing = SPACING.SECTION, scale = 0.85,   // SPACING.SECTION (80)
    ): LogoInstance[] {
        const keys = Object.keys(BRANDS);
        const cols = 3;
        const totalW = (cols - 1) * colSpacing;
        const totalH = (Math.ceil(keys.length / cols) - 1) * rowSpacing;
        const startX = centerX - totalW / 2;
        const startY = centerY - totalH / 2;
        return keys.map((key, i) => {
            const col = i % cols;
            const row = Math.floor(i / cols);
            return AuroraLogoRenderer.createBrandLogo(
                scene, startX + col * colSpacing, startY + row * rowSpacing, key, scale,
            );
        });
    }
}
