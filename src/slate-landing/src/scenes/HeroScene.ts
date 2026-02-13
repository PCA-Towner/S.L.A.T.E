// Modified: 2026-02-11T20:20:00-05:00 | Author: Gemini (Antigravity) | Change: Commercial-grade hero landing redesign
// Modified: 2026-02-13T04:00:00Z | Author: COPILOT | Change: Add fadeIn transition for NavBar lifecycle
// Modified: 2026-02-12T01:25:00-05:00 | Author: Gemini (Antigravity) | Change: Parallax depth, lit text glow, larger elements
// Modified: 2026-02-11T23:20:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora rebrand — animated logo, brand showcase, full-spectrum, engineering
// NOTE: All AIs modifying this file must add a dated comment.
// ─── HeroScene ─────────────────────────────────────────────────────────────
// Aurora-branded hero landing — animated cinematic ad showcasing entire system
// Fuses: Aurora animated logo, brand subsystem row, engineering drawings, every colour

import { Scene, GameObjects } from 'phaser';
import { aurora, sampleAurora, hslToHex, hexToCSS, FIFTH, ENGINEERING, FONTS, WEIGHT, BRANDS } from '../systems/AuroraTheme';
import { AuroraSliderBridge } from '../systems/AuroraSliderBridge';
import { AuroraLogoRenderer, LogoInstance } from '../systems/AuroraLogoRenderer';
import { LANDING_CONFIG, COMMERCIAL_CONFIG, DASHBOARD_CONFIG, isLocalDev } from '../config';
import { ParallaxManager } from '../systems/ParallaxManager';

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
    private heroLogo: LogoInstance | null = null;
    private brandLogos: LogoInstance[] = [];
    private particleGraphics: GameObjects.Graphics | null = null;
    private statusText: GameObjects.Text | null = null;
    private particles: Array<{ x: number; y: number; vx: number; vy: number; size: number; huePos: number }> = [];
    private parallax!: ParallaxManager;

    constructor() {
        super('HeroScene');
    }

    create(): void {
        const { width: W, height: H } = this.scale;
        const cx = W * 0.5;

        // Fade in from black
        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 0, 0, 0);
        AuroraSliderBridge.wire(this);

        // Parallax depth system — mouse-follow false-3D
        this.parallax = new ParallaxManager(this);

        // ── ANIMATED AURORA HERO LOGO ────────────────────────────
        this.heroLogo = AuroraLogoRenderer.createHeroLogo(
            this, cx, H * 0.16, Math.max(0.8, W / 1920),
        );
        this.heroLogo.container.setAlpha(0);
        this.tweens.add({
            targets: this.heroLogo.container,
            alpha: 1, duration: 1200, ease: 'Sine.easeOut',
        });

        // Register hero logo for parallax (subtle — background layer)
        this.parallax.register(this.heroLogo.container, 0.015);

        // ─── TOKENWARE BRANDING ICON ─────────────────────────────
        const tokenIcon = this.add.image(cx, H * 0.16, 'tokenware_icon')
            .setOrigin(0.5)
            .setScale(0.8) // Adjust scale as needed
            .setAlpha(0)
            .setTint(0xffffff); // Ensure no tint overrides original colors

        this.tweens.add({
            targets: tokenIcon,
            alpha: 1,
            scale: 1.0,
            duration: 1000,
            ease: 'Back.easeOut',
            delay: 200
        });

        // Add subtle pulse to icon
        this.tweens.add({
            targets: tokenIcon,
            scale: 1.05,
            duration: 2000,
            yoyo: true,
            repeat: -1,
            ease: 'Sine.easeInOut'
        });

        this.parallax.register(tokenIcon, 0.04);

        // ── HERO LOGO (Brand Asset) ──────────────────────────────
        // Replaces text headline with high-fidelity asset
        const brandLogo = this.add.image(cx, H * 0.25, 'slate_logo')
            .setOrigin(0.5)
            .setAlpha(0);

        // Scale logic: aim for 60% of screen width, max 600px
        const targetW = Math.min(W * 0.6, 600);
        const scale = targetW / brandLogo.width; // scaling will happen after load, but image has size if preloaded
        brandLogo.setScale(Math.max(0.4, Math.min(1.0, W / 1200))); // Approximate scale fallback

        this.parallax.register(brandLogo, 0.03);

        /*
        // ── OLD TEXT HEADLINE (Removed for Proper Branding) ──────
        const headline = this.add.text(cx, H * 0.30, '', {
            fontFamily: FONTS.DISPLAY,
            fontSize: `${Math.max(32, Math.min(36, W * 0.025))}px`,
            fontStyle: WEIGHT.BOLD,
            color: aurora.getTextPrimary(),
            align: 'center',
            shadow: {
                offsetX: 0, offsetY: 0, blur: 12,
                color: 'rgba(255,255,255,0.2)',
                fill: true, stroke: false,
            },
        }).setOrigin(0.5).setAlpha(0);
        this.parallax.register(headline, 0.03);
        */

        const subheadline = this.add.text(cx, H * 0.35, '', {
            fontFamily: FONTS.BODY,
            fontSize: `${Math.max(14, Math.min(16, W * 0.012))}px`,
            color: aurora.getTextSecondary(),
            align: 'center',
            letterSpacing: 3,
            wordWrap: { width: Math.min(700, W * 0.55) },
            lineSpacing: 5,
        }).setOrigin(0.5).setAlpha(0);
        this.parallax.register(subheadline, 0.025);

        // ── CTA BUTTONS — Aurora-styled ─────────────────────────
        const ctaY = H * 0.44;
        const ctaConfigs = COMMERCIAL_CONFIG.CTAS || [];
        const ctaGap = 20;
        const ctaW = 170;
        const totalCtaW = ctaConfigs.length * ctaW + (ctaConfigs.length - 1) * ctaGap;
        const ctaStartX = cx - totalCtaW / 2 + ctaW / 2;
        const ctaContainers: GameObjects.Container[] = [];

        ctaConfigs.forEach((cta: any, i: number) => {
            const bx = ctaStartX + i * (ctaW + ctaGap);
            const isPrimary = cta.primary;

            // Aurora-styled button
            const btnG = this.add.graphics();
            const brand = aurora.getBrandColors('slate');
            const btnColor = isPrimary ? brand.primary : aurora.getSurface();
            const btnBorder = isPrimary ? brand.accent : aurora.getBorderColor();
            btnG.fillStyle(btnColor, isPrimary ? 0.2 : 0.1);
            btnG.fillRoundedRect(-ctaW / 2, -20, ctaW, 40, 20);
            btnG.lineStyle(1, btnBorder, isPrimary ? 0.6 : 0.3);
            btnG.strokeRoundedRect(-ctaW / 2, -20, ctaW, 40, 20);

            const label = this.add.text(0, 0, cta.label || 'Action', {
                fontFamily: FONTS.MONO,
                fontSize: '14px',
                fontStyle: WEIGHT.SEMIBOLD,
                color: isPrimary ? hexToCSS(brand.primary) : aurora.getTextPrimary(),
                letterSpacing: 1,
                shadow: {
                    offsetX: 0, offsetY: 0, blur: 6,
                    color: isPrimary ? hexToCSS(brand.primary) : 'rgba(255,255,255,0.15)',
                    fill: true, stroke: false,
                },
            }).setOrigin(0.5);

            const hitArea = this.add.rectangle(0, 0, ctaW, 40, 0xffffff, 0)
                .setInteractive({ useHandCursor: true });

            hitArea.on('pointerdown', () => {
                if (cta.url) {
                    window.open(cta.url, '_blank');
                } else if (cta.scene) {
                    // Sync with NavBar if possible
                    if (cta.scene === 'DashboardScene') {
                        this.game.events.emit('nav-switch', 5); // 5 = Dashboard
                    } else if (cta.scene === 'LearnScene') {
                        this.game.events.emit('nav-switch', 9); // 9 = Learn
                    } else {
                        // Fallback for non-nav scenes
                        this.scene.start(cta.scene);
                    }
                }
            });

            const container = this.add.container(bx, ctaY, [btnG, label, hitArea]);
            ctaContainers.push(container);
        });

        // ── BRAND SUBSYSTEM SHOWCASE ────────────────────────────
        // 6 animated brand logos in a row — shows the entire Aurora ecosystem
        this.brandLogos = AuroraLogoRenderer.createBrandRow(
            this, cx, H * 0.62, Math.min(160, (W - 80) / 6), Math.max(0.7, W / 2200),
        );
        this.brandLogos.forEach((logo, i) => {
            logo.container.setAlpha(0);
            this.tweens.add({
                targets: logo.container,
                alpha: 1, duration: 600,
                delay: 1800 + i * 100,
                ease: 'Cubic.easeOut',
            });
        });

        // ── ENGINEERING SECTION LABEL (lit) ─────────────────────
        const sectionLabel = this.add.text(cx, H * 0.52, '─── INTEGRATED SUBSYSTEMS ───', {
            fontFamily: FONTS.MONO,
            fontSize: '12px',
            fontStyle: WEIGHT.MEDIUM,
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
            letterSpacing: 4,
            shadow: {
                offsetX: 0, offsetY: 0, blur: 8,
                color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
                fill: true, stroke: false,
            },
        }).setOrigin(0.5).setAlpha(0.5);
        this.parallax.register(sectionLabel, 0.04);

        // ── LIVE STATUS BAR ─────────────────────────────────────
        this.statusText = this.add.text(cx, H * 0.82, '', {
            fontFamily: FONTS.MONO,
            fontSize: '13px',
            color: aurora.getTextSecondary(),
            align: 'center',
        }).setOrigin(0.5).setAlpha(0);

        // ── VERSION BADGE ───────────────────────────────────────
        this.add.text(W - 20, H - 20, `v${LANDING_CONFIG.VERSION}  ·  AURORA`, {
            fontFamily: FONTS.MONO,
            fontSize: '9px',
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
            letterSpacing: 1,
            shadow: {
                offsetX: 0, offsetY: 0, blur: 8,
                color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
                fill: true, stroke: false,
            },
        }).setOrigin(1, 1).setAlpha(0.3);

        // ── AMBIENT AURORA PARTICLES ────────────────────────────
        this.initParticles(W, H);

        // ═══ ANIMATION SEQUENCE ════════════════════════════════════

        // 1. Hero logo already fading in (0-1200ms)

        // 2. Headline (Brand Logo fade in) (800ms)
        this.time.delayedCall(800, () => {
            // headline.setText(COMMERCIAL_CONFIG.HEADLINE || 'AI Agent Orchestration Platform');
            // this.tweens.add({ targets: headline, alpha: 1, duration: 800, ease: 'Sine.easeOut' });
            this.tweens.add({ targets: brandLogo, alpha: 1, duration: 800, ease: 'Sine.easeOut' });
        });

        // 3. Subheadline (1200ms)
        this.time.delayedCall(1200, () => {
            subheadline.setText(
                COMMERCIAL_CONFIG.SUBHEADLINE ||
                'HARDWARE · SOFTWARE · TOKENWARE'
            );
            this.tweens.add({ targets: subheadline, alpha: 0.85, duration: 800, ease: 'Sine.easeOut' });
        });

        // 4. CTAs (1600ms)
        ctaContainers.forEach((c, i) => {
            c.setAlpha(0).setScale(0.9);
            this.tweens.add({
                targets: c, alpha: 1, scaleX: 1, scaleY: 1,
                duration: 500, delay: 1600 + i * 80,
                ease: 'Cubic.easeOut',
            });
        });

        // 5. Brand logos (1800ms) — already scheduled above

        // 6. Status bar (3000ms)
        this.fetchStatus().then(() => {
            this.time.delayedCall(3000, () => {
                if (this.statusText) {
                    this.tweens.add({ targets: this.statusText, alpha: 0.5, duration: 600 });
                }
            });
        });
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;

        // Parallax mouse-follow depth
        this.parallax.update();

        // ── Update animated hero logo ──
        this.heroLogo?.update(this.elapsed);

        // ── Update all brand logos ──
        for (const logo of this.brandLogos) {
            logo.update(this.elapsed);
        }

        // ── Aurora particles ──
        if (this.particleGraphics) {
            this.particleGraphics.clear();
            for (const p of this.particles) {
                p.x += p.vx;
                p.y += p.vy;
                const alpha = 0.12 + Math.sin(this.elapsed + p.x * 0.01) * 0.08;

                const { width, height } = this.scale;
                if (p.x < -10) p.x = width + 10;
                if (p.x > width + 10) p.x = -10;
                if (p.y < -10) p.y = height + 10;
                if (p.y > height + 10) p.y = -10;

                // Full-spectrum aurora color
                const hsl = sampleAurora(p.huePos + this.elapsed * 0.01);
                const color = hslToHex(hsl);

                this.particleGraphics.fillStyle(color, alpha);
                this.particleGraphics.fillCircle(p.x, p.y, p.size);
            }
        }

        // ── Status blink ──
        if (this.statusData && this.statusText && this.statusText.alpha > 0) {
            const blink = Math.floor(this.elapsed * 2) % 2 === 0;
            const dot = blink ? '●' : '○';
            const color = this.statusData.mode === 'NORMAL' ? '#22C55E' : '#D4A054';
            this.statusText.setText(
                `${dot} ${this.statusData.system} | ` +
                `${this.statusData.agents} agents | ` +
                `${this.statusData.gpus} GPUs | ` +
                `${this.statusData.models} models`
            );
            this.statusText.setColor(color);
        }
    }

    // ── AMBIENT PARTICLES ──────────────────────────────────────
    private initParticles(width: number, height: number): void {
        this.particles.length = 0; // Clear from previous restart
        this.particleGraphics = this.add.graphics();
        for (let i = 0; i < 50; i++) {
            this.particles.push({
                x: Math.random() * width,
                y: Math.random() * height,
                vx: (Math.random() - 0.5) * 0.3,
                vy: (Math.random() - 0.5) * 0.2,
                size: 1 + Math.random() * 2,
                huePos: Math.random(), // random aurora spectrum position
            });
        }
    }

    // ── LIVE STATUS FETCH ──────────────────────────────────────
    private async fetchStatus(): Promise<void> {
        // Only fetch from localhost when running locally — never on GH Pages
        if (!isLocalDev()) {
            this.statusData = { system: 'operational', agents: 8, gpus: 2, models: 11, mode: 'NORMAL' };
            return;
        }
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
            this.statusData = {
                system: 'operational', agents: 8, gpus: 2, models: 11, mode: 'NORMAL',
            };
        }
    }
}
