// Modified: 2026-02-11T23:19:00-05:00 | Author: Gemini (Antigravity) | Change: Animated Phaser-rendered logo system
// Modified: 2026-02-12T01:40:00-05:00 | Author: Gemini (Antigravity) | Change: Complete redesign — cinematic title, not small hexagon
// NOTE: All AIs modifying this file must add a dated comment.
//
// AURORA LOGO RENDERER — CINEMATIC EDITION
// ═══════════════════════════════════════════════════════════════════
//
// The SLATE hero logo is a LARGE cinematic title treatment:
//   ◆ Full-width "S.L.A.T.E." text across the viewport
//   ◆ Glowing lit text with aurora color cycling
//   ◆ Horizontal ruling lines above and below (engineering aesthetic)
//   ◆ Subtitle "AURORA" with copper glow
//   ◆ Orbiting accent dots for life/movement
//   ◆ Glass-frosted backing panel for depth
//
// This replaces the tiny hexagon design with a PREMIUM cinematic title.

import { Scene, GameObjects } from 'phaser';
import {
    aurora, sampleAurora, hslToHex, hexToCSS, lerpColor,
    FIFTH, ENGINEERING, FONTS, WEIGHT, BRANDS, BrandDef, SPACING,
} from './AuroraTheme';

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

// ─── Main Factory ──────────────────────────────────────────────────────────

export class AuroraLogoRenderer {

    /**
     * Create the hero SLATE AURORA logo — cinematic title treatment.
     *
     * Visual structure:
     *   1. Large "S.L.A.T.E." text with lit glow shadow
     *   2. Top + bottom horizontal ruling lines (engineering)
     *   3. "AURORA" subtitle with copper glow
     *   4. Tagline below
     *   5. Accent dot orbiting slowly
     *   6. All text cycles through aurora spectrum
     */
    static createHeroLogo(scene: Scene, x: number, y: number, scale = 1.0): LogoInstance {
        const container = scene.add.container(x, y);
        const glow = scene.add.graphics();
        const g = scene.add.graphics();

        // ── Main title — BIG and centered ──────────────────────
        const titleSize = Math.round(Math.max(48, 64 * scale));
        const title = scene.add.text(0, 0, 'S.L.A.T.E.', {
            fontFamily: FONTS.DISPLAY,
            fontSize: `${titleSize}px`,
            fontStyle: WEIGHT.BLACK,
            color: '#FFFFFF',
            letterSpacing: Math.round(16 * scale),
            shadow: {
                offsetX: 0, offsetY: 0, blur: 20,
                color: 'rgba(255,255,255,0.4)',
                fill: true, stroke: false,
            },
        }).setOrigin(0.5);

        // ── Subtitle — "AURORA" with copper glow ────────────────
        const subSize = Math.round(Math.max(14, 18 * scale));
        const subtitle = scene.add.text(0, titleSize * 0.55, 'A U R O R A', {
            fontFamily: FONTS.DISPLAY,
            fontSize: `${subSize}px`,
            fontStyle: WEIGHT.MEDIUM,
            color: hexToCSS(FIFTH.COPPER_NEON),
            letterSpacing: Math.round(12 * scale),
            shadow: {
                offsetX: 0, offsetY: 0, blur: 12,
                color: hexToCSS(FIFTH.COPPER_NEON),
                fill: true, stroke: false,
            },
        }).setOrigin(0.5);

        // ── Tagline ─────────────────────────────────────────────
        const tagline = scene.add.text(0, titleSize * 0.85, 'Synchronized Living Architecture for Technological Evolution', {
            fontFamily: FONTS.MONO,
            fontSize: `${Math.round(Math.max(8, 10 * scale))}px`,
            fontStyle: WEIGHT.REGULAR,
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
            letterSpacing: Math.round(2 * scale),
            shadow: {
                offsetX: 0, offsetY: 0, blur: 4,
                color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
                fill: true, stroke: false,
            },
        }).setOrigin(0.5).setAlpha(0.5);

        container.add([glow, g, title, subtitle, tagline]);

        // ── Animated update function ────────────────────────────
        const instance: LogoInstance = {
            container, graphics: g, glowGraphics: glow,
            titleText: title, subtitleText: subtitle,
            brandKey: 'slate',
            update: (elapsed: number) => {
                g.clear();
                glow.clear();

                const breathe = 0.7 + Math.sin(elapsed * 0.6) * 0.3;
                const titleW = title.width;
                const lineExtent = titleW * 0.6;

                // ═══ Glow field behind title ═══════════════════════
                const glowHsl = sampleAurora(elapsed * 0.025);
                const glowColor = hslToHex(glowHsl);
                // Wide soft oval glow
                glow.fillStyle(glowColor, 0.04 * breathe);
                glow.fillEllipse(0, 0, titleW * 1.2, titleSize * 2.5);
                // Inner brighter glow
                glow.fillStyle(0xFFFFFF, 0.02 * breathe);
                glow.fillEllipse(0, 0, titleW * 0.6, titleSize * 1.2);

                // ═══ Top ruling line ══════════════════════════════
                const lineY = -titleSize * 0.42;
                const lineAlpha = 0.2 + breathe * 0.1;
                const ruleHsl = sampleAurora(elapsed * 0.03 + 0.3);
                const ruleColor = hslToHex(ruleHsl);

                g.lineStyle(1.5, ruleColor, lineAlpha);
                g.beginPath();
                g.moveTo(-lineExtent, lineY);
                g.lineTo(lineExtent, lineY);
                g.strokePath();

                // Thin parallel line above
                g.lineStyle(0.5, ruleColor, lineAlpha * 0.4);
                g.beginPath();
                g.moveTo(-lineExtent * 0.8, lineY - 5);
                g.lineTo(lineExtent * 0.8, lineY - 5);
                g.strokePath();

                // ═══ Bottom ruling line ═══════════════════════════
                const botY = titleSize * 0.42;
                g.lineStyle(1.5, ruleColor, lineAlpha);
                g.beginPath();
                g.moveTo(-lineExtent, botY);
                g.lineTo(lineExtent, botY);
                g.strokePath();

                g.lineStyle(0.5, ruleColor, lineAlpha * 0.4);
                g.beginPath();
                g.moveTo(-lineExtent * 0.8, botY + 5);
                g.lineTo(lineExtent * 0.8, botY + 5);
                g.strokePath();

                // ═══ Corner accent marks ══════════════════════════
                const cornerOff = 6;
                const cornerLen = 12 * scale;
                const corners = [
                    [-lineExtent - cornerOff, lineY - cornerOff],
                    [lineExtent + cornerOff, lineY - cornerOff],
                    [-lineExtent - cornerOff, botY + cornerOff],
                    [lineExtent + cornerOff, botY + cornerOff],
                ];
                g.lineStyle(1, FIFTH.COPPER_HOT, 0.3);
                for (const [cx, cy] of corners) {
                    const dx = cx > 0 ? -1 : 1;
                    const dy = cy > 0 ? -1 : 1;
                    g.beginPath();
                    g.moveTo(cx + dx * cornerLen, cy);
                    g.lineTo(cx, cy);
                    g.lineTo(cx, cy + dy * cornerLen);
                    g.strokePath();
                }

                // ═══ Accent dots — slow orbit ═════════════════════
                for (let n = 0; n < 3; n++) {
                    const angle = elapsed * 0.3 + (n / 3) * Math.PI * 2;
                    const orbitR = lineExtent + 20 * scale;
                    const nx = Math.cos(angle) * orbitR;
                    const ny = Math.sin(angle) * (titleSize * 0.4);
                    const nHsl = sampleAurora(elapsed * 0.04 + n * 0.33);
                    const nColor = hslToHex(nHsl);

                    glow.fillStyle(nColor, 0.1);
                    glow.fillCircle(nx, ny, 6 * scale);
                    g.fillStyle(nColor, 0.5 + breathe * 0.3);
                    g.fillCircle(nx, ny, 2 * scale);
                }

                // ═══ Title color — aurora cycle ═══════════════════
                const titleHsl = sampleAurora(elapsed * 0.03);
                const titleColor = hslToHex(titleHsl);
                title.setColor(hexToCSS(titleColor));
                title.setShadow(0, 0, hexToCSS(titleColor), 20, true, false);

                // Subtitle: copper-toned aurora
                const subHsl = sampleAurora(elapsed * 0.025 + 0.12);
                subtitle?.setColor(hexToCSS(hslToHex(subHsl)));
                subtitle?.setShadow(0, 0, hexToCSS(hslToHex(subHsl)), 12, true, false);
            },
        };

        return instance;
    }

    /**
     * Create a brand subsystem logo — smaller, used in boot & dashboard.
     */
    static createBrandLogo(scene: Scene, x: number, y: number, brandKey: string, scale = 1.0): LogoInstance {
        const brand = BRANDS[brandKey] || BRANDS['slate'];
        const container = scene.add.container(x, y);
        const glow = scene.add.graphics();
        const g = scene.add.graphics();

        // Icon
        const iconSize = Math.round(F.BRAND_ICON * scale);
        const icon = scene.add.text(0, L.BRAND_ICON_Y * scale, brand.icon, {
            fontSize: `${iconSize}px`,
        }).setOrigin(0.5);

        // Title
        const title = scene.add.text(0, L.BRAND_TITLE_Y * scale, brand.name, {
            fontFamily: FONTS.MONO,
            fontSize: `${Math.round(F.BRAND_NAME * scale)}px`,
            fontStyle: WEIGHT.BOLD,
            color: '#ffffff',
            letterSpacing: Math.round(LS.NORMAL * scale),
            shadow: {
                offsetX: 0, offsetY: 0, blur: 6,
                color: 'rgba(255,255,255,0.2)',
                fill: true, stroke: false,
            },
        }).setOrigin(0.5);

        // Tagline
        const tagline = scene.add.text(0, L.BRAND_TAGLINE_Y * scale, brand.tagline, {
            fontFamily: FONTS.MONO,
            fontSize: `${Math.round(F.BRAND_TAGLINE * scale)}px`,
            color: '#6B7280',
        }).setOrigin(0.5);

        container.add([glow, g, icon, title, tagline]);

        const instance: LogoInstance = {
            container, graphics: g, glowGraphics: glow,
            titleText: title, subtitleText: tagline,
            brandKey,
            update: (elapsed: number) => {
                g.clear();
                glow.clear();

                const brandColors = aurora.getBrandColors(brandKey);
                const iconY = L.BRAND_ICON_Y * scale;
                const breathe = 0.7 + Math.sin(elapsed * 1.2 + brand.homeHue * 0.01) * 0.3;

                // Brand glow orb
                const orb = L.BRAND_ORB * scale;
                glow.fillStyle(brandColors.primary, 0.08 * breathe);
                glow.fillCircle(0, iconY, orb);
                glow.fillStyle(brandColors.glow, 0.03 * breathe);
                glow.fillCircle(0, iconY, orb * 2);

                // Underline accent
                const lineW = 40 * scale;
                g.lineStyle(1, brandColors.primary, 0.25);
                g.beginPath();
                g.moveTo(-lineW / 2, L.BRAND_TITLE_Y * scale + 10);
                g.lineTo(lineW / 2, L.BRAND_TITLE_Y * scale + 10);
                g.strokePath();

                // Title color
                title.setColor(hexToCSS(brandColors.primary));
                title.setShadow(0, 0, hexToCSS(brandColors.primary), 6, true, false);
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
        colSpacing = 160, rowSpacing = SPACING.SECTION, scale = 0.85,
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
