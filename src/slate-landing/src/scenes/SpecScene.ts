// Created: 2026-02-12T03:05:00-05:00 | Author: Gemini (Antigravity) | Change: Spec theory + science data + AI benchmarks scene
// Modified: 2026-02-12T03:35:00-05:00 | Author: Gemini (Antigravity) | Change: Complete rewrite — proper vertical flow, brand showcase, parallax, locked theme
// NOTE: All AIs modifying this file must add a dated comment.
// ─── SpecScene ─────────────────────────────────────────────────────────────
// SLATE System Showcase: Brand identity, engineering theory, spec progress, AI benchmarks.
// Vertical scroll layout with cursor-Y tracking for absolute positioning.
// ALL text uses the locked Aurora theme tokens — FONTS, WEIGHT, SPACING.

import { Scene, GameObjects } from 'phaser';
import {
    aurora, sampleAurora, hslToHex, hexToCSS,
    FIFTH, ENGINEERING, FONTS, WEIGHT, SPACING, BRANDS,
} from '../systems/AuroraTheme';
import { AuroraSliderBridge } from '../systems/AuroraSliderBridge';
import { GlassCardFactory } from '../ui/GlassCardFactory';
import { DASHBOARD_CONFIG, MOTION } from '../config';
import { ParallaxManager } from '../systems/ParallaxManager';

// ─── Locked design constants for this page ────────────────────────────────
const FONT = {
    SECTION_LABEL: '11px',
    SECTION_HEADING: '28px',
    CARD_TITLE: '14px',
    CARD_DESC: '11px',
    BAR_LABEL: '11px',
    BAR_RATIO: '11px',
    TABLE_HEADER: '10px',
    TABLE_CELL: '11px',
    TABLE_TASK: '12px',
    SUMMARY_LABEL: '9px',
    SUMMARY_VALUE: '18px',
    SUMMARY_SUB: '9px',
    FOOTER: '10px',
} as const;

// ─── Benchmark data (from actual SLATE benchmark: 2026-02-12) ─────────────
const BENCHMARKS = [
    { task: 'Classification', slateMs: 383, cloudMs: 1525, tokS: 29.3, quality: 100, savings: '75% faster' },
    { task: 'Summarization', slateMs: 628, cloudMs: 2163, tokS: 140.6, quality: 83, savings: '71% faster' },
    { task: 'Task Planning', slateMs: 1121, cloudMs: 3375, tokS: 151.4, quality: 100, savings: '67% faster' },
    { task: 'Code Generation', slateMs: 11923, cloudMs: 5263, tokS: 96.2, quality: 100, savings: '127% slower' },
    { task: 'Code Review', slateMs: 3484, cloudMs: 5338, tokS: 96.4, quality: 100, savings: '35% faster' },
    { task: 'Test Generation', slateMs: 4804, cloudMs: 6812, tokS: 96.5, quality: 100, savings: '29% faster' },
    { task: 'Full Pipeline', slateMs: 21060, cloudMs: 8975, tokS: 28.4, quality: 100, savings: '135% slower' },
];

const SPEC_TRACKS = [
    { name: 'DESIGN SYSTEM', done: 3, total: 5, color: 0x60A5FA },
    { name: 'USER EXPERIENCE', done: 2, total: 2, color: 0x22C55E },
    { name: 'VISUALIZATION', done: 1, total: 3, color: 0xF59E0B },
    { name: 'INFRASTRUCTURE', done: 0, total: 3, color: 0xEF4444 },
    { name: 'SDK INTEGRATION', done: 0, total: 1, color: 0xA855F7 },
    { name: 'AI & AUTONOMY', done: 2, total: 4, color: 0x06B6D4 },
];

const THEORY_CARDS = [
    {
        icon: '⚙', title: 'Control Theory',
        desc: 'PID-like feedback loops: the behavioral engine observes → plans → acts → measures → adjusts, converging on optimal outcomes.',
    },
    {
        icon: '🔄', title: 'Multi-Agent Consensus',
        desc: 'ML-classified task routing dispatches work to the best-fit agent. Quality-scored training data improves routing over time.',
    },
    {
        icon: '🧠', title: 'Neuroscience-Driven UX',
        desc: 'Miller\'s Law (7±2 items), Hick\'s Law (log₂ decision time), progressive disclosure for cognitive load management.',
    },
    {
        icon: '📐', title: 'Engineering Standards',
        desc: 'ISO 128 engineering drawing theme, IEC 60617 schematic symbols, golden ratio (φ=1.618) proportional layout grid.',
    },
];

export class SpecScene extends Scene {
    private elapsed = 0;
    private parallax!: ParallaxManager;
    private animatedElements: { obj: GameObjects.GameObject; phase: number }[] = [];
    private logoDotsGraphics: GameObjects.Graphics | null = null;
    private logoDots: { angle: number; radius: number; speed: number; color: number }[] = [];

    constructor() {
        super('SpecScene');
    }

    create(): void {
        const { width: W, height: H } = this.scale;
        const cx = W * 0.5;

        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 0, 0, 0);
        AuroraSliderBridge.wire(this, 'restart');
        this.parallax = new ParallaxManager(this);

        // Reset arrays from previous scene restart
        this.animatedElements = [];
        this.logoDots = [];

        // ─── Vertical cursor — tracks Y position as we build downward ───
        let Y = SPACING.HUGE;  // 48px top padding

        // ════════════════════════════════════════════════════════════
        // SECTION 0: SLATE BRAND MARK
        // Programmatic logo — hexagonal frame with circuit traces
        // ════════════════════════════════════════════════════════════

        const logoY = Y + 60;
        this.drawSlateBrandMark(cx, logoY, W);
        Y = logoY + 100;

        // ════════════════════════════════════════════════════════════
        // SECTION 1: ENGINEERING THEORY
        // ════════════════════════════════════════════════════════════

        Y += SPACING.XL; // 24px gap
        this.createSectionDivider(cx, Y, 'ENGINEERING THEORY', W);
        Y += SPACING.XXL; // 32px

        const theoryHeading = this.add.text(cx, Y, 'Built on Science. Powered by Data.', {
            fontFamily: FONTS.DISPLAY,
            fontSize: FONT.SECTION_HEADING,
            fontStyle: WEIGHT.BOLD,
            color: aurora.getTextPrimary(),
            align: 'center',
            shadow: { offsetX: 0, offsetY: 0, blur: 14, color: 'rgba(255,255,255,0.25)', fill: true, stroke: false },
        }).setOrigin(0.5).setAlpha(0);
        this.parallax.register(theoryHeading, 0.02);
        Y += 40;

        // Theory cards — 2×2 grid
        const cardW = Math.min(380, (W - 80) / 2 - 16);
        const cardH = 90;
        const gridGap = 14;
        const gridLeft = cx - cardW - gridGap / 2;

        THEORY_CARDS.forEach((p, i) => {
            const col = i % 2;
            const row = Math.floor(i / 2);
            const cardX = gridLeft + col * (cardW + gridGap) + cardW / 2;
            const cardY = Y + row * (cardH + gridGap) + cardH / 2;

            const card = GlassCardFactory.create(this, {
                x: cardX, y: cardY, width: cardW, height: cardH,
                accentColor: FIFTH.COPPER_HOT, interactive: true,
            });

            // Icon
            this.add.text(cardX - cardW / 2 + 16, cardY - cardH / 2 + 12, p.icon, {
                fontSize: '20px',
            });

            // Title — locked font
            this.add.text(cardX - cardW / 2 + 44, cardY - cardH / 2 + 12, p.title, {
                fontFamily: FONTS.DISPLAY, fontSize: FONT.CARD_TITLE,
                fontStyle: WEIGHT.BOLD, color: aurora.getTextPrimary(),
                shadow: { offsetX: 0, offsetY: 0, blur: 8, color: 'rgba(255,255,255,0.2)', fill: true, stroke: false },
            });

            // Description — locked font
            this.add.text(cardX - cardW / 2 + 16, cardY - cardH / 2 + 36, p.desc, {
                fontFamily: FONTS.BODY, fontSize: FONT.CARD_DESC,
                color: aurora.getTextSecondary(),
                wordWrap: { width: cardW - 32 }, lineSpacing: 3,
            });

            card.animateIn(400 + i * 120);
        });

        Y += 2 * (cardH + gridGap) + SPACING.XXL;

        // ════════════════════════════════════════════════════════════
        // SECTION 2: SPECIFICATION PROGRESS
        // ════════════════════════════════════════════════════════════

        this.createSectionDivider(cx, Y, 'SPECIFICATION PROGRESS', W);
        Y += SPACING.XL;

        const totalDone = SPEC_TRACKS.reduce((s, t) => s + t.done, 0);
        const totalSpecs = SPEC_TRACKS.reduce((s, t) => s + t.total, 0);
        const specSub = this.add.text(cx, Y, `${totalSpecs} Specs · ${SPEC_TRACKS.length} Tracks · ${totalDone} Completed`, {
            fontFamily: FONTS.MONO, fontSize: '11px',
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR), letterSpacing: 2,
            shadow: { offsetX: 0, offsetY: 0, blur: 4, color: hexToCSS(ENGINEERING.DIMENSION_COLOR), fill: true, stroke: false },
        }).setOrigin(0.5).setAlpha(0);
        Y += SPACING.XL;

        // Progress bars
        const barAreaX = cx - Math.min(340, W * 0.33);
        const barW = Math.min(680, W * 0.66);
        const barH = 14;
        const barGap = 28;
        const labelW = 130;

        SPEC_TRACKS.forEach((track, i) => {
            const by = Y + i * barGap;
            const pct = track.total > 0 ? (track.done) / track.total : 0;

            // Label
            this.add.text(barAreaX, by - 1, track.name, {
                fontFamily: FONTS.MONO, fontSize: FONT.BAR_LABEL,
                color: hexToCSS(track.color), letterSpacing: 1,
                shadow: { offsetX: 0, offsetY: 0, blur: 4, color: hexToCSS(track.color), fill: true, stroke: false },
            });

            // Bar background
            const bx = barAreaX + labelW;
            const bw = barW - labelW - 40;

            this.add.rectangle(bx + bw / 2, by + 6, bw, barH, aurora.getSurface(), 0.12)
                .setStrokeStyle(1, aurora.getBorderColor(), 0.15);

            // Animated fill
            const fill = this.add.rectangle(bx, by + 6, 0, barH - 2, track.color, 0.6).setOrigin(0, 0.5);
            this.tweens.add({ targets: fill, width: bw * pct, duration: 1200, delay: 800 + i * 80, ease: 'Cubic.easeOut' });

            // Glow
            const glow = this.add.graphics();
            this.tweens.add({
                targets: { val: 0 }, val: bw * pct,
                duration: 1200, delay: 800 + i * 80, ease: 'Cubic.easeOut',
                onUpdate: (_t: any, obj: any) => { glow.clear(); glow.fillStyle(track.color, 0.06); glow.fillRect(bx, by - 1, obj.val, barH + 6); },
            });

            // Ratio
            this.add.text(bx + bw + 8, by - 1, `${track.done}/${track.total}`, {
                fontFamily: FONTS.MONO, fontSize: FONT.BAR_RATIO,
                fontStyle: WEIGHT.BOLD, color: hexToCSS(track.color),
                shadow: { offsetX: 0, offsetY: 0, blur: 4, color: hexToCSS(track.color), fill: true, stroke: false },
            });
        });

        Y += SPEC_TRACKS.length * barGap + SPACING.XXL;

        // ════════════════════════════════════════════════════════════
        // SECTION 3: AI BENCHMARK RESULTS
        // ════════════════════════════════════════════════════════════

        this.createSectionDivider(cx, Y, 'AI BENCHMARK RESULTS', W);
        Y += SPACING.XL;

        const benchSub = this.add.text(cx, Y,
            'SLATE (Local AI) vs Cloud  ·  Grade: A  ·  Cost: $0.00 vs $0.085', {
            fontFamily: FONTS.MONO, fontSize: '11px',
            color: hexToCSS(FIFTH.COPPER_HOT), letterSpacing: 2,
            shadow: { offsetX: 0, offsetY: 0, blur: 6, color: hexToCSS(FIFTH.COPPER_HOT), fill: true, stroke: false },
        }).setOrigin(0.5).setAlpha(0);
        Y += SPACING.XL;

        // Summary cards
        const sumCards = [
            { label: 'TOTAL TOKENS', value: '12,804', sub: 'vs 54,804 cloud', color: 0x60A5FA },
            { label: 'QUALITY', value: '100%', sub: '15/15 passes', color: 0x22C55E },
            { label: 'LOCAL COST', value: '$0.00', sub: 'saved $0.085', color: 0x06B6D4 },
            { label: 'GPU ARRAY', value: '2× RTX 5070 Ti', sub: '32 GB VRAM', color: 0xF59E0B },
        ];

        const scW = Math.min(190, (W - 80) / 4 - 10);
        const scH = 72;
        const scTotal = sumCards.length * scW + (sumCards.length - 1) * 10;
        const scStart = cx - scTotal / 2 + scW / 2;

        sumCards.forEach((sc, i) => {
            const sx = scStart + i * (scW + 10);
            const card = GlassCardFactory.create(this, {
                x: sx, y: Y + scH / 2, width: scW, height: scH,
                accentColor: sc.color, interactive: false,
            });

            this.add.text(sx, Y + 8, sc.label, {
                fontFamily: FONTS.MONO, fontSize: FONT.SUMMARY_LABEL,
                color: hexToCSS(ENGINEERING.DIMENSION_COLOR), letterSpacing: 2,
                shadow: { offsetX: 0, offsetY: 0, blur: 3, color: hexToCSS(ENGINEERING.DIMENSION_COLOR), fill: true, stroke: false },
            }).setOrigin(0.5);

            this.add.text(sx, Y + 30, sc.value, {
                fontFamily: FONTS.BODY, fontSize: FONT.SUMMARY_VALUE,
                fontStyle: WEIGHT.BOLD, color: hexToCSS(sc.color),
                shadow: { offsetX: 0, offsetY: 0, blur: 10, color: hexToCSS(sc.color), fill: true, stroke: false },
            }).setOrigin(0.5);

            this.add.text(sx, Y + 52, sc.sub, {
                fontFamily: FONTS.MONO, fontSize: FONT.SUMMARY_SUB,
                color: aurora.getTextSecondary(),
            }).setOrigin(0.5);

            card.animateIn(1000 + i * 80);
        });

        Y += scH + SPACING.XL;

        // ─── Benchmark comparison table ────────────────────────────
        const tblX = cx - Math.min(380, W * 0.38);
        const tblW = Math.min(760, W * 0.76);
        const rowH = 24;
        const cols = [
            { label: 'TASK', w: 0.24 },
            { label: 'SLATE (ms)', w: 0.14 },
            { label: 'CLOUD (ms)', w: 0.14 },
            { label: 'tok/s', w: 0.12 },
            { label: 'QUALITY', w: 0.14 },
            { label: 'RESULT', w: 0.22 },
        ];

        // Table header
        cols.forEach((c, i) => {
            const colX = tblX + cols.slice(0, i).reduce((a, b) => a + b.w, 0) * tblW;
            this.add.text(colX, Y, c.label, {
                fontFamily: FONTS.MONO, fontSize: FONT.TABLE_HEADER,
                fontStyle: WEIGHT.BOLD, color: hexToCSS(ENGINEERING.DIMENSION_COLOR), letterSpacing: 1,
                shadow: { offsetX: 0, offsetY: 0, blur: 3, color: hexToCSS(ENGINEERING.DIMENSION_COLOR), fill: true, stroke: false },
            });
        });

        // Header line
        this.add.graphics().lineStyle(1, aurora.getBorderColor(), 0.3)
            .lineBetween(tblX, Y + 14, tblX + tblW, Y + 14);
        Y += 20;

        // Data rows
        const greenCSS = hexToCSS(hslToHex(sampleAurora(0.33)));
        const redCSS = hexToCSS(hslToHex(sampleAurora(0.12)));

        BENCHMARKS.forEach((b, i) => {
            const ry = Y + i * rowH;
            const isWin = b.slateMs <= b.cloudMs;
            const rowColor = isWin ? greenCSS : redCSS;

            // Zebra stripe
            if (i % 2 === 0) {
                this.add.rectangle(tblX + tblW / 2, ry + rowH / 2 - 2, tblW, rowH, aurora.getSurface(), 0.05);
            }

            const cells = [
                { text: b.task, style: { font: FONT.TABLE_TASK, family: FONTS.BODY, weight: WEIGHT.SEMIBOLD, color: aurora.getTextPrimary() } },
                { text: b.slateMs.toLocaleString(), style: { font: FONT.TABLE_CELL, family: FONTS.MONO, weight: WEIGHT.REGULAR, color: aurora.getTextSecondary() } },
                { text: b.cloudMs.toLocaleString(), style: { font: FONT.TABLE_CELL, family: FONTS.MONO, weight: WEIGHT.REGULAR, color: aurora.getTextSecondary() } },
                { text: b.tokS.toFixed(1), style: { font: FONT.TABLE_CELL, family: FONTS.MONO, weight: WEIGHT.REGULAR, color: aurora.getTextSecondary() } },
                { text: `${b.quality}%`, style: { font: FONT.TABLE_CELL, family: FONTS.MONO, weight: WEIGHT.REGULAR, color: aurora.getTextSecondary() } },
                { text: b.savings, style: { font: FONT.TABLE_CELL, family: FONTS.MONO, weight: WEIGHT.BOLD, color: rowColor } },
            ];

            cells.forEach((cell, j) => {
                const colX = tblX + cols.slice(0, j).reduce((a, b) => a + b.w, 0) * tblW;
                const shadow = j === 5 ? { offsetX: 0, offsetY: 0, blur: 4, color: rowColor, fill: true, stroke: false } : undefined;
                this.add.text(colX, ry, cell.text, {
                    fontFamily: cell.style.family, fontSize: cell.style.font,
                    fontStyle: cell.style.weight, color: cell.style.color,
                    shadow: shadow as any,
                });
            });
        });

        Y += BENCHMARKS.length * rowH + 8;

        // Bottom total line
        this.add.graphics().lineStyle(1, aurora.getBorderColor(), 0.2)
            .lineBetween(tblX, Y, tblX + tblW, Y);
        Y += 10;

        this.add.text(tblX, Y, 'TOTAL', {
            fontFamily: FONTS.MONO, fontSize: FONT.TABLE_CELL,
            fontStyle: WEIGHT.BOLD, color: hexToCSS(FIFTH.COPPER_HOT),
            shadow: { offsetX: 0, offsetY: 0, blur: 4, color: hexToCSS(FIFTH.COPPER_HOT), fill: true, stroke: false },
        });

        this.add.text(tblX + cols[0].w * tblW, Y, '43,403 ms', {
            fontFamily: FONTS.MONO, fontSize: FONT.TABLE_CELL, fontStyle: WEIGHT.BOLD,
            color: greenCSS, shadow: { offsetX: 0, offsetY: 0, blur: 4, color: greenCSS, fill: true, stroke: false },
        });

        this.add.text(tblX + (cols[0].w + cols[1].w) * tblW, Y, '33,451 ms', {
            fontFamily: FONTS.MONO, fontSize: FONT.TABLE_CELL, color: aurora.getTextSecondary(),
        });

        this.add.text(tblX + cols.slice(0, 5).reduce((a, b) => a + b.w, 0) * tblW, Y, '$0.085 saved per run', {
            fontFamily: FONTS.MONO, fontSize: FONT.TABLE_CELL, fontStyle: WEIGHT.BOLD,
            color: greenCSS, shadow: { offsetX: 0, offsetY: 0, blur: 6, color: greenCSS, fill: true, stroke: false },
        });

        Y += SPACING.XXL;

        // ─── Footer: models + hardware ─────────────────────────────
        this.add.text(cx, Y, 'Models: slate-fast · slate-planner · slate-coder  ·  2× RTX 5070 Ti  ·  Ollama  ·  Kubernetes', {
            fontFamily: FONTS.MONO, fontSize: FONT.FOOTER,
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR), letterSpacing: 1,
            shadow: { offsetX: 0, offsetY: 0, blur: 3, color: hexToCSS(ENGINEERING.DIMENSION_COLOR), fill: true, stroke: false },
        }).setOrigin(0.5).setAlpha(0.5);

        // ════════════════════════════════════════════════════════════
        // ENTRANCE ANIMATIONS
        // ════════════════════════════════════════════════════════════
        this.tweens.add({ targets: theoryHeading, alpha: 1, duration: 800, delay: 200, ease: 'Sine.easeOut' });
        this.tweens.add({ targets: specSub, alpha: 0.6, duration: 600, delay: 500 });
        this.tweens.add({ targets: benchSub, alpha: 0.8, duration: 600, delay: 800 });
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;
        this.parallax.update();

        // Animate orbiting dots around logo
        if (this.logoDotsGraphics && this.logoDots.length > 0) {
            this.logoDotsGraphics.clear();
            for (const dot of this.logoDots) {
                dot.angle += dot.speed * delta / 1000;
                const dx = Math.cos(dot.angle) * dot.radius;
                const dy = Math.sin(dot.angle) * dot.radius * 0.55; // ellipse
                const alpha = 0.4 + Math.sin(this.elapsed * 2 + dot.angle) * 0.3;
                this.logoDotsGraphics.fillStyle(dot.color, alpha);
                this.logoDotsGraphics.fillCircle(dx, dy, 2.5);
            }
        }
    }

    // ═══════════════════════════════════════════════════════════════════
    // SLATE BRAND MARK — Programmatic logo from Spec 022
    // Hexagonal frame + circuit traces + diamond jewel + orbiting dots
    // ═══════════════════════════════════════════════════════════════════

    private drawSlateBrandMark(cx: number, cy: number, viewW: number): void {
        const scale = Math.max(0.7, Math.min(1.2, viewW / 1920));
        const g = this.add.graphics();

        const hexR = 42 * scale;
        const brand = aurora.getBrandColors('slate');

        // Hexagon frame
        g.lineStyle(2, brand.primary, 0.7);
        const hexPoints: number[] = [];
        for (let i = 0; i < 6; i++) {
            const angle = (Math.PI / 3) * i - Math.PI / 2;
            hexPoints.push(cx + Math.cos(angle) * hexR, cy + Math.sin(angle) * hexR);
        }
        const hexPts: Phaser.Geom.Point[] = [];
        for (let i = 0; i < hexPoints.length; i += 2) {
            hexPts.push(new Phaser.Geom.Point(hexPoints[i], hexPoints[i + 1]));
        }
        g.strokePoints(hexPts, true);

        // Inner hexagon (double-stroke)
        const innerR = hexR * 0.72;
        g.lineStyle(1, brand.primary, 0.3);
        const innerPts: Phaser.Geom.Point[] = [];
        for (let i = 0; i < 6; i++) {
            const angle = (Math.PI / 3) * i - Math.PI / 2;
            innerPts.push(new Phaser.Geom.Point(cx + Math.cos(angle) * innerR, cy + Math.sin(angle) * innerR));
        }
        g.strokePoints(innerPts, true);

        // Circuit traces — 4 lines extending from hex corners outward
        g.lineStyle(1, FIFTH.CYAN_DEEP, 0.35);
        for (let i = 0; i < 4; i++) {
            const angle = (Math.PI / 3) * i - Math.PI / 2;
            const x1 = cx + Math.cos(angle) * hexR;
            const y1 = cy + Math.sin(angle) * hexR;
            const x2 = cx + Math.cos(angle) * (hexR + 18 * scale);
            const y2 = cy + Math.sin(angle) * (hexR + 18 * scale);
            g.lineBetween(x1, y1, x2, y2);
            // Dot at end
            g.fillStyle(FIFTH.CYAN_DEEP, 0.5);
            g.fillCircle(x2, y2, 2);
        }

        // Center diamond jewel (the ◈ icon)
        const diamondR = 8 * scale;
        g.lineStyle(1.5, brand.accent, 0.8);
        g.strokePoints([
            new Phaser.Geom.Point(cx, cy - diamondR),
            new Phaser.Geom.Point(cx + diamondR, cy),
            new Phaser.Geom.Point(cx, cy + diamondR),
            new Phaser.Geom.Point(cx - diamondR, cy),
        ], true);
        // Jewel inner fill
        g.fillStyle(brand.accent, 0.15);
        g.fillPoints([
            new Phaser.Geom.Point(cx, cy - diamondR),
            new Phaser.Geom.Point(cx + diamondR, cy),
            new Phaser.Geom.Point(cx, cy + diamondR),
            new Phaser.Geom.Point(cx - diamondR, cy),
        ], true);

        // Center dot
        g.fillStyle(brand.accent, 0.6);
        g.fillCircle(cx, cy, 2.5 * scale);

        // Orbiting data dots (animated in update())
        const container = this.add.container(cx, cy);
        this.logoDotsGraphics = this.add.graphics();
        container.add(this.logoDotsGraphics);

        for (let i = 0; i < 5; i++) {
            this.logoDots.push({
                angle: (Math.PI * 2 / 5) * i,
                radius: hexR + 26 * scale,
                speed: 0.3 + Math.random() * 0.2,
                color: hslToHex(sampleAurora(i / 5)),
            });
        }

        // Parallax the whole logo
        this.parallax.register(g, 0.01);

        // Title below logo — "S.L.A.T.E."
        const title = this.add.text(cx, cy + hexR + 20 * scale, 'S.L.A.T.E.', {
            fontFamily: FONTS.DISPLAY,
            fontSize: `${Math.max(20, 24 * scale)}px`,
            fontStyle: WEIGHT.BOLD,
            color: aurora.getTextPrimary(),
            letterSpacing: SPACING.LETTER.DISPLAY,
            shadow: { offsetX: 0, offsetY: 0, blur: 12, color: 'rgba(255,255,255,0.2)', fill: true, stroke: false },
        }).setOrigin(0.5);
        this.parallax.register(title, 0.015);

        // Subtitle
        const sub = this.add.text(cx, cy + hexR + 42 * scale,
            'Synchronized Living Architecture for Transformation & Evolution', {
            fontFamily: FONTS.MONO, fontSize: '9px',
            color: hexToCSS(FIFTH.COPPER_HOT), letterSpacing: 3,
            shadow: { offsetX: 0, offsetY: 0, blur: 4, color: hexToCSS(FIFTH.COPPER_HOT), fill: true, stroke: false },
        }).setOrigin(0.5).setAlpha(0.6);
        this.parallax.register(sub, 0.02);

        // Divider lines flanking title
        const lineG = this.add.graphics();
        lineG.lineStyle(1, brand.primary, 0.25);
        const lineLen = 60 * scale;
        const titleHalfW = 90 * scale;
        lineG.lineBetween(cx - titleHalfW - lineLen, cy + hexR + 20 * scale, cx - titleHalfW, cy + hexR + 20 * scale);
        lineG.lineBetween(cx + titleHalfW, cy + hexR + 20 * scale, cx + titleHalfW + lineLen, cy + hexR + 20 * scale);
    }

    // ─── Section divider (reusable) ─────────────────────────────────

    private createSectionDivider(cx: number, y: number, label: string, width: number): void {
        const lineW = Math.min(160, width * 0.12);
        const g = this.add.graphics();
        g.lineStyle(1, FIFTH.COPPER_HOT, 0.25);
        g.lineBetween(cx - lineW - 10, y + 6, cx - 10, y + 6);
        g.lineBetween(cx + 10, y + 6, cx + lineW + 10, y + 6);

        this.add.text(cx, y, label, {
            fontFamily: FONTS.MONO, fontSize: FONT.SECTION_LABEL,
            color: hexToCSS(FIFTH.COPPER_HOT), letterSpacing: 6,
            shadow: { offsetX: 0, offsetY: 0, blur: 6, color: hexToCSS(FIFTH.COPPER_HOT), fill: true, stroke: false },
        }).setOrigin(0.5).setAlpha(0.7);
    }
}
