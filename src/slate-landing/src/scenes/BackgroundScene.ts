// Modified: 2026-02-11T22:00:00Z | Author: COPILOT | Change: Animated blueprint grid + floating particles background
import { Scene } from 'phaser';
import { SLATE_TOKENS, LANDING_CONFIG } from '../config';

interface Particle {
    sprite: Phaser.GameObjects.Image;
    vx: number;
    vy: number;
    baseAlpha: number;
    pulseSpeed: number;
    pulseOffset: number;
}

export class BackgroundScene extends Scene {
    private particles: Particle[] = [];
    private gridGraphics!: Phaser.GameObjects.Graphics;
    private elapsed = 0;

    constructor() {
        super('BackgroundScene');
    }

    create(): void {
        const { width, height } = this.scale;

        // Animated grid
        this.gridGraphics = this.add.graphics();
        this.drawGrid(width, height, 0);

        // Floating particles
        for (let i = 0; i < LANDING_CONFIG.PARTICLE_COUNT; i++) {
            const x = Phaser.Math.Between(0, width);
            const y = Phaser.Math.Between(0, height);
            const size = Phaser.Math.FloatBetween(0.3, 1.2);
            const alpha = Phaser.Math.FloatBetween(0.1, 0.4);

            const sprite = this.add.image(x, y, 'particle')
                .setScale(size)
                .setAlpha(alpha)
                .setTint(SLATE_TOKENS.PARTICLE_GLOW);

            this.particles.push({
                sprite,
                vx: Phaser.Math.FloatBetween(-0.3, 0.3),
                vy: Phaser.Math.FloatBetween(-0.2, 0.2),
                baseAlpha: alpha,
                pulseSpeed: Phaser.Math.FloatBetween(0.5, 2.0),
                pulseOffset: Phaser.Math.FloatBetween(0, Math.PI * 2),
            });
        }

        // Resize handler
        this.scale.on('resize', (gameSize: Phaser.Structs.Size) => {
            this.drawGrid(gameSize.width, gameSize.height, this.elapsed);
        });
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;
        const { width, height } = this.scale;

        // Animate grid drift
        this.drawGrid(width, height, this.elapsed);

        // Animate particles
        for (const p of this.particles) {
            p.sprite.x += p.vx;
            p.sprite.y += p.vy;

            // Pulse alpha
            const pulse = Math.sin(this.elapsed * p.pulseSpeed + p.pulseOffset);
            p.sprite.setAlpha(p.baseAlpha + pulse * 0.15);

            // Wrap around screen
            if (p.sprite.x < -10) p.sprite.x = width + 10;
            if (p.sprite.x > width + 10) p.sprite.x = -10;
            if (p.sprite.y < -10) p.sprite.y = height + 10;
            if (p.sprite.y > height + 10) p.sprite.y = -10;
        }
    }

    private drawGrid(w: number, h: number, time: number): void {
        const g = this.gridGraphics;
        g.clear();

        const spacing = LANDING_CONFIG.GRID_SPACING;
        const drift = (time * 8) % spacing;
        const alpha = LANDING_CONFIG.GRID_ALPHA;

        g.lineStyle(1, SLATE_TOKENS.GRID_LINE, alpha);

        // Vertical lines
        for (let x = -spacing + drift; x < w + spacing; x += spacing) {
            g.moveTo(x, 0);
            g.lineTo(x, h);
        }
        // Horizontal lines
        for (let y = -spacing + drift * 0.5; y < h + spacing; y += spacing) {
            g.moveTo(0, y);
            g.lineTo(w, y);
        }

        g.strokePath();
    }
}
