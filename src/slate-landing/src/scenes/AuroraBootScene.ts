// Modified: 2026-02-11T23:06:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora Boot Scene v2 — Fifth Element + engineering drawing + cinematic ad
// NOTE: All AIs modifying this file must add a dated comment.
//
// AURORA BOOT SCENE v2
// ═══════════════════════════════════════════════════════════════════
// Cinematic animated loading screen fusing:
// - Fifth Element scan lines & cyan mono glow
// - Full-spectrum aurora particle curtains
// - Engineering drawing border, title block, dimension markers
// - Sound cues via Web Audio synthesis
// - Staged "systems powering up" sequence
// Feels like an animated movie poster + engineering schematic

import { Scene, GameObjects } from 'phaser';
import {
    aurora, sampleAurora, hslToHex, hexToCSS,
    FIFTH, ENGINEERING, MOTION, FONTS, WEIGHT, BRANDS,
    playSoundCue, SOUND_CUES,
} from '../systems/AuroraTheme';

// ─── Boot Stage Definitions ────────────────────────────────────────────────

interface BootStage {
    label: string;
    detail: string;
    duration: number;
    brandKey?: string;
}

// Total boot = 7.0s: 1.2s title + 4.0s stages + 1.0s hold + 0.8s fade
const BOOT_STAGES: BootStage[] = [
    { label: 'AURORA CORE', detail: 'Color science engine online', duration: 400 },
    { label: 'GPU ARRAY', detail: 'Detecting accelerator hardware', duration: 360, brandKey: 'slate' },
    { label: 'OLLAMA', detail: 'Loading local language models', duration: 480, brandKey: 'ollama' },
    { label: 'CLAUDE CODE', detail: 'Establishing MCP bridge', duration: 360, brandKey: 'claude' },
    { label: 'COPILOT', detail: 'Syncing workspace context', duration: 320, brandKey: 'copilot' },
    { label: 'ANTIGRAVITY', detail: 'Bootstrapping browser agent', duration: 380, brandKey: 'antigravity' },
    { label: 'PHASER ENGINE', detail: 'Render pipeline active', duration: 280, brandKey: 'phaser' },
    { label: 'BEHAVIORAL LOOP', detail: 'Arming autonomous missions', duration: 340 },
    { label: 'CHROMADB', detail: 'Indexing knowledge embeddings', duration: 300 },
    { label: 'DASHBOARD', detail: 'Building command center UI', duration: 240 },
    { label: 'ALL SYSTEMS NOMINAL', detail: 'Aurora is online', duration: 540 },
];

// ─── Aurora Particle ───────────────────────────────────────────────────────

interface AuroraParticle {
    x: number; y: number;
    vx: number; vy: number;
    size: number;
    huePos: number;
    alpha: number; targetAlpha: number;
    life: number; maxLife: number;
    wave: number;
}

// ─── Scene ─────────────────────────────────────────────────────────────────

export class AuroraBootScene extends Scene {
    private elapsed = 0;
    private stageIndex = 0;
    private stageTimer = 0;
    private stageStarted = false;
    private bootComplete = false;
    private fadeOutTimer = 0;

    // Graphics layers
    private bgGraphics!: GameObjects.Graphics;      // Stars + halftone
    private auroraGraphics!: GameObjects.Graphics;   // Aurora curtains
    private scanGraphics!: GameObjects.Graphics;     // Copper scan lines
    private engGraphics!: GameObjects.Graphics;      // Engineering border/title block

    // Text elements
    private titleText!: GameObjects.Text;
    private subtitleText!: GameObjects.Text;
    private versionText!: GameObjects.Text;
    private detailText!: GameObjects.Text;
    private stageLabelTexts: GameObjects.Text[] = [];

    // Progress
    private progressBarBg!: GameObjects.Rectangle;
    private progressBar!: GameObjects.Rectangle;

    // Particles
    private particles: AuroraParticle[] = [];

    // Star field cache
    private stars: { x: number; y: number; size: number; alpha: number }[] = [];

    constructor() {
        super('AuroraBootScene');
    }

    create(): void {
        const { width: W, height: H } = this.scale;
        this.cameras.main.setBackgroundColor('#000000');

        // ─── Graphics layers ───────────────────────────────────
        this.bgGraphics = this.add.graphics();
        this.auroraGraphics = this.add.graphics();
        this.scanGraphics = this.add.graphics();
        this.engGraphics = this.add.graphics();

        // ─── Pre-generate star field ───────────────────────────
        for (let i = 0; i < FIFTH.STAR_COUNT; i++) {
            this.stars.push({
                x: Math.random() * W,
                y: Math.random() * H,
                size: FIFTH.STAR_SIZE_MIN + Math.random() * (FIFTH.STAR_SIZE_MAX - FIFTH.STAR_SIZE_MIN),
                alpha: Math.random() * FIFTH.STAR_ALPHA,
            });
        }

        // ─── Pre-generate aurora particles ─────────────────────
        for (let i = 0; i < 100; i++) {
            this.particles.push({
                x: Math.random() * W,
                y: H + Math.random() * 200,
                vx: (Math.random() - 0.5) * 0.3,
                vy: -(0.4 + Math.random() * 0.7),
                size: 1 + Math.random() * 2.5,
                huePos: Math.random(),
                alpha: 0,
                targetAlpha: 0.15 + Math.random() * 0.5,
                life: 0,
                maxLife: 6 + Math.random() * 10,
                wave: Math.random() * Math.PI * 2,
            });
        }

        // ─── Draw static engineering border ────────────────────
        this.drawEngineeringFrame(W, H);

        // ─── Title: S.L.A.T.E. ────────────────────────────────
        this.titleText = this.add.text(W / 2, H * 0.26, 'S . L . A . T . E .', {
            fontFamily: FONTS.DISPLAY,
            fontSize: `${Math.max(36, W * 0.028)}px`,
            fontStyle: WEIGHT.BLACK,
            color: hexToCSS(FIFTH.CYAN_GLOW),
            letterSpacing: 14,
        }).setOrigin(0.5).setAlpha(0);

        this.subtitleText = this.add.text(W / 2, H * 0.32, 'A U R O R A', {
            fontFamily: FONTS.DISPLAY,
            fontSize: `${Math.max(14, W * 0.012)}px`,
            fontStyle: WEIGHT.MEDIUM,
            letterSpacing: 20,
            color: hexToCSS(FIFTH.COPPER_NEON),
        }).setOrigin(0.5).setAlpha(0);

        this.versionText = this.add.text(W / 2, H * 0.36, 'v5.0  ·  AURORA EDITION  ·  4K NATIVE', {
            fontFamily: FONTS.MONO,
            fontSize: '10px',
            color: '#374151',
            letterSpacing: 2,
        }).setOrigin(0.5).setAlpha(0);

        // ─── Scan lines flanking the title ─────────────────────
        // (Drawn dynamically in update for animation)

        // ─── Progress bar ──────────────────────────────────────
        const barW = W * 0.45;
        const barY = H * 0.54;
        this.progressBarBg = this.add.rectangle(W / 2, barY, barW, 2, FIFTH.CYAN_DEEP)
            .setAlpha(0);
        this.progressBar = this.add.rectangle(W / 2 - barW / 2, barY, 0, 2, FIFTH.CYAN_GLOW)
            .setOrigin(0, 0.5).setAlpha(0);

        // ─── Detail text ───────────────────────────────────────
        this.detailText = this.add.text(W / 2, barY + 16, '', {
            fontFamily: FONTS.MONO,
            fontSize: '9px',
            color: '#4B5563',
            letterSpacing: 1,
        }).setOrigin(0.5).setAlpha(0);

        // ─── Stage log list ────────────────────────────────────
        const logY = H * 0.62;
        for (let i = 0; i < BOOT_STAGES.length; i++) {
            const txt = this.add.text(W / 2, logY + i * 16, '', {
                fontFamily: FONTS.MONO,
                fontSize: '9px',
                color: '#1F2937',
            }).setOrigin(0.5).setAlpha(0);
            this.stageLabelTexts.push(txt);
        }

        // ─── Entrance animations (1.2s total title reveal) ─────
        this.tweens.add({ targets: this.titleText, alpha: 1, duration: 900, ease: 'Sine.easeOut' });
        this.tweens.add({ targets: this.subtitleText, alpha: 1, duration: 700, delay: 400, ease: 'Sine.easeOut' });
        this.tweens.add({ targets: this.versionText, alpha: 0.5, duration: 500, delay: 700, ease: 'Sine.easeOut' });
        this.tweens.add({
            targets: [this.progressBar, this.progressBarBg, this.detailText],
            alpha: 1, duration: 400, delay: 900, ease: 'Cubic.easeOut',
        });

        // Start boot stages after 1.2s title reveal
        this.time.delayedCall(1200, () => { this.stageStarted = true; });
    }

    update(_time: number, delta: number): void {
        const dt = delta / 1000;
        this.elapsed += dt;
        aurora.tick(dt);

        const { width: W, height: H } = this.scale;

        // ─── Background: star field + halftone ─────────────────
        this.bgGraphics.clear();

        // Stars (twinkling)
        for (const star of this.stars) {
            const twinkle = star.alpha * (0.5 + Math.sin(this.elapsed * 2 + star.x) * 0.5);
            this.bgGraphics.fillStyle(FIFTH.CYAN_GLOW, twinkle);
            this.bgGraphics.fillCircle(star.x, star.y, star.size);
        }

        // Halftone dot field (Fifth Element stipple texture)
        const dotSpacing = FIFTH.DOT_SPACING * 3; // sparse for performance
        const dotPhase = this.elapsed * 0.3;
        for (let dx = 0; dx < W; dx += dotSpacing) {
            for (let dy = 0; dy < H; dy += dotSpacing) {
                const dist = Math.hypot(dx - W / 2, dy - H / 2);
                const maxDist = Math.hypot(W / 2, H / 2);
                const falloff = 1 - (dist / maxDist);
                const pulse = Math.sin(dotPhase + dist * 0.005) * 0.5 + 0.5;
                const dotAlpha = FIFTH.DOT_ALPHA * falloff * pulse;
                if (dotAlpha > 0.01) {
                    const dotSize = FIFTH.DOT_SIZE_MIN + (FIFTH.DOT_SIZE_MAX - FIFTH.DOT_SIZE_MIN) * falloff;
                    this.bgGraphics.fillStyle(FIFTH.CYAN_DARK, dotAlpha);
                    this.bgGraphics.fillCircle(dx, dy, dotSize);
                }
            }
        }

        // ─── Aurora curtain particles ──────────────────────────
        this.auroraGraphics.clear();
        for (const p of this.particles) {
            p.life += dt;

            // Fade envelope
            if (p.life < 1) p.alpha = p.targetAlpha * p.life;
            else if (p.life > p.maxLife - 1) p.alpha = p.targetAlpha * (p.maxLife - p.life);
            else p.alpha = p.targetAlpha;

            // Wave motion (curtain effect)
            p.wave += dt * 0.8;
            const waveX = Math.sin(p.wave + p.y * 0.004) * 25;

            p.x += p.vx + waveX * dt;
            p.y += p.vy;

            // Recycle
            if (p.y < -20 || p.life > p.maxLife) {
                p.y = H + 20;
                p.x = Math.random() * W;
                p.life = 0;
                p.huePos = (p.huePos + 0.015) % 1;
                p.maxLife = 6 + Math.random() * 10;
            }

            // Draw with full-spectrum color
            const hsl = sampleAurora(p.huePos + this.elapsed * 0.02);
            const color = hslToHex(hsl);

            this.auroraGraphics.fillStyle(color, p.alpha * 0.5);
            this.auroraGraphics.fillCircle(p.x + waveX, p.y, p.size);

            // Glow halo
            this.auroraGraphics.fillStyle(color, p.alpha * 0.08);
            this.auroraGraphics.fillCircle(p.x + waveX, p.y, p.size * 5);
        }

        // Aurora bands (horizontal flowing light curtains)
        for (let band = 0; band < 4; band++) {
            const bandY = H * 0.25 + band * H * 0.15;
            const hsl = sampleAurora(band * 0.2 + this.elapsed * 0.025);
            const color = hslToHex(hsl);
            const bAlpha = 0.015 + Math.sin(this.elapsed * 0.4 + band * 1.5) * 0.01;
            this.auroraGraphics.fillStyle(color, bAlpha);
            const bH = 50 + Math.sin(this.elapsed * 0.6 + band * 2) * 20;
            this.auroraGraphics.fillRect(0, bandY - bH / 2, W, bH);
        }

        // ─── Copper scan lines (Fifth Element bars) ────────────
        this.scanGraphics.clear();
        const scanCenterY = H * 0.29;
        const scanProgress = Math.min(this.elapsed / 2, 1); // grow in over 2s

        // Left side bars
        for (let i = 0; i < 6; i++) {
            const barY = scanCenterY + (i - 2.5) * (FIFTH.SCAN_HEIGHT + FIFTH.SCAN_GAP);
            const barX = W * 0.18 - i * 8;
            const barW = FIFTH.SCAN_WIDTH * scanProgress * (1 - i * 0.08);
            const barAlpha = FIFTH.SCAN_ALPHA * scanProgress * (1 - i * 0.1);
            if (barW > 0 && barAlpha > 0) {
                // Glow
                this.scanGraphics.fillStyle(FIFTH.COPPER_NEON, barAlpha * 0.2);
                this.scanGraphics.fillRoundedRect(barX - 2, barY - 2, barW + 4, FIFTH.SCAN_HEIGHT + 4, 2);
                // Bar
                this.scanGraphics.fillStyle(FIFTH.COPPER_HOT, barAlpha);
                this.scanGraphics.fillRoundedRect(barX, barY, barW, FIFTH.SCAN_HEIGHT, 1);
            }
        }

        // Right side bars (mirrored)
        for (let i = 0; i < 6; i++) {
            const barY = scanCenterY + (i - 2.5) * (FIFTH.SCAN_HEIGHT + FIFTH.SCAN_GAP);
            const barX = W * 0.82 + i * 8;
            const barW = FIFTH.SCAN_WIDTH * scanProgress * (1 - i * 0.08);
            const barAlpha = FIFTH.SCAN_ALPHA * scanProgress * (1 - i * 0.1);
            if (barW > 0 && barAlpha > 0) {
                this.scanGraphics.fillStyle(FIFTH.COPPER_NEON, barAlpha * 0.2);
                this.scanGraphics.fillRoundedRect(barX - 2, barY - 2, barW + 4, FIFTH.SCAN_HEIGHT + 4, 2);
                this.scanGraphics.fillStyle(FIFTH.COPPER_HOT, barAlpha);
                this.scanGraphics.fillRoundedRect(barX, barY, barW, FIFTH.SCAN_HEIGHT, 1);
            }
        }

        // ─── Title color cycling (aurora spectrum) ─────────────
        if (this.titleText?.active) {
            const titleHsl = sampleAurora(this.elapsed * 0.04);
            this.titleText.setColor(hexToCSS(hslToHex(titleHsl)));
        }
        if (this.subtitleText?.active) {
            // Copper-orange with slight aurora shift
            const subHsl = sampleAurora(this.elapsed * 0.03 + 0.65); // orange zone
            this.subtitleText.setColor(hexToCSS(hslToHex(subHsl)));
        }

        // ─── Boot stage progression ────────────────────────────
        if (this.stageStarted && this.stageIndex < BOOT_STAGES.length && !this.bootComplete) {
            this.stageTimer += delta;
            const stage = BOOT_STAGES[this.stageIndex];

            // Update detail
            this.detailText.setText(`[ ${stage.label} ] ${stage.detail}`);

            // Color by brand
            if (stage.brandKey && BRANDS[stage.brandKey]) {
                const brandC = aurora.getBrandColors(stage.brandKey);
                this.detailText.setColor(hexToCSS(brandC.primary));
            } else {
                this.detailText.setColor(hexToCSS(FIFTH.CYAN_BRIGHT));
            }

            // Progress bar
            const totalDur = BOOT_STAGES.reduce((s, st) => s + st.duration, 0);
            const elapsedDur = BOOT_STAGES.slice(0, this.stageIndex)
                .reduce((s, st) => s + st.duration, 0) + this.stageTimer;
            const progress = Math.min(elapsedDur / totalDur, 1);
            const maxBarW = W * 0.45;

            this.progressBar.setSize(maxBarW * progress, 2);
            // Progress bar color shifts through aurora spectrum
            const barHsl = sampleAurora(progress);
            this.progressBar.setFillStyle(hslToHex(barHsl));

            // Stage complete
            if (this.stageTimer >= stage.duration) {
                // Sound cue
                playSoundCue(SOUND_CUES.BOOT_STAGE);

                // Log entry
                if (this.stageIndex < this.stageLabelTexts.length) {
                    const txt = this.stageLabelTexts[this.stageIndex];
                    const checkColor = stage.brandKey
                        ? hexToCSS(aurora.getBrandColors(stage.brandKey).primary)
                        : hexToCSS(FIFTH.CYAN_BRIGHT);
                    txt.setText(`✓ ${stage.label}`);
                    txt.setColor(checkColor);
                    this.tweens.add({ targets: txt, alpha: 0.6, duration: 250, ease: 'Cubic.easeOut' });
                }

                this.stageTimer = 0;
                this.stageIndex++;

                if (this.stageIndex >= BOOT_STAGES.length) {
                    this.bootComplete = true;
                    this.onBootComplete();
                }
            }
        }

        // ─── Post-boot fade (1.0s hold + 0.6s fade = 1.6s after boot) ─────
        if (this.bootComplete) {
            this.fadeOutTimer += dt;
            if (this.fadeOutTimer > 1.0) {
                // Mark session as booted — subsequent refreshes will skip
                try { sessionStorage.setItem('aurora-booted', '1'); } catch { /* private browsing */ }

                this.cameras.main.fadeOut(600, 0, 0, 0);
                this.cameras.main.once('camerafadeoutcomplete', () => {
                    this.scene.start('BackgroundScene');
                    this.scene.start('HeroScene');
                    this.scene.start('NavBarScene');
                });
            }
        }
    }

    // ─── Engineering Drawing Frame ─────────────────────────────────────────

    private drawEngineeringFrame(W: number, H: number): void {
        const g = this.engGraphics;
        const M = ENGINEERING.BORDER_MARGIN;
        const bc = ENGINEERING.BORDER_COLOR;
        const ba = ENGINEERING.BORDER_ALPHA;

        // Outer border
        g.lineStyle(ENGINEERING.BORDER_WIDTH, bc, ba);
        g.strokeRect(M, M, W - M * 2, H - M * 2);

        // Inner border (double-line engineering standard)
        g.lineStyle(ENGINEERING.BORDER_WIDTH, bc, ba * 0.5);
        g.strokeRect(M + 6, M + 6, W - M * 2 - 12, H - M * 2 - 12);

        // Registration / corner marks
        const regSize = ENGINEERING.REG_SIZE;
        const corners = [
            [M - 4, M - 4], [W - M + 4, M - 4],
            [M - 4, H - M + 4], [W - M + 4, H - M + 4],
        ];
        g.lineStyle(1, ENGINEERING.REG_COLOR, ENGINEERING.REG_ALPHA);
        for (const [cx, cy] of corners) {
            g.strokeCircle(cx, cy, regSize / 2);
            g.beginPath(); g.moveTo(cx - regSize, cy); g.lineTo(cx + regSize, cy); g.closePath(); g.strokePath();
            g.beginPath(); g.moveTo(cx, cy - regSize); g.lineTo(cx, cy + regSize); g.closePath(); g.strokePath();
        }

        // Center lines (long-short-long dashes along axes)
        g.lineStyle(1, ENGINEERING.CENTERLINE_COLOR, ENGINEERING.CENTERLINE_ALPHA);
        // Horizontal center
        for (let x = M + 10; x < W - M - 10; x += 30) {
            g.beginPath(); g.moveTo(x, H / 2); g.lineTo(x + 20, H / 2); g.closePath(); g.strokePath();
            g.beginPath(); g.moveTo(x + 23, H / 2); g.lineTo(x + 28, H / 2); g.closePath(); g.strokePath();
        }
        // Vertical center
        for (let y = M + 10; y < H - M - 10; y += 30) {
            g.beginPath(); g.moveTo(W / 2, y); g.lineTo(W / 2, y + 20); g.closePath(); g.strokePath();
            g.beginPath(); g.moveTo(W / 2, y + 23); g.lineTo(W / 2, y + 28); g.closePath(); g.strokePath();
        }

        // Title block (bottom-right)
        const tb = ENGINEERING.TITLE_BLOCK;
        const tbX = W - M - tb.WIDTH - 6;
        const tbY = H - M - tb.HEIGHT - 6;
        g.fillStyle(tb.BG, tb.BG_ALPHA);
        g.fillRect(tbX, tbY, tb.WIDTH, tb.HEIGHT);
        g.lineStyle(1, tb.BORDER, 0.5);
        g.strokeRect(tbX, tbY, tb.WIDTH, tb.HEIGHT);

        // Title block text
        this.add.text(tbX + 8, tbY + 8, tb.TITLE_TEXT, {
            fontFamily: FONTS.MONO,
            fontSize: '10px',
            fontStyle: WEIGHT.BOLD,
            color: hexToCSS(FIFTH.CYAN_BRIGHT),
            letterSpacing: 2,
        });
        this.add.text(tbX + 8, tbY + 24, `${tb.REV}  |  ${tb.SCALE_TEXT}`, {
            fontFamily: FONTS.MONO, fontSize: '8px', color: '#4B5563',
        });
        this.add.text(tbX + 8, tbY + 38, `${tb.DATE}  |  ${tb.DRAWN_BY}`, {
            fontFamily: FONTS.MONO, fontSize: '8px', color: '#374151',
        });

        // Section markers (A, B on edges)
        const sections = [
            { label: 'A', x: W / 4, y: M + 2, anchor: 0.5 },
            { label: 'B', x: W * 3 / 4, y: M + 2, anchor: 0.5 },
            { label: 'A', x: W / 4, y: H - M - 2, anchor: 0.5 },
            { label: 'B', x: W * 3 / 4, y: H - M - 2, anchor: 0.5 },
        ];
        for (const sec of sections) {
            g.fillStyle(ENGINEERING.SECTION_COLOR, 0.3);
            g.fillCircle(sec.x, sec.y, ENGINEERING.SECTION_MARKER_SIZE / 2);
            g.lineStyle(1, ENGINEERING.SECTION_COLOR, 0.5);
            g.strokeCircle(sec.x, sec.y, ENGINEERING.SECTION_MARKER_SIZE / 2);
            this.add.text(sec.x, sec.y, sec.label, {
                fontFamily: FONTS.MONO,
                fontSize: ENGINEERING.SECTION_FONT,
                color: hexToCSS(ENGINEERING.SECTION_COLOR),
                fontStyle: WEIGHT.BOLD,
            }).setOrigin(0.5);
        }

        // Dimension tick marks along bottom edge
        g.lineStyle(1, ENGINEERING.DIMENSION_COLOR, ENGINEERING.DIMENSION_ALPHA);
        for (let x = M + 50; x < W - M - 50; x += 100) {
            g.beginPath(); g.moveTo(x, H - M - 6); g.lineTo(x, H - M + 2); g.closePath(); g.strokePath();
            this.add.text(x, H - M + 4, `${Math.round((x - M) / (W - M * 2) * 100)}`, {
                fontFamily: FONTS.MONO, fontSize: '7px', color: '#374151',
            }).setOrigin(0.5, 0);
        }
    }

    // ─── Boot Complete Handler ─────────────────────────────────────────────

    private onBootComplete(): void {
        playSoundCue(SOUND_CUES.BOOT_DONE);

        this.tweens.add({
            targets: this.titleText,
            scaleX: 1.04, scaleY: 1.04,
            duration: 400, yoyo: true,
            ease: 'Cubic.easeOut',
        });

        this.detailText.setText('[ ALL SYSTEMS NOMINAL ] Aurora is online');
        this.detailText.setColor('#22C55E');
        this.progressBar.setFillStyle(0x22C55E);
    }
}
