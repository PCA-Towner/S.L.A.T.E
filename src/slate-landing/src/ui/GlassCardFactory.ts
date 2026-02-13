// Modified: 2026-02-11T20:20:00-05:00 | Author: Gemini (Antigravity) | Change: Create GlassCardFactory for SLATE-wide translucent UI
// Modified: 2026-02-11T23:35:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora unified theme — replace SLATE_TOKENS with Aurora
// Modified: 2026-02-12T01:25:00-05:00 | Author: Gemini (Antigravity) | Change: CLEAR GLASS + glow hovers + lit text + surface reflections
// NOTE: All AIs modifying this file must add a dated comment.
// ─── GlassCardFactory ──────────────────────────────────────────────────────
// Reusable Phaser Graphics renderer for CLEAR glassmorphism cards.
// Cards have visible frosted surfaces with glow hovers and lit text.

import Phaser from 'phaser';
import { GLASS, MOTION } from '../config';
import { FONTS, WEIGHT, FIFTH, aurora, hexToCSS } from '../systems/AuroraTheme';

export interface GlassCardOptions {
    x: number;
    y: number;
    width: number;
    height: number;
    radius?: number;
    accentColor?: number;
    borderWidth?: number;
    hasTopGlow?: boolean;
    interactive?: boolean;
    origin?: { x: number; y: number };
}

export interface GlassCardResult {
    container: Phaser.GameObjects.Container;
    bg: Phaser.GameObjects.Graphics;
    border: Phaser.GameObjects.Graphics;
    glow: Phaser.GameObjects.Graphics | null;
    hitArea: Phaser.GameObjects.Rectangle;
    glowCircle: Phaser.GameObjects.Graphics | null;
    setAccent: (color: number) => void;
    animateIn: (delay?: number) => void;
}

/**
 * Factory that creates CLEAR glass cards for SLATE UI.
 * Cards have:
 *   - Frosted glass fill (visible, 10-16% alpha)
 *   - Radial glow on hover (accent-colored bloom behind card)
 *   - Top-edge inner shine + bottom reflection line
 *   - Lit text shadows for depth
 *   - Accent-colored hover border with glow
 */
export class GlassCardFactory {

    /**
     * Create a single clear glass card with all effects.
     */
    static create(scene: Phaser.Scene, opts: GlassCardOptions): GlassCardResult {
        const {
            x, y, width, height,
            radius = 14,
            accentColor = FIFTH.COPPER_HOT,
            borderWidth = 1.5,
            hasTopGlow = true,
            interactive = true,
            origin = { x: 0.5, y: 0.5 },
        } = opts;

        const container = scene.add.container(x, y);
        const halfW = width * origin.x;
        const halfH = height * origin.y;

        // ── Radial glow behind card (hidden until hover) ──
        const glowCircle = scene.add.graphics();
        glowCircle.setAlpha(0);
        // Draw soft radial glow
        const glowRadius = Math.max(width, height) * 0.6;
        const glowSteps = 8;
        for (let i = glowSteps; i >= 0; i--) {
            const t = i / glowSteps;
            glowCircle.fillStyle(accentColor, 0.08 * t * t);
            glowCircle.fillCircle(0, 0, glowRadius * (1 - t * 0.5));
        }
        container.add(glowCircle);

        // ── Background fill (CLEAR GLASS — visibly frosted) ──
        const bg = scene.add.graphics();
        bg.fillStyle(0xFFFFFF, aurora.getSurfaceAlpha());
        bg.fillRoundedRect(-halfW, -halfH, width, height, radius);
        container.add(bg);

        // ── Border (visible edge) ──
        const border = scene.add.graphics();
        border.lineStyle(borderWidth, 0xFFFFFF, GLASS.BORDER_ALPHA);
        border.strokeRoundedRect(-halfW, -halfH, width, height, radius);
        container.add(border);

        // ── Top edge shine (glass depth cue) ──
        let glow: Phaser.GameObjects.Graphics | null = null;
        if (hasTopGlow) {
            glow = scene.add.graphics();
            // Top shine
            glow.fillStyle(0xFFFFFF, GLASS.SHINE_ALPHA);
            glow.fillRoundedRect(-halfW + 2, -halfH + 1, width - 4, 2,
                { tl: radius, tr: radius, bl: 0, br: 0 });
            // Bottom reflection line
            glow.fillStyle(0xFFFFFF, 0.03);
            glow.fillRect(-halfW + 8, halfH - 3, width - 16, 1);
            // Diagonal specular highlight
            glow.lineStyle(1, 0xFFFFFF, 0.04);
            glow.beginPath();
            glow.moveTo(-halfW + width * 0.15, -halfH + 4);
            glow.lineTo(-halfW + width * 0.65, -halfH + height * 0.12);
            glow.strokePath();
            container.add(glow);
        }

        // ── Hit area for interactivity ──
        const hitArea = scene.add.rectangle(0, 0, width, height);
        hitArea.setOrigin(origin.x, origin.y);
        hitArea.setAlpha(0.001);
        container.add(hitArea);

        // ── Hover effects (glow + glass brighten + scale) ──
        if (interactive) {
            hitArea.setInteractive({ useHandCursor: true });
            hitArea.on('pointerover', () => {
                // Brighten glass
                bg.clear();
                bg.fillStyle(0xFFFFFF, GLASS.BG_HOVER_ALPHA);
                bg.fillRoundedRect(-halfW, -halfH, width, height, radius);

                // Accent border with glow
                border.clear();
                border.lineStyle(borderWidth + 0.5, accentColor, GLASS.BORDER_HOVER_ALPHA);
                border.strokeRoundedRect(-halfW, -halfH, width, height, radius);

                // Show radial glow bloom
                scene.tweens.add({
                    targets: glowCircle,
                    alpha: 0.6,
                    duration: MOTION.DURATION.NORMAL,
                    ease: MOTION.EASING.DECELERATE,
                });

                // Scale up slightly
                scene.tweens.add({
                    targets: container,
                    scaleX: 1.03,
                    scaleY: 1.03,
                    duration: MOTION.DURATION.NORMAL,
                    ease: MOTION.EASING.SPRING,
                });
            });

            hitArea.on('pointerout', () => {
                // Reset glass
                bg.clear();
                bg.fillStyle(0xFFFFFF, GLASS.BG_ALPHA);
                bg.fillRoundedRect(-halfW, -halfH, width, height, radius);

                // Reset border
                border.clear();
                border.lineStyle(borderWidth, 0xFFFFFF, GLASS.BORDER_ALPHA);
                border.strokeRoundedRect(-halfW, -halfH, width, height, radius);

                // Hide glow
                scene.tweens.add({
                    targets: glowCircle,
                    alpha: 0,
                    duration: MOTION.DURATION.SLOW,
                    ease: MOTION.EASING.STANDARD,
                });

                // Reset scale
                scene.tweens.add({
                    targets: container,
                    scaleX: 1,
                    scaleY: 1,
                    duration: MOTION.DURATION.NORMAL,
                    ease: MOTION.EASING.STANDARD,
                });
            });
        }

        // ── Entry animation ──
        container.setAlpha(0);
        container.setScale(0.95);

        const animateIn = (delay = 0) => {
            scene.tweens.add({
                targets: container,
                alpha: 1,
                scaleX: 1,
                scaleY: 1,
                duration: MOTION.DURATION.REVEAL,
                ease: MOTION.EASING.DECELERATE,
                delay,
            });
        };

        // ── Accent color setter ──
        const setAccent = (color: number) => {
            hitArea.off('pointerover');
            hitArea.on('pointerover', () => {
                bg.clear();
                bg.fillStyle(0xFFFFFF, GLASS.BG_HOVER_ALPHA);
                bg.fillRoundedRect(-halfW, -halfH, width, height, radius);
                border.clear();
                border.lineStyle(borderWidth + 0.5, color, GLASS.BORDER_HOVER_ALPHA);
                border.strokeRoundedRect(-halfW, -halfH, width, height, radius);
            });
        };

        return { container, bg, border, glow, hitArea, glowCircle, setAccent, animateIn };
    }

    /**
     * Create a row of feature cards with staggered animation and lit text.
     */
    static createRow(
        scene: Phaser.Scene,
        cards: Array<{ icon: string; title: string; desc: string; color: number }>,
        y: number,
        cardWidth = 280,
        cardHeight = 200,
        gap = 24,
    ): GlassCardResult[] {
        const totalWidth = cards.length * cardWidth + (cards.length - 1) * gap;
        const startX = (scene.scale.width - totalWidth) / 2 + cardWidth / 2;
        const results: GlassCardResult[] = [];

        cards.forEach((card, i) => {
            const cx = startX + i * (cardWidth + gap);
            const result = GlassCardFactory.create(scene, {
                x: cx,
                y,
                width: cardWidth,
                height: cardHeight,
                accentColor: card.color,
            });

            // Icon (larger)
            const iconText = scene.add.text(0, -cardHeight * 0.25, card.icon, {
                fontSize: '42px',
            }).setOrigin(0.5);
            result.container.add(iconText);

            // Title with lit glow
            const titleText = scene.add.text(0, -cardHeight * 0.02, card.title, {
                fontFamily: FONTS.DISPLAY,
                fontSize: '20px',
                fontStyle: 'bold',
                color: aurora.getTextPrimary(),
                shadow: {
                    offsetX: 0, offsetY: 0, blur: 8,
                    color: 'rgba(255,255,255,0.25)',
                    fill: true, stroke: false,
                },
            }).setOrigin(0.5);
            result.container.add(titleText);

            // Description
            const descText = scene.add.text(0, cardHeight * 0.18, card.desc, {
                fontFamily: FONTS.BODY,
                fontSize: '14px',
                color: aurora.getTextSecondary(),
                align: 'center',
                wordWrap: { width: cardWidth - 40 },
            }).setOrigin(0.5);
            result.container.add(descText);

            // Staggered entrance
            result.animateIn(i * MOTION.STAGGER.DRAMATIC);
            results.push(result);
        });

        return results;
    }

    /**
     * Create a glass panel (wider, for content sections).
     */
    static createPanel(
        scene: Phaser.Scene,
        x: number, y: number,
        width: number, height: number,
        accentColor: number = FIFTH.COPPER_HOT,
    ): GlassCardResult {
        return GlassCardFactory.create(scene, {
            x, y, width, height,
            radius: 16,
            accentColor,
            hasTopGlow: true,
            interactive: false,
        });
    }

    /**
     * Create a glassmorphism button with accent glow.
     */
    static createButton(
        scene: Phaser.Scene,
        x: number, y: number,
        label: string,
        color: number,
        onClick: () => void,
        width = 220,
        height = 52,
    ): Phaser.GameObjects.Container {
        const card = GlassCardFactory.create(scene, {
            x, y, width, height,
            radius: height / 2,
            accentColor: color,
            borderWidth: 1.5,
            hasTopGlow: false,
        });

        const text = scene.add.text(0, 0, label, {
            fontFamily: FONTS.DISPLAY,
            fontSize: '16px',
            fontStyle: 'bold',
            color: aurora.getTextPrimary(),
            letterSpacing: 1,
            shadow: {
                offsetX: 0, offsetY: 0, blur: 6,
                color: hexToCSS(color),
                fill: true, stroke: false,
            },
        }).setOrigin(0.5);
        card.container.add(text);

        card.hitArea.on('pointerdown', onClick);
        card.animateIn();

        return card.container;
    }
}
