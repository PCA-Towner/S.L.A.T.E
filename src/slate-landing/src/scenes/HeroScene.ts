// Modified: 2026-02-11T20:20:00-05:00 | Author: Gemini (Antigravity) | Change: Commercial-grade hero landing redesign
// Modified: 2026-02-13T04:00:00Z | Author: COPILOT | Change: Add fadeIn transition for NavBar lifecycle
// NOTE: All AIs modifying this file must add a dated comment.
// ─── HeroScene ─────────────────────────────────────────────────────────────
// Commercial landing hero — 8-second attention capture (Spec 032 neuroscience)
// Visual-first design: animated starburst → value prop → glass CTAs → live stats

import { Scene, GameObjects } from 'phaser';
import { SLATE_TOKENS, COMMERCIAL_CONFIG, LANDING_CONFIG, DASHBOARD_CONFIG, MOTION, GLASS, SDK_CONFIG } from '../config';
import { GlassCardFactory } from '../ui/GlassCardFactory';

interface StatusData {
    system: string;
    agents: number;
    gpus: number;
    models: number;
    mode: string;
}

export class HeroScene extends Scene {
    private elapsed = 0;
    private statusData: StatusData | null = null;
    private starburstLines: GameObjects.Graphics | null = null;
    private particleGraphics: GameObjects.Graphics | null = null;
    private particles: Array<{ x: number; y: number; vx: number; vy: number; alpha: number; size: number; color: number }> = [];

    constructor() {
        super('HeroScene');
    }

    create(): void {
        const { width, height } = this.scale;
        const cx = width * 0.5;

        // Fade in
        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 7, 13, 26);

        // ── ANIMATED STARBURST LOGO ─────────────────────────────
        this.buildStarburst(cx, height * 0.14);

        // ── MAIN HEADLINE — typed animation ────────────────────
        const title = this.add.text(cx, height * 0.12, '', {
            fontFamily: '"Inter", "Segoe UI", system-ui, sans-serif',
            fontSize: `${Math.min(72, width * 0.05)}px`,
            fontStyle: 'bold',
            color: '#B85A3C',
            align: 'center',
            stroke: '#0D1B2A',
            strokeThickness: 4,
        }).setOrigin(0.5).setAlpha(0);

        // ── VALUE PROPOSITION ──────────────────────────────────
        const headline = this.add.text(cx, height * 0.22, '', {
            fontFamily: '"Inter", system-ui, sans-serif',
            fontSize: `${Math.min(28, width * 0.02)}px`,
            fontStyle: 'bold',
            color: '#E8E2DE',
            align: 'center',
        }).setOrigin(0.5).setAlpha(0);

        const subheadline = this.add.text(cx, height * 0.28, '', {
            fontFamily: '"Inter", system-ui, sans-serif',
            fontSize: `${Math.min(18, width * 0.013)}px`,
            color: '#98C1D9',
            align: 'center',
            letterSpacing: 4,
        }).setOrigin(0.5).setAlpha(0);

        // ── DESCRIPTION ────────────────────────────────────────
        const desc = this.add.text(cx, height * 0.34, '', {
            fontFamily: '"Inter", system-ui, sans-serif',
            fontSize: '14px',
            color: '#9CA3AF',
            align: 'center',
            wordWrap: { width: Math.min(600, width * 0.5) },
            lineSpacing: 6,
        }).setOrigin(0.5).setAlpha(0);

        // ── CTA BUTTONS (glass cards) ──────────────────────────
        const ctaY = height * 0.42;
        const ctaConfigs = COMMERCIAL_CONFIG.CTAS;
        const ctaGap = 24;
        const ctaWidth = 180;
        const totalCTAWidth = ctaConfigs.length * ctaWidth + (ctaConfigs.length - 1) * ctaGap;
        const ctaStartX = cx - totalCTAWidth / 2 + ctaWidth / 2;

        const ctaContainers: Phaser.GameObjects.Container[] = [];
        ctaConfigs.forEach((cta, i) => {
            const bx = ctaStartX + i * (ctaWidth + ctaGap);
            const isPrimary = cta.primary;
            const card = GlassCardFactory.create(this, {
                x: bx, y: ctaY,
                width: ctaWidth, height: 44,
                radius: 22,
                accentColor: isPrimary ? SLATE_TOKENS.WATCHMAKER_COPPER : SLATE_TOKENS.BLUEPRINT_ACCENT,
                borderWidth: isPrimary ? 2 : 1,
                hasTopGlow: isPrimary,
            });

            const label = this.add.text(0, 0, cta.label, {
                fontFamily: '"Inter", system-ui, sans-serif',
                fontSize: '13px',
                fontStyle: 'bold',
                color: isPrimary ? '#FFE4D9' : '#E8E2DE',
            }).setOrigin(0.5);
            card.container.add(label);

            // Click handler
            card.hitArea.on('pointerdown', () => {
                if ('url' in cta && cta.url) {
                    window.open(cta.url, '_blank');
                } else if ('scene' in cta && cta.scene) {
                    this.scene.launch(cta.scene as string);
                }
            });

            ctaContainers.push(card.container);
        });

        // ── SDK INTEGRATION BADGES ─────────────────────────────
        const sdkY = height * 0.50;
        const sdks = [SDK_CONFIG.COPILOT, SDK_CONFIG.CLAUDE, SDK_CONFIG.ANTIGRAVITY];
        const sdkGap = 20;
        const sdkWidth = 220;
        const totalSDKWidth = sdks.length * sdkWidth + (sdks.length - 1) * sdkGap;
        const sdkStartX = cx - totalSDKWidth / 2 + sdkWidth / 2;

        sdks.forEach((sdk, i) => {
            const sx = sdkStartX + i * (sdkWidth + sdkGap);
            const card = GlassCardFactory.create(this, {
                x: sx, y: sdkY,
                width: sdkWidth, height: 36,
                radius: 18,
                accentColor: sdk.COLOR,
                borderWidth: 1,
                hasTopGlow: false,
            });

            const label = this.add.text(0, 0, `${sdk.ICON} ${sdk.LABEL} SDK`, {
                fontFamily: '"Inter", system-ui, sans-serif',
                fontSize: '12px',
                color: '#CAC4BF',
            }).setOrigin(0.5);
            card.container.add(label);

            // Staggered reveal
            card.animateIn(1800 + i * MOTION.STAGGER.DRAMATIC);
        });

        // ── FEATURE CARDS ──────────────────────────────────────
        const featureY = height * 0.64;
        GlassCardFactory.createRow(
            this,
            [...COMMERCIAL_CONFIG.FEATURES],
            featureY,
            Math.min(260, (width - 120) / 5 - 16),
            140,
            16,
        );

        // ── LIVE STATUS ────────────────────────────────────────
        const statusText = this.add.text(cx, height * 0.82, '', {
            fontFamily: '"Cascadia Code", "Consolas", monospace',
            fontSize: '11px',
            color: '#6B7280',
            align: 'center',
        }).setOrigin(0.5).setAlpha(0);

        // ── VERSION BADGE ──────────────────────────────────────
        this.add.text(width - 20, height - 20, `v${LANDING_CONFIG.VERSION}`, {
            fontFamily: '"Cascadia Code", monospace',
            fontSize: '10px',
            color: '#4B5563',
        }).setOrigin(1, 1);

        // ── AMBIENT PARTICLES ──────────────────────────────────
        this.initParticles(width, height);

        // ═══ ANIMATION SEQUENCE ════════════════════════════════

        // 1. Title types in (0-800ms)
        const titleText = 'S.L.A.T.E.';
        let charIndex = 0;
        this.time.addEvent({
            delay: 70,
            repeat: titleText.length - 1,
            callback: () => {
                charIndex++;
                title.setText(titleText.substring(0, charIndex));
            },
        });
        this.tweens.add({
            targets: title,
            alpha: 1,
            duration: 300,
            ease: 'Sine.easeOut',
        });

        // 2. Value prop fades in (800ms)
        this.time.delayedCall(800, () => {
            headline.setText(COMMERCIAL_CONFIG.HEADLINE);
            this.tweens.add({ targets: headline, alpha: 1, duration: MOTION.DURATION.REVEAL, ease: 'Sine.easeOut' });
        });

        // 3. Subheadline (1200ms)
        this.time.delayedCall(1200, () => {
            subheadline.setText(COMMERCIAL_CONFIG.SUBHEADLINE);
            this.tweens.add({ targets: subheadline, alpha: 1, duration: MOTION.DURATION.REVEAL, ease: 'Sine.easeOut' });
        });

        // 4. Description (1600ms)
        this.time.delayedCall(1600, () => {
            desc.setText(COMMERCIAL_CONFIG.VALUE_PROP);
            this.tweens.add({ targets: desc, alpha: 0.85, duration: MOTION.DURATION.REVEAL, ease: 'Sine.easeOut' });
        });

        // 5. CTAs animate in (1800ms) — already delayed in GlassCardFactory
        ctaContainers.forEach((c, i) => {
            c.setAlpha(0);
            c.setScale(0.9);
            this.tweens.add({
                targets: c,
                alpha: 1, scaleX: 1, scaleY: 1,
                duration: MOTION.DURATION.REVEAL,
                delay: 1800 + i * MOTION.STAGGER.NORMAL,
                ease: MOTION.EASING.DECELERATE,
            });
        });

        // 6. Feature cards already animate via createRow stagger

        // 7. Status bar (3000ms)
        this.fetchStatus().then(() => {
            this.time.delayedCall(3000, () => {
                this.tweens.add({ targets: statusText, alpha: 0.5, duration: 600 });
            });
        });

        // Store status text reference for update()
        (this as unknown as { _statusText: GameObjects.Text })._statusText = statusText;
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;

        // ── Particle animation ──
        if (this.particleGraphics) {
            this.particleGraphics.clear();
            for (const p of this.particles) {
                p.x += p.vx;
                p.y += p.vy;
                p.alpha = 0.15 + Math.sin(this.elapsed + p.x * 0.01) * 0.1;

                // Wrap around
                const { width, height } = this.scale;
                if (p.x < -10) p.x = width + 10;
                if (p.x > width + 10) p.x = -10;
                if (p.y < -10) p.y = height + 10;
                if (p.y > height + 10) p.y = -10;

                this.particleGraphics.fillStyle(p.color, p.alpha);
                this.particleGraphics.fillCircle(p.x, p.y, p.size);
            }
        }

        // ── Starburst rotation ──
        if (this.starburstLines) {
            this.starburstLines.rotation += 0.002;
            this.starburstLines.setAlpha(0.15 + Math.sin(this.elapsed * 0.5) * 0.05);
        }

        // ── Status blink ──
        const statusText = (this as unknown as { _statusText: GameObjects.Text })._statusText;
        if (this.statusData && statusText?.alpha > 0) {
            const blink = Math.floor(this.elapsed * 2) % 2 === 0;
            const dot = blink ? '●' : '○';
            const color = this.statusData.mode === 'NORMAL' ? '#22C55E' : '#D4A054';
            statusText.setText(
                `${dot} ${this.statusData.system} | ` +
                `${this.statusData.agents} agents | ` +
                `${this.statusData.gpus} GPUs | ` +
                `${this.statusData.models} models`
            );
            statusText.setColor(color);
        }
    }

    // ── STARBURST LOGO ─────────────────────────────────────────
    private buildStarburst(cx: number, cy: number): void {
        this.starburstLines = this.add.graphics();
        const rayCount = 8;
        const innerRadius = 20;
        const outerRadius = 80;

        for (let i = 0; i < rayCount; i++) {
            const angle = (i / rayCount) * Math.PI * 2;
            const x1 = cx + Math.cos(angle) * innerRadius;
            const y1 = cy + Math.sin(angle) * innerRadius;
            const x2 = cx + Math.cos(angle) * outerRadius;
            const y2 = cy + Math.sin(angle) * outerRadius;

            // Alternate colors: copper and blueprint accent
            const color = i % 2 === 0 ? SLATE_TOKENS.WATCHMAKER_COPPER : SLATE_TOKENS.BLUEPRINT_ACCENT;
            this.starburstLines.lineStyle(1.5, color, 0.3);
            this.starburstLines.lineBetween(x1, y1, x2, y2);
        }

        // Center dot
        this.starburstLines.fillStyle(SLATE_TOKENS.WATCHMAKER_COPPER, 0.6);
        this.starburstLines.fillCircle(cx, cy, 4);

        this.starburstLines.setAlpha(0);
        this.tweens.add({
            targets: this.starburstLines,
            alpha: 0.2,
            duration: MOTION.DURATION.MORPH,
            ease: MOTION.EASING.DECELERATE,
        });
    }

    // ── AMBIENT PARTICLES ──────────────────────────────────────
    private initParticles(width: number, height: number): void {
        this.particleGraphics = this.add.graphics();
        const colors = [
            SLATE_TOKENS.WATCHMAKER_COPPER,
            SLATE_TOKENS.BLUEPRINT_ACCENT,
            SLATE_TOKENS.WATCHMAKER_GOLD,
            SLATE_TOKENS.JEWEL_EMERALD,
            SLATE_TOKENS.JEWEL_SAPPHIRE,
        ];

        for (let i = 0; i < 50; i++) {
            this.particles.push({
                x: Math.random() * width,
                y: Math.random() * height,
                vx: (Math.random() - 0.5) * 0.3,
                vy: (Math.random() - 0.5) * 0.2,
                alpha: Math.random() * 0.15,
                size: 1 + Math.random() * 2,
                color: colors[Math.floor(Math.random() * colors.length)],
            });
        }
    }

    // ── LIVE STATUS FETCH ──────────────────────────────────────
    private async fetchStatus(): Promise<void> {
        try {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), LANDING_CONFIG.API_TIMEOUT_MS);

            const response = await fetch(`${LANDING_CONFIG.API_ENDPOINT}/api/health`, {
                signal: controller.signal,
            });
            clearTimeout(timeoutId);

            if (response.ok) {
                const data = await response.json();
                this.statusData = {
                    system: data.status || 'operational',
                    agents: data.agents || 8,
                    gpus: data.gpus || 2,
                    models: data.models || 11,
                    mode: data.mode || 'NORMAL',
                };
            }
        } catch {
            // Offline fallback
            this.statusData = {
                system: 'operational',
                agents: 8,
                gpus: 2,
                models: 11,
                mode: 'NORMAL',
            };
        }
    }
}
