// Modified: 2026-02-11T20:20:00-05:00 | Author: Gemini (Antigravity) | Change: Create GlassCardFactory for SLATE-wide translucent UI
// Modified: 2026-02-11T23:35:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora unified theme — replace SLATE_TOKENS with Aurora
// NOTE: All AIs modifying this file must add a dated comment.
// ─── GlassCardFactory ──────────────────────────────────────────────────────
// Reusable Phaser Graphics renderer for 100% translucent glassmorphism cards.
// Cards are FULLY transparent — visible only through borders, glow, and accents.

import Phaser from 'phaser';
import { GLASS, MOTION } from '../config';
import { FONTS, WEIGHT, FIFTH, aurora } from '../systems/AuroraTheme';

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
    setAccent: (color: number) => void;
    animateIn: (delay?: number) => void;
}

/**
 * Factory that creates translucent glass cards for SLATE UI.
 * All cards are 100% transparent fills — only visible through:
 *   - Subtle border (1px rgba white)
 *   - Top-edge inner glow (optional)
 *   - Accent-colored hover border
 */
export class GlassCardFactory {

    /**
     * Create a single glass card with all components.
     */
    static create(scene: Phaser.Scene, opts: GlassCardOptions): GlassCardResult {
        const {
            x, y, width, height,
            radius = 12,
            accentColor = FIFTH.COPPER_HOT,
            borderWidth = 1,
            hasTopGlow = true,
            interactive = true,
            origin = { x: 0.5, y: 0.5 },
        } = opts;

        const container = scene.add.container(x, y);
        const halfW = width * origin.x;
        const halfH = height * origin.y;

        // ── Background fill (barely visible, translucent) ──
        const bg = scene.add.graphics();
        bg.fillStyle(0xFFFFFF, GLASS.BG_ALPHA);
        bg.fillRoundedRect(-halfW, -halfH, width, height, radius);
        container.add(bg);

        // ── Border (subtle white edge) ──
        const border = scene.add.graphics();
        border.lineStyle(borderWidth, 0xFFFFFF, GLASS.BORDER_ALPHA);
        border.strokeRoundedRect(-halfW, -halfH, width, height, radius);
        container.add(border);

        // ── Top edge glow (optional inner shine) ──
        let glow: Phaser.GameObjects.Graphics | null = null;
        if (hasTopGlow) {
            glow = scene.add.graphics();
            glow.fillStyle(0xFFFFFF, GLASS.SHINE_ALPHA);
            // Thin rectangle at top of card
            glow.fillRoundedRect(-halfW + 1, -halfH + 1, width - 2, 2, { tl: radius, tr: radius, bl: 0, br: 0 });
            container.add(glow);
        }

        // ── Hit area for interactivity ──
        const hitArea = scene.add.rectangle(0, 0, width, height);
        hitArea.setOrigin(origin.x, origin.y);
        hitArea.setAlpha(0.001); // invisible but interactive
        container.add(hitArea);

        // ── Hover effects ──
        if (interactive) {
            hitArea.setInteractive({ useHandCursor: true });
            hitArea.on('pointerover', () => {
                bg.clear();
                bg.fillStyle(0xFFFFFF, GLASS.BG_HOVER_ALPHA);
                bg.fillRoundedRect(-halfW, -halfH, width, height, radius);

                border.clear();
                border.lineStyle(borderWidth, accentColor, GLASS.BORDER_HOVER_ALPHA);
                border.strokeRoundedRect(-halfW, -halfH, width, height, radius);

                scene.tweens.add({
                    targets: container,
                    scaleX: 1.02,
                    scaleY: 1.02,
                    duration: MOTION.DURATION.NORMAL,
                    ease: MOTION.EASING.SPRING,
                });
            });

            hitArea.on('pointerout', () => {
                bg.clear();
                bg.fillStyle(0xFFFFFF, GLASS.BG_ALPHA);
                bg.fillRoundedRect(-halfW, -halfH, width, height, radius);

                border.clear();
                border.lineStyle(borderWidth, 0xFFFFFF, GLASS.BORDER_ALPHA);
                border.strokeRoundedRect(-halfW, -halfH, width, height, radius);

                scene.tweens.add({
                    targets: container,
                    scaleX: 1,
                    scaleY: 1,
                    duration: MOTION.DURATION.NORMAL,
                    ease: MOTION.EASING.STANDARD,
                });
            });
        }

        // ── Animation ──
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
            // Update hover border color by re-binding events
            hitArea.off('pointerover');
            hitArea.on('pointerover', () => {
                bg.clear();
                bg.fillStyle(0xFFFFFF, GLASS.BG_HOVER_ALPHA);
                bg.fillRoundedRect(-halfW, -halfH, width, height, radius);
                border.clear();
                border.lineStyle(borderWidth, color, GLASS.BORDER_HOVER_ALPHA);
                border.strokeRoundedRect(-halfW, -halfH, width, height, radius);
            });
        };

        return { container, bg, border, glow, hitArea, setAccent, animateIn };
    }

    /**
     * Create a row of feature cards with staggered animation.
     */
    static createRow(
        scene: Phaser.Scene,
        cards: Array<{ icon: string; title: string; desc: string; color: number }>,
        y: number,
        cardWidth = 280,
        cardHeight = 160,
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

            // Icon
            const iconText = scene.add.text(0, -cardHeight * 0.25, card.icon, {
                fontSize: '36px',
            }).setOrigin(0.5);
            result.container.add(iconText);

            // Title
            const titleText = scene.add.text(0, -cardHeight * 0.02, card.title, {
                fontFamily: FONTS.DISPLAY,
                fontSize: '18px',
                fontStyle: 'bold',
                color: aurora.getTextPrimary(),
            }).setOrigin(0.5);
            result.container.add(titleText);

            // Description
            const descText = scene.add.text(0, cardHeight * 0.18, card.desc, {
                fontFamily: FONTS.BODY,
                fontSize: '13px',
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
     * Create a glassmorphism button with accent color.
     */
    static createButton(
        scene: Phaser.Scene,
        x: number, y: number,
        label: string,
        color: number,
        onClick: () => void,
        width = 200,
        height = 48,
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
            fontSize: '14px',
            fontStyle: 'bold',
            color: aurora.getTextPrimary(),
            letterSpacing: 1,
        }).setOrigin(0.5);
        card.container.add(text);

        card.hitArea.on('pointerdown', onClick);
        card.animateIn();

        return card.container;
    }
}
