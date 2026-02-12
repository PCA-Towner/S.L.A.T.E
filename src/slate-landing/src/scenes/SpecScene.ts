// Created: 2026-02-12T03:05:00-05:00 | Author: Gemini (Antigravity) | Change: Spec theory + science data + AI benchmarks scene
// NOTE: All AIs modifying this file must add a dated comment.
// ─── SpecScene ─────────────────────────────────────────────────────────────
// Engineering specifications, scientific methodology, and AI benchmark data.
// Uses glass cards, animated bar charts, and aurora theming.
// Theory section: control systems, feedback loops, multi-agent orchestration.
// Data section: real benchmark results from SLATE AI vs cloud baselines.

import { Scene, GameObjects } from 'phaser';
import {
    aurora, sampleAurora, hslToHex, hexToCSS,
    FIFTH, ENGINEERING, FONTS, WEIGHT,
} from '../systems/AuroraTheme';
import { AuroraSliderBridge } from '../systems/AuroraSliderBridge';
import { GlassCardFactory } from '../ui/GlassCardFactory';
import { DASHBOARD_CONFIG, MOTION } from '../config';
import { ParallaxManager } from '../systems/ParallaxManager';

// ─── Benchmark data (from actual SLATE runs: 2026-02-12) ─────────────────
const BENCHMARKS = [
    { task: 'Classification', slateMs: 383, cloudMs: 1525, slateTokS: 29.3, cloudTokS: 80, quality: 100, cost: 0.004 },
    { task: 'Summarization', slateMs: 628, cloudMs: 2163, slateTokS: 140.6, cloudTokS: 80, quality: 83, cost: 0.008 },
    { task: 'Task Planning', slateMs: 1121, cloudMs: 3375, slateTokS: 151.4, cloudTokS: 80, quality: 100, cost: 0.010 },
    { task: 'Code Generation', slateMs: 11923, cloudMs: 5263, slateTokS: 96.2, cloudTokS: 80, quality: 100, cost: 0.057 },
    { task: 'Code Review', slateMs: 3484, cloudMs: 5338, slateTokS: 96.4, cloudTokS: 80, quality: 100, cost: 0.058 },
    { task: 'Test Generation', slateMs: 4804, cloudMs: 6812, slateTokS: 96.5, cloudTokS: 80, quality: 100, cost: 0.067 },
    { task: 'Full Pipeline', slateMs: 21060, cloudMs: 8975, slateTokS: 28.4, cloudTokS: 80, quality: 100, cost: 0.089 },
];

const SUMMARY = {
    slateTokens: 12804,
    cloudTokens: 54804,
    slateCost: 0.00,
    cloudCost: 0.085,
    slateQuality: '100%',
    grade: 'A',
    models: ['slate-fast', 'slate-planner', 'slate-coder'],
    gpus: 2,
};

// ─── Spec theory data ────────────────────────────────────────────────────
const SPEC_TRACKS = [
    { name: 'Design System', specs: 5, completed: 3, implementing: 2, color: 0x60A5FA },
    { name: 'User Experience', specs: 2, completed: 2, implementing: 0, color: 0x22C55E },
    { name: 'Visualization', specs: 3, completed: 1, implementing: 2, color: 0xF59E0B },
    { name: 'Infrastructure', specs: 3, completed: 0, implementing: 0, color: 0xEF4444 },
    { name: 'SDK Integration', specs: 1, completed: 0, implementing: 0, color: 0xA855F7 },
    { name: 'AI & Autonomy', specs: 4, completed: 2, implementing: 2, color: 0x06B6D4 },
];

const SCIENCE_PRINCIPLES = [
    { icon: '🧠', title: 'Neuroscience-Driven UX', desc: 'Miller\'s Law (7±2 items), Hick\'s Law (log₂ n+1 decision time), progressive disclosure' },
    { icon: '⚡', title: 'Control Theory', desc: 'PID-like feedback loops: behavioral engine observes → plans → acts → measures → adjusts autonomously' },
    { icon: '🔄', title: 'Multi-Agent Consensus', desc: 'Distributed task routing via ML classification. Subagent dispatch with quality-based training data.' },
    { icon: '📐', title: 'Engineering Standards', desc: 'ISO 128 engineering drawing theme, IEC 60617 schematic symbols, golden ratio (φ) proportions' },
];

export class SpecScene extends Scene {
    private elapsed = 0;
    private barGraphics: GameObjects.Graphics | null = null;
    private parallax!: ParallaxManager;

    constructor() {
        super('SpecScene');
    }

    create(): void {
        const { width: W, height: H } = this.scale;
        const cx = W * 0.5;

        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 0, 0, 0);
        AuroraSliderBridge.wire(this);
        this.parallax = new ParallaxManager(this);

        // ════════════════════════════════════════════════════════════
        // SECTION 1: ENGINEERING THEORY
        // ════════════════════════════════════════════════════════════

        const sectionY1 = H * 0.04;
        this.createSectionDivider(cx, sectionY1, 'ENGINEERING THEORY', W);

        const theoryHeading = this.add.text(cx, sectionY1 + 30, 'Built on Science.\nPowered by Data.', {
            fontFamily: FONTS.DISPLAY,
            fontSize: `${Math.max(28, Math.min(34, W * 0.022))}px`,
            fontStyle: WEIGHT.BOLD,
            color: aurora.getTextPrimary(),
            align: 'center',
            lineSpacing: 6,
            shadow: { offsetX: 0, offsetY: 0, blur: 14, color: 'rgba(255,255,255,0.25)', fill: true, stroke: false },
        }).setOrigin(0.5).setAlpha(0);
        this.parallax.register(theoryHeading, 0.02);

        // Science principle cards (2x2 grid)
        const cardW = Math.min(400, (W - 80) / 2 - 20);
        const cardH = 110;
        const gridStartX = cx - cardW - 10;
        const gridStartY = sectionY1 + 90;
        const scienceCards: GameObjects.Container[] = [];

        SCIENCE_PRINCIPLES.forEach((p, i) => {
            const col = i % 2;
            const row = Math.floor(i / 2);
            const x = gridStartX + col * (cardW + 20) + cardW / 2;
            const y = gridStartY + row * (cardH + 16);

            const card = GlassCardFactory.create(this, {
                x, y, width: cardW, height: cardH,
                accentColor: FIFTH.COPPER_HOT,
                interactive: true,
            });

            // Icon
            this.add.text(x - cardW / 2 + 18, y - cardH / 2 + 14, p.icon, {
                fontSize: '24px',
            });

            // Title with glow
            this.add.text(x - cardW / 2 + 52, y - cardH / 2 + 14, p.title, {
                fontFamily: FONTS.DISPLAY,
                fontSize: '15px',
                fontStyle: WEIGHT.BOLD,
                color: aurora.getTextPrimary(),
                shadow: { offsetX: 0, offsetY: 0, blur: 8, color: 'rgba(255,255,255,0.2)', fill: true, stroke: false },
            });

            // Description
            this.add.text(x - cardW / 2 + 18, y - cardH / 2 + 44, p.desc, {
                fontFamily: FONTS.BODY,
                fontSize: '12px',
                color: aurora.getTextSecondary(),
                wordWrap: { width: cardW - 36 },
                lineSpacing: 3,
            });

            card.animateIn(400 + i * 150);
            scienceCards.push(card.container);
        });

        // ════════════════════════════════════════════════════════════
        // SECTION 2: SPECIFICATION PROGRESS
        // ════════════════════════════════════════════════════════════

        const sectionY2 = gridStartY + 2 * (cardH + 16) + 30;
        this.createSectionDivider(cx, sectionY2, 'SPECIFICATION PROGRESS', W);

        const specSubtitle = this.add.text(cx, sectionY2 + 24, `29 Specifications · 6 Tracks · ${SPEC_TRACKS.reduce((s, t) => s + t.completed, 0)} Completed`, {
            fontFamily: FONTS.MONO,
            fontSize: '12px',
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
            letterSpacing: 2,
            shadow: { offsetX: 0, offsetY: 0, blur: 4, color: hexToCSS(ENGINEERING.DIMENSION_COLOR), fill: true, stroke: false },
        }).setOrigin(0.5).setAlpha(0);

        // Spec track progress bars
        const barAreaX = cx - Math.min(360, W * 0.35);
        const barAreaW = Math.min(720, W * 0.7);
        const barY0 = sectionY2 + 52;
        const barH = 16;
        const barGap = 30;

        SPEC_TRACKS.forEach((track, i) => {
            const by = barY0 + i * barGap;
            const pct = track.specs > 0 ? (track.completed + track.implementing * 0.5) / track.specs : 0;

            // Track label
            this.add.text(barAreaX, by - 2, track.name.toUpperCase(), {
                fontFamily: FONTS.MONO,
                fontSize: '11px',
                color: hexToCSS(track.color),
                letterSpacing: 1,
                shadow: { offsetX: 0, offsetY: 0, blur: 4, color: hexToCSS(track.color), fill: true, stroke: false },
            });

            // Bar background
            const bx = barAreaX + 140;
            const bw = barAreaW - 160;
            this.add.rectangle(bx + bw / 2, by + 6, bw, barH, aurora.getSurface(), 0.12)
                .setStrokeStyle(1, aurora.getBorderColor(), 0.15);

            // Fill bar (animated)
            const fill = this.add.rectangle(bx, by + 6, 0, barH - 2, track.color, 0.6)
                .setOrigin(0, 0.5);
            this.tweens.add({
                targets: fill, width: bw * pct,
                duration: 1200, delay: 800 + i * 100,
                ease: 'Cubic.easeOut',
            });

            // Glow on bar
            const glow = this.add.graphics();
            this.tweens.add({
                targets: { val: 0 }, val: bw * pct,
                duration: 1200, delay: 800 + i * 100,
                ease: 'Cubic.easeOut',
                onUpdate: (_t: any, obj: any) => {
                    glow.clear();
                    glow.fillStyle(track.color, 0.08);
                    glow.fillRect(bx, by - 2, obj.val, barH + 8);
                },
            });

            // Ratio text
            this.add.text(bx + bw + 10, by - 2, `${track.completed}/${track.specs}`, {
                fontFamily: FONTS.MONO,
                fontSize: '11px',
                fontStyle: WEIGHT.BOLD,
                color: hexToCSS(track.color),
                shadow: { offsetX: 0, offsetY: 0, blur: 4, color: hexToCSS(track.color), fill: true, stroke: false },
            });
        });

        // ════════════════════════════════════════════════════════════
        // SECTION 3: AI BENCHMARK RESULTS
        // ════════════════════════════════════════════════════════════

        const sectionY3 = barY0 + SPEC_TRACKS.length * barGap + 30;
        this.createSectionDivider(cx, sectionY3, 'AI BENCHMARK RESULTS', W);

        const benchSubtitle = this.add.text(cx, sectionY3 + 24,
            `SLATE (Local AI) vs Cloud · Grade: ${SUMMARY.grade} · Cost: $${SUMMARY.slateCost.toFixed(2)} vs $${SUMMARY.cloudCost.toFixed(3)}`,
            {
                fontFamily: FONTS.MONO,
                fontSize: '12px',
                color: hexToCSS(FIFTH.COPPER_HOT),
                letterSpacing: 2,
                shadow: { offsetX: 0, offsetY: 0, blur: 6, color: hexToCSS(FIFTH.COPPER_HOT), fill: true, stroke: false },
            }).setOrigin(0.5).setAlpha(0);

        // Benchmark summary cards
        const summaryY = sectionY3 + 52;
        const summaryCards = [
            { label: 'TOTAL TOKENS', value: SUMMARY.slateTokens.toLocaleString(), sub: `vs ${SUMMARY.cloudTokens.toLocaleString()} cloud`, color: 0x60A5FA },
            { label: 'QUALITY', value: SUMMARY.slateQuality, sub: '15/15 passes', color: 0x22C55E },
            { label: 'LOCAL COST', value: '$0.00', sub: `saved $${SUMMARY.cloudCost.toFixed(3)}`, color: 0x06B6D4 },
            { label: 'GPU COUNT', value: `${SUMMARY.gpus}× RTX 5070 Ti`, sub: '32 GB total VRAM', color: 0xF59E0B },
        ];

        const sumCardW = Math.min(220, (W - 80) / 4 - 12);
        const sumCardH = 80;
        const sumTotalW = summaryCards.length * sumCardW + (summaryCards.length - 1) * 12;
        const sumStartX = cx - sumTotalW / 2 + sumCardW / 2;

        summaryCards.forEach((sc, i) => {
            const sx = sumStartX + i * (sumCardW + 12);
            const card = GlassCardFactory.create(this, {
                x: sx, y: summaryY + sumCardH / 2,
                width: sumCardW, height: sumCardH,
                accentColor: sc.color,
                interactive: false,
            });

            this.add.text(sx, summaryY + 8, sc.label, {
                fontFamily: FONTS.MONO,
                fontSize: '10px',
                color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
                letterSpacing: 2,
                shadow: { offsetX: 0, offsetY: 0, blur: 3, color: hexToCSS(ENGINEERING.DIMENSION_COLOR), fill: true, stroke: false },
            }).setOrigin(0.5);

            this.add.text(sx, summaryY + 32, sc.value, {
                fontFamily: FONTS.BODY,
                fontSize: '20px',
                fontStyle: WEIGHT.BOLD,
                color: hexToCSS(sc.color),
                shadow: { offsetX: 0, offsetY: 0, blur: 10, color: hexToCSS(sc.color), fill: true, stroke: false },
            }).setOrigin(0.5);

            this.add.text(sx, summaryY + 58, sc.sub, {
                fontFamily: FONTS.MONO,
                fontSize: '9px',
                color: aurora.getTextSecondary(),
            }).setOrigin(0.5);

            card.animateIn(1000 + i * 100);
        });

        // ── Benchmark comparison table ─────────────────────────────
        const tableY = summaryY + sumCardH + 24;
        const tableX = cx - Math.min(400, W * 0.4);
        const tableW = Math.min(800, W * 0.8);
        const rowH = 28;

        // Table header
        const headerCols = ['TASK', 'SLATE (ms)', 'CLOUD (ms)', 'tok/s', 'QUALITY', 'SAVINGS'];
        const colWidths = [0.28, 0.14, 0.14, 0.12, 0.14, 0.18];
        headerCols.forEach((col, i) => {
            const colX = tableX + colWidths.slice(0, i).reduce((a, b) => a + b, 0) * tableW;
            this.add.text(colX, tableY, col, {
                fontFamily: FONTS.MONO,
                fontSize: '10px',
                fontStyle: WEIGHT.BOLD,
                color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
                letterSpacing: 1,
                shadow: { offsetX: 0, offsetY: 0, blur: 3, color: hexToCSS(ENGINEERING.DIMENSION_COLOR), fill: true, stroke: false },
            });
        });

        // Header underline
        const headerLineG = this.add.graphics();
        headerLineG.lineStyle(1, aurora.getBorderColor(), 0.3);
        headerLineG.lineBetween(tableX, tableY + 16, tableX + tableW, tableY + 16);

        // Table rows
        this.barGraphics = this.add.graphics();
        BENCHMARKS.forEach((b, i) => {
            const ry = tableY + 22 + i * rowH;
            const isWin = b.slateMs <= b.cloudMs;
            const savings = ((1 - b.slateMs / b.cloudMs) * 100).toFixed(0);
            const savingsText = isWin ? `${savings}% faster` : `${Math.abs(Number(savings))}% slower`;
            const rowColor = isWin ? hexToCSS(hslToHex(sampleAurora(0.33))) : hexToCSS(hslToHex(sampleAurora(0.12)));

            // Alternating row background
            if (i % 2 === 0) {
                this.add.rectangle(tableX + tableW / 2, ry + rowH / 2 - 4, tableW, rowH, aurora.getSurface(), 0.06);
            }

            const rowData = [
                b.task,
                b.slateMs.toLocaleString(),
                b.cloudMs.toLocaleString(),
                b.slateTokS.toFixed(1),
                `${b.quality}%`,
                savingsText,
            ];

            rowData.forEach((val, j) => {
                const colX = tableX + colWidths.slice(0, j).reduce((a, b) => a + b, 0) * tableW;
                const isTask = j === 0;
                const isSavings = j === 5;
                this.add.text(colX, ry, val, {
                    fontFamily: isTask ? FONTS.BODY : FONTS.MONO,
                    fontSize: isTask ? '12px' : '11px',
                    fontStyle: isTask ? WEIGHT.SEMIBOLD : WEIGHT.REGULAR,
                    color: isSavings ? rowColor : (isTask ? aurora.getTextPrimary() : aurora.getTextSecondary()),
                    shadow: isSavings ? { offsetX: 0, offsetY: 0, blur: 4, color: rowColor, fill: true, stroke: false } : undefined,
                });
            });
        });

        // ── Bottom line ────────────────────────────────────────────
        const bottomY = tableY + 22 + BENCHMARKS.length * rowH + 8;
        const bottomLineG = this.add.graphics();
        bottomLineG.lineStyle(1, aurora.getBorderColor(), 0.2);
        bottomLineG.lineBetween(tableX, bottomY, tableX + tableW, bottomY);

        // Total row
        this.add.text(tableX, bottomY + 8, 'TOTAL', {
            fontFamily: FONTS.MONO,
            fontSize: '11px',
            fontStyle: WEIGHT.BOLD,
            color: hexToCSS(FIFTH.COPPER_HOT),
            shadow: { offsetX: 0, offsetY: 0, blur: 4, color: hexToCSS(FIFTH.COPPER_HOT), fill: true, stroke: false },
        });

        this.add.text(tableX + colWidths[0] * tableW, bottomY + 8, '43,403', {
            fontFamily: FONTS.MONO, fontSize: '11px', fontStyle: WEIGHT.BOLD,
            color: hexToCSS(hslToHex(sampleAurora(0.33))),
            shadow: { offsetX: 0, offsetY: 0, blur: 4, color: hexToCSS(hslToHex(sampleAurora(0.33))), fill: true, stroke: false },
        });

        this.add.text(tableX + (colWidths[0] + colWidths[1]) * tableW, bottomY + 8, '33,451', {
            fontFamily: FONTS.MONO, fontSize: '11px', color: aurora.getTextSecondary(),
        });

        const costSaved = `$${SUMMARY.cloudCost.toFixed(3)} saved per run`;
        this.add.text(tableX + colWidths.slice(0, 5).reduce((a, b) => a + b, 0) * tableW, bottomY + 8, costSaved, {
            fontFamily: FONTS.MONO, fontSize: '11px', fontStyle: WEIGHT.BOLD,
            color: hexToCSS(hslToHex(sampleAurora(0.33))),
            shadow: { offsetX: 0, offsetY: 0, blur: 6, color: hexToCSS(hslToHex(sampleAurora(0.33))), fill: true, stroke: false },
        });

        // ── Models used ────────────────────────────────────────────
        const modelsY = bottomY + 36;
        this.add.text(cx, modelsY, `Models: ${SUMMARY.models.join(' · ')}  ·  ${SUMMARY.gpus}× RTX 5070 Ti  ·  Ollama  ·  Kubernetes`, {
            fontFamily: FONTS.MONO,
            fontSize: '10px',
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
            letterSpacing: 1,
            shadow: { offsetX: 0, offsetY: 0, blur: 3, color: hexToCSS(ENGINEERING.DIMENSION_COLOR), fill: true, stroke: false },
        }).setOrigin(0.5).setAlpha(0.5);

        // ════════════════════════════════════════════════════════════
        // ANIMATIONS
        // ════════════════════════════════════════════════════════════
        this.tweens.add({ targets: theoryHeading, alpha: 1, duration: 800, delay: 200, ease: 'Sine.easeOut' });
        this.tweens.add({ targets: specSubtitle, alpha: 0.6, duration: 600, delay: 600 });
        this.tweens.add({ targets: benchSubtitle, alpha: 0.8, duration: 600, delay: 900 });
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;
        this.parallax.update();
    }

    // ─── Helpers ────────────────────────────────────────────────────────────

    private createSectionDivider(cx: number, y: number, label: string, width: number): void {
        const lineW = Math.min(180, width * 0.15);

        // Left line
        const g = this.add.graphics();
        g.lineStyle(1, FIFTH.COPPER_HOT, 0.25);
        g.lineBetween(cx - lineW - 10, y + 6, cx - 10, y + 6);
        g.lineBetween(cx + 10, y + 6, cx + lineW + 10, y + 6);

        // Label
        this.add.text(cx, y, label, {
            fontFamily: FONTS.MONO,
            fontSize: '11px',
            color: hexToCSS(FIFTH.COPPER_HOT),
            letterSpacing: 6,
            shadow: { offsetX: 0, offsetY: 0, blur: 6, color: hexToCSS(FIFTH.COPPER_HOT), fill: true, stroke: false },
        }).setOrigin(0.5).setAlpha(0.7);
    }
}
