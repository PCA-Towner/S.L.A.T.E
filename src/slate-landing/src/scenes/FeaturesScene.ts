// Modified: 2026-02-11T20:20:00-05:00 | Author: Gemini (Antigravity) | Change: Create FeaturesScene — animated feature showcase
// Modified: 2026-02-11T23:25:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora rebrand — fonts, colors, engineering labels
// Modified: 2026-02-12T03:35:00-05:00 | Author: Gemini (Antigravity) | Change: Add parallax movement, lock theme consistency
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

    constructor() {
        super('FeaturesScene');
    }

    create(): void {
        const { width, height } = this.scale;
        const cx = width * 0.5;

        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 0, 0, 0);
        AuroraSliderBridge.wire(this, 'restart');
        this.parallax = new ParallaxManager(this);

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
        const tagline = this.add.text(cx, height * 0.88, 'All three SDKs. One unified system. Zero cloud costs.', {
            fontFamily: FONTS.BODY,
            fontSize: '14px',
            color: aurora.getTextSecondary(),
            align: 'center',
        }).setOrigin(0.5).setAlpha(0);

        // ── Animations ─────────────────────────────────────────
        this.tweens.add({ targets: label, alpha: 0.7, duration: MOTION.DURATION.REVEAL, delay: 200 });
        this.tweens.add({ targets: heading, alpha: 1, duration: MOTION.DURATION.REVEAL, delay: 400 });
        this.tweens.add({ targets: orchLabel, alpha: 0.5, duration: MOTION.DURATION.SLOW, delay: 1200 });
        this.tweens.add({ targets: tagline, alpha: 0.7, duration: MOTION.DURATION.SLOW, delay: 1600 });
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;
        this.parallax.update();
    }
}
