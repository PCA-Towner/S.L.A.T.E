// Modified: 2026-02-11T23:19:00-05:00 | Author: Gemini (Antigravity) | Change: Animated Phaser-rendered logo system — engineering + aurora
// NOTE: All AIs modifying this file must add a dated comment.
//
// AURORA LOGO RENDERER
// ═══════════════════════════════════════════════════════════════════
// Code-rendered animated logos for all brands:
//   - SLATE Aurora (primary hero logo)
//   - Antigravity, Claude, Copilot, Ollama, Phaser (subsystem logos)
//
// All logos are:
//   - Resolution-independent (vector via Phaser.Graphics)
//   - Aurora-responsive (shift with dark/light slider)
//   - Animated (aurora light streams, scan-line pulses, glow breathing)
//   - Engineering-themed (dimension lines, callout labels, cross-hairs)

import { Scene, GameObjects } from 'phaser';
import {
    aurora, sampleAurora, hslToHex, hexToCSS, lerpColor,
    FIFTH, ENGINEERING, FONTS, WEIGHT, BRANDS, BrandDef,
} from './AuroraTheme';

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
     * Create the hero SLATE AURORA logo — large, cinematic, animated.
     * @param scene  Phaser scene to add to
     * @param x      Center X
     * @param y      Center Y
     * @param scale  Size multiplier (1.0 = 240px wide hero)
     */
    static createHeroLogo(scene: Scene, x: number, y: number, scale = 1.0): LogoInstance {
        const container = scene.add.container(x, y);
        const glow = scene.add.graphics();
        const g = scene.add.graphics();

        // Hero title text
        const title = scene.add.text(0, 0, 'S.L.A.T.E.', {
            fontFamily: FONTS.DISPLAY,
            fontSize: `${Math.round(36 * scale)}px`,
            fontStyle: WEIGHT.BLACK,
            color: hexToCSS(FIFTH.CYAN_GLOW),
            letterSpacing: Math.round(8 * scale),
        }).setOrigin(0.5);

        const subtitle = scene.add.text(0, Math.round(30 * scale), 'A U R O R A', {
            fontFamily: FONTS.DISPLAY,
            fontSize: `${Math.round(12 * scale)}px`,
            fontStyle: WEIGHT.MEDIUM,
            color: hexToCSS(FIFTH.COPPER_NEON),
            letterSpacing: Math.round(12 * scale),
        }).setOrigin(0.5);

        // Engineering frame around the logo
        const frameW = 260 * scale;
        const frameH = 80 * scale;

        container.add([glow, g, title, subtitle]);

        const instance: LogoInstance = {
            container, graphics: g, glowGraphics: glow,
            titleText: title, subtitleText: subtitle,
            brandKey: 'slate',
            update: (elapsed: number) => {
                g.clear();
                glow.clear();

                // ── Aurora glow pulse behind logo ────────────────
                const glowAlpha = 0.04 + Math.sin(elapsed * 0.8) * 0.02;
                for (let ring = 3; ring >= 0; ring--) {
                    const ringHsl = sampleAurora(elapsed * 0.03 + ring * 0.15);
                    const ringColor = hslToHex(ringHsl);
                    const radius = (60 + ring * 25) * scale;
                    glow.fillStyle(ringColor, glowAlpha * (1 - ring * 0.2));
                    glow.fillEllipse(0, 10 * scale, radius * 2, radius * 1.2);
                }

                // ── Engineering corner brackets ─────────────────
                const bracketSize = 12 * scale;
                const borderColor = aurora.getBorderColor();
                g.lineStyle(1, borderColor, 0.5);

                // Top-left
                g.moveTo(-frameW / 2, -frameH / 2 + bracketSize);
                g.lineTo(-frameW / 2, -frameH / 2);
                g.lineTo(-frameW / 2 + bracketSize, -frameH / 2);
                // Top-right
                g.moveTo(frameW / 2 - bracketSize, -frameH / 2);
                g.lineTo(frameW / 2, -frameH / 2);
                g.lineTo(frameW / 2, -frameH / 2 + bracketSize);
                // Bottom-left
                g.moveTo(-frameW / 2, frameH / 2 - bracketSize);
                g.lineTo(-frameW / 2, frameH / 2);
                g.lineTo(-frameW / 2 + bracketSize, frameH / 2);
                // Bottom-right
                g.moveTo(frameW / 2 - bracketSize, frameH / 2);
                g.lineTo(frameW / 2, frameH / 2);
                g.lineTo(frameW / 2, frameH / 2 - bracketSize);
                g.strokePath();

                // ── Copper scan-line accents (left + right) ─────
                const scanY = -5 * scale;
                const scanW = 35 * scale;
                const pulse = 0.4 + Math.sin(elapsed * 1.5) * 0.3;
                for (let i = 0; i < 4; i++) {
                    const barY = scanY + (i - 1.5) * (4 * scale);
                    const bw = scanW * (1 - i * 0.12) * pulse;
                    g.fillStyle(FIFTH.COPPER_HOT, 0.5 * (1 - i * 0.15));
                    g.fillRect(-frameW / 2 - bw - 6 * scale, barY, bw, 2 * scale);
                    g.fillRect(frameW / 2 + 6 * scale, barY, bw, 2 * scale);
                }

                // ── Dimension line under subtitle ───────────────
                const dimY = 44 * scale;
                const dimW = 180 * scale;
                g.lineStyle(1, ENGINEERING.DIMENSION_COLOR, 0.3);
                g.moveTo(-dimW / 2, dimY);
                g.lineTo(dimW / 2, dimY);
                g.strokePath();
                // Tick marks
                g.moveTo(-dimW / 2, dimY - 3 * scale);
                g.lineTo(-dimW / 2, dimY + 3 * scale);
                g.moveTo(dimW / 2, dimY - 3 * scale);
                g.lineTo(dimW / 2, dimY + 3 * scale);
                g.strokePath();

                // ── Title color: cycle through full aurora ───────
                const titleHsl = sampleAurora(elapsed * 0.04);
                title.setColor(hexToCSS(hslToHex(titleHsl)));

                // ── Subtitle color: copper zone aurora ───────────
                const subHsl = sampleAurora(elapsed * 0.03 + 0.65);
                subtitle?.setColor(hexToCSS(hslToHex(subHsl)));
            },
        };

        return instance;
    }

    /**
     * Create a brand subsystem logo — smaller, used in boot & dashboard.
     * @param scene    Phaser scene
     * @param x        Center X
     * @param y        Center Y
     * @param brandKey Key from BRANDS (e.g., 'claude', 'ollama')
     * @param scale    Size multiplier (1.0 = 120px wide)
     */
    static createBrandLogo(scene: Scene, x: number, y: number, brandKey: string, scale = 1.0): LogoInstance {
        const brand = BRANDS[brandKey] || BRANDS['slate'];
        const container = scene.add.container(x, y);
        const glow = scene.add.graphics();
        const g = scene.add.graphics();

        const iconSize = Math.round(20 * scale);
        const icon = scene.add.text(0, -8 * scale, brand.icon, {
            fontSize: `${iconSize}px`,
        }).setOrigin(0.5);

        const title = scene.add.text(0, 14 * scale, brand.name, {
            fontFamily: FONTS.MONO,
            fontSize: `${Math.round(9 * scale)}px`,
            fontStyle: WEIGHT.BOLD,
            color: '#ffffff',
            letterSpacing: Math.round(2 * scale),
        }).setOrigin(0.5);

        const tagline = scene.add.text(0, 26 * scale, brand.tagline, {
            fontFamily: FONTS.MONO,
            fontSize: `${Math.round(7 * scale)}px`,
            color: '#4B5563',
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

                // ── Brand glow orb ──────────────────────────────
                const orb = 22 * scale;
                const orbAlpha = 0.06 + Math.sin(elapsed * 1.2 + brand.homeHue * 0.01) * 0.03;
                glow.fillStyle(brandColors.primary, orbAlpha);
                glow.fillCircle(0, -4 * scale, orb);
                glow.fillStyle(brandColors.glow, orbAlpha * 0.3);
                glow.fillCircle(0, -4 * scale, orb * 2);

                // ── Cross-hair registration mark ────────────────
                const chSize = 6 * scale;
                g.lineStyle(1, brandColors.primary, 0.2);
                g.moveTo(-chSize, -4 * scale);
                g.lineTo(chSize, -4 * scale);
                g.moveTo(0, -4 * scale - chSize);
                g.lineTo(0, -4 * scale + chSize);
                g.strokePath();

                // ── Frame ───────────────────────────────────────
                const fw = 100 * scale;
                const fh = 50 * scale;
                g.lineStyle(1, brandColors.primary, 0.15);
                g.strokeRect(-fw / 2, -fh / 2, fw, fh);

                // ── Aurora light stream flowing through logo ────
                const streamY = -4 * scale;
                const streamW = 60 * scale;
                const streamPhase = elapsed * 2 + brand.homeHue;
                for (let s = 0; s < 3; s++) {
                    const sx = Math.sin(streamPhase * 0.3 + s * 2) * streamW * 0.4;
                    const streamHsl = sampleAurora(elapsed * 0.05 + s * 0.2 + brand.homeHue / 360);
                    const streamColor = hslToHex(streamHsl);
                    glow.fillStyle(streamColor, 0.04);
                    glow.fillCircle(sx, streamY, 8 * scale);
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
        colSpacing = 160, rowSpacing = 80, scale = 0.85,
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
