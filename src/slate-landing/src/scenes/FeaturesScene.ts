// Modified: 2026-02-11T20:20:00-05:00 | Author: Gemini (Antigravity) | Change: Create FeaturesScene — animated feature showcase
// Modified: 2026-02-11T23:25:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora rebrand — fonts, colors, engineering labels
// Modified: 2026-02-12T03:35:00-05:00 | Author: Gemini (Antigravity) | Change: Add parallax movement, lock theme consistency
// Modified: 2026-02-13T05:00:00Z | Author: Gemini (Antigravity) | Change: Add data flow particles to Orchestrator diagram
// NOTE: All AIs modifying this file must add a dated comment.
// ─── FeaturesScene ─────────────────────────────────────────────────────────
// Spec 032 Section 2: "WHAT IT DOES" — 5 feature glass cards with animation
// Target: Prefrontal cortex (understanding) — Duration: 8-20 seconds

import { Scene } from 'phaser';
import { aurora, hexToCSS, FONTS, WEIGHT, ENGINEERING, FIFTH } from '../systems/AuroraTheme';
import { AuroraSliderBridge } from '../systems/AuroraSliderBridge';
import { COMMERCIAL_CONFIG, DASHBOARD_CONFIG, MOTION, SDK_CONFIG } from '../config';
import { GlassCardFactory } from '../ui/GlassCardFactory';
import { ParallaxManager } from '../systems/ParallaxManager';

export class FeaturesScene extends Scene {
    private elapsed = 0;
    private parallax!: ParallaxManager;
    private flowParticles: Array<{ x: number; y: number; targetX: number; targetY: number; progress: number; speed: number; color: number }> = [];
    private particleGraphics: Phaser.GameObjects.Graphics | null = null;

    constructor() {
        super('FeaturesScene');
    }

    create(): void {
        const { width, height } = this.scale;
        const cx = width * 0.5;

        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 0, 0, 0);
        AuroraSliderBridge.wire(this, 'restart');
        this.parallax = new ParallaxManager(this);
        this.flowParticles = [];

        // ── Section header ─────────────────────────────────────
        const headerLine = this.add.graphics();
        headerLine.lineStyle(1, FIFTH.COPPER_HOT, 0.3);
        headerLine.lineBetween(cx - 100, height * 0.06, cx + 100, height * 0.06);

        const label = this.add.text(cx, height * 0.04, 'WHAT SLATE DOES', {
            fontFamily: FONTS.MONO,
            fontSize: '11px',
            color: hexToCSS(FIFTH.COPPER_HOT),
            letterSpacing: 6,
        }).setOrigin(0.5).setAlpha(0);

        const heading = this.add.text(cx, height * 0.10, 'Everything You Need.\nNothing You Don\'t.', {
            fontFamily: FONTS.DISPLAY,
            fontSize: '32px',
            fontStyle: WEIGHT.BOLD,
            color: aurora.getTextPrimary(),
            align: 'center',
            lineSpacing: 8,
        }).setOrigin(0.5).setAlpha(0);
        this.parallax.register(heading, 0.02);

        // ── Feature cards (5 cards — Miller's Law) ─────────────
        const cardWidth = Math.min(280, (width - 100) / 5 - 16);
        const cardHeight = 200;
        const featureY = height * 0.38;

        GlassCardFactory.createRow(
            this,
            [...COMMERCIAL_CONFIG.FEATURES],
            featureY,
            cardWidth,
            cardHeight,
            20,
        );

        // ── SDK Architecture cards ─────────────────────────────
        const sdkY = height * 0.68;
        const sdkCards = [
            { icon: SDK_CONFIG.COPILOT.ICON, title: SDK_CONFIG.COPILOT.LABEL, desc: SDK_CONFIG.COPILOT.CAPABILITIES.join(' · '), color: SDK_CONFIG.COPILOT.COLOR },
            { icon: SDK_CONFIG.CLAUDE.ICON, title: SDK_CONFIG.CLAUDE.LABEL, desc: SDK_CONFIG.CLAUDE.CAPABILITIES.join(' · '), color: SDK_CONFIG.CLAUDE.COLOR },
            { icon: SDK_CONFIG.ANTIGRAVITY.ICON, title: SDK_CONFIG.ANTIGRAVITY.LABEL, desc: SDK_CONFIG.ANTIGRAVITY.CAPABILITIES.join(' · '), color: SDK_CONFIG.ANTIGRAVITY.COLOR },
        ];

        const sdkCardWidth = Math.min(340, (width - 80) / 3 - 16);
        GlassCardFactory.createRow(this, sdkCards, sdkY, sdkCardWidth, 120, 24);

        // ── Connection lines between SDK cards ─────────────────
        const connGraphics = this.add.graphics();
        connGraphics.lineStyle(1, aurora.getBorderColor(), 0.15);
        const lineY = sdkY - 80;
        connGraphics.lineBetween(cx - sdkCardWidth - 12, lineY, cx + sdkCardWidth + 12, lineY);

        // Center label
        const orchLabel = this.add.text(cx, lineY - 12, '⚙ SLATE ORCHESTRATOR', {
            fontFamily: FONTS.MONO,
            fontSize: '10px',
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
            letterSpacing: 2,
        }).setOrigin(0.5).setAlpha(0);

        // ── Bottom tagline ─────────────────────────────────────
        const tagline = this.add.text(cx, height * 0.88, 'HARDWARE · SOFTWARE · TOKENWARE\nOne unified system. Zero cloud costs.', {
            fontFamily: FONTS.BODY,
            fontSize: '14px',
            color: aurora.getTextSecondary(),
            align: 'center',
            lineSpacing: 6,
        }).setOrigin(0.5).setAlpha(0);

        // ── Animations ─────────────────────────────────────────
        this.tweens.add({ targets: label, alpha: 0.7, duration: MOTION.DURATION.REVEAL, delay: 200 });
        this.tweens.add({ targets: heading, alpha: 1, duration: MOTION.DURATION.REVEAL, delay: 400 });
        this.tweens.add({ targets: orchLabel, alpha: 0.5, duration: MOTION.DURATION.SLOW, delay: 1200 });
        this.tweens.add({ targets: tagline, alpha: 0.7, duration: MOTION.DURATION.SLOW, delay: 1600 });

        // ─── Data Flow Particles ───────────────────────────────
        this.particleGraphics = this.add.graphics();
        // Initialize particles moving along the lineY
        // Left side range: from (cx - sdkCardWidth - 12) to (cx + sdkCardWidth + 12)
        const minX = cx - sdkCardWidth - 12;
        const maxX = cx + sdkCardWidth + 12;

        for (let i = 0; i < 8; i++) {
            this.flowParticles.push({
                x: minX,
                y: lineY,
                targetX: maxX,
                targetY: lineY,
                progress: i / 8,
                speed: 0.2 + Math.random() * 0.1,
                color: aurora.getBrandColors('slate').primary
            });
        }
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;
        this.parallax.update();

        // Animate flow particles
        if (this.particleGraphics) {
            this.particleGraphics.clear();
            const minX = this.flowParticles.length > 0 ? this.flowParticles[0].x : 0; // simplified, we know start/end based on create
            // Actually let's just use the progress logic

            for (const p of this.flowParticles) {
                p.progress += p.speed * (delta / 1000);
                if (p.progress > 1) p.progress = 0;

                // Ping-pong or linear? Linear left-to-right
                const currentX = p.x + (p.targetX - p.x) * p.progress;
                const alpha = Math.sin(p.progress * Math.PI) * 0.8;

                this.particleGraphics.fillStyle(p.color, alpha);
                this.particleGraphics.fillCircle(currentX, p.y, 3);
            }
        }
    }
}
