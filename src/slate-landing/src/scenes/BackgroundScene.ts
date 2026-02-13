// Modified: 2026-02-11T22:00:00Z | Author: COPILOT | Change: Animated blueprint grid + floating particles background
// Modified: 2026-02-11T23:15:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora integration — slider-responsive colors, aurora particles, engineering grid
// Modified: 2026-02-12T01:37:00-05:00 | Author: Gemini (Antigravity) | Change: Fix particle duplication on resize — clear + debounce
// NOTE: All AIs modifying this file must add a dated comment.
import { Scene } from 'phaser';
import { aurora, sampleAurora, hslToHex, FIFTH } from '../systems/AuroraTheme';
import { LANDING_CONFIG } from '../config';

interface Particle {
    x: number;
    y: number;
    vx: number;
    vy: number;
    baseAlpha: number;
    pulseSpeed: number;
    pulseOffset: number;
    size: number;
    huePos: number; // position in aurora spectrum
}

export class BackgroundScene extends Scene {
    private particles: Particle[] = [];
    private gridGraphics!: Phaser.GameObjects.Graphics;
    private particleGraphics!: Phaser.GameObjects.Graphics;
    private elapsed = 0;
    private resizeTimer: number | null = null;

    constructor() {
        super('BackgroundScene');
    }

    create(): void {
        const { width, height } = this.scale;

        // *** FIX: Clear particles from previous create() calls (resize restarts) ***
        this.particles.length = 0;

        // Set background color from aurora
        this.cameras.main.setBackgroundColor(aurora.getBackground());

        // Graphics layers
        this.gridGraphics = this.add.graphics();
        this.particleGraphics = this.add.graphics();

        // Floating particles (aurora spectrum)
        for (let i = 0; i < LANDING_CONFIG.PARTICLE_COUNT * 2; i++) { // Double particle count
            this.particles.push({
                x: Phaser.Math.Between(0, width),
                y: Phaser.Math.Between(0, height),
                vx: Phaser.Math.FloatBetween(-0.3, 0.3),
                vy: Phaser.Math.FloatBetween(-0.2, 0.2),
                baseAlpha: Phaser.Math.FloatBetween(0.3, 0.6), // Increased alpha from 0.08-0.3
                pulseSpeed: Phaser.Math.FloatBetween(0.5, 2.0),
                pulseOffset: Phaser.Math.FloatBetween(0, Math.PI * 2),
                size: Phaser.Math.FloatBetween(1.0, 3.0), // Increased size
                huePos: Math.random(),
            });
        }

        // Listen for aurora slider changes from HTML overlay
        const onSlider = (e: Event) => {
            const val = (e as CustomEvent).detail as number;
            aurora.slider = val;
            this.cameras.main.setBackgroundColor(aurora.getBackground());
        };
        window.addEventListener('aurora-slider', onSlider);
        this.events.once('shutdown', () => window.removeEventListener('aurora-slider', onSlider));
        this.events.once('destroy', () => window.removeEventListener('aurora-slider', onSlider));

        // Debounced resize handler — prevents cascade restarts when dragging window
        this.scale.on('resize', () => {
            if (this.resizeTimer !== null) clearTimeout(this.resizeTimer);
            this.resizeTimer = window.setTimeout(() => {
                this.resizeTimer = null;
                this.scene.restart();
            }, 300);
        });
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;
        aurora.tick(delta / 1000);
        const { width, height } = this.scale;

        // ─── Grid (engineering style, aurora-responsive) ───────
        this.drawGrid(width, height);

        // ─── Particles (full-spectrum aurora) ──────────────────
        this.particleGraphics.clear();
        for (const p of this.particles) {
            p.x += p.vx;
            p.y += p.vy;

            // Pulse alpha
            const pulse = Math.sin(this.elapsed * p.pulseSpeed + p.pulseOffset);
            const alpha = p.baseAlpha + pulse * 0.1;

            // Wrap
            if (p.x < -10) p.x = width + 10;
            if (p.x > width + 10) p.x = -10;
            if (p.y < -10) p.y = height + 10;
            if (p.y > height + 10) p.y = -10;

            // Aurora spectrum color (shifts slowly)
            const hsl = sampleAurora(p.huePos + this.elapsed * 0.01);
            const color = hslToHex(hsl);

            // Draw particle
            this.particleGraphics.fillStyle(color, alpha);
            this.particleGraphics.fillCircle(p.x, p.y, p.size);

            // Subtle glow
            this.particleGraphics.fillStyle(color, alpha * 0.15);
            this.particleGraphics.fillCircle(p.x, p.y, p.size * 3);
        }
    }

    private drawGrid(w: number, h: number): void {
        const g = this.gridGraphics;
        g.clear();

        const spacing = LANDING_CONFIG.GRID_SPACING;
        const drift = (this.elapsed * 6) % spacing;
        const gridColor = aurora.getGridColor();
        const gridAlpha = aurora.getGridAlpha();

        g.lineStyle(1, gridColor, gridAlpha);

        // Vertical
        for (let x = -spacing + drift; x < w + spacing; x += spacing) {
            g.moveTo(x, 0);
            g.lineTo(x, h);
        }
        // Horizontal
        for (let y = -spacing + drift * 0.5; y < h + spacing; y += spacing) {
            g.moveTo(0, y);
            g.lineTo(w, y);
        }
        g.strokePath();
    }
}
