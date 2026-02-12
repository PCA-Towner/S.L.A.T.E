// Modified: 2026-02-11T21:40:00-05:00 | Author: Gemini (Antigravity) | Change: Boot into HeroScene (commercial landing) instead of DashboardScene
// Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Boot scene — launches Dashboard + NavBar as primary UI (replaces landing flow)
// NOTE: All AIs modifying this file must add a dated comment.
import { Scene } from 'phaser';
// Modified: 2026-02-11T23:35:00-05:00 | Author: Gemini (Antigravity) | Change: Remove unused SLATE_TOKENS import — Aurora unified theme

export class BootScene extends Scene {
    constructor() {
        super('BootScene');
    }

    create(): void {
        // Generate procedural textures — no external assets needed
        this.generateParticleTexture();
        this.generateNodeTexture();
        this.generateRingTexture();
        this.generateGlowTexture();

        // Launch commercial-first UI: background + hero landing + persistent nav bar
        this.scene.start('BackgroundScene');
        this.scene.launch('HeroScene');
        this.scene.launch('NavBarScene');
    }

    private generateParticleTexture(): void {
        const g = this.make.graphics({ x: 0, y: 0 });
        g.fillStyle(0xffffff, 1);
        g.fillCircle(4, 4, 4);
        g.generateTexture('particle', 8, 8);
        g.destroy();
    }

    private generateNodeTexture(): void {
        const g = this.make.graphics({ x: 0, y: 0 });
        // Filled circle
        g.fillStyle(0xffffff, 1);
        g.fillCircle(24, 24, 20);
        g.generateTexture('node', 48, 48);
        g.destroy();
    }

    private generateRingTexture(): void {
        const g = this.make.graphics({ x: 0, y: 0 });
        g.lineStyle(2, 0xffffff, 0.6);
        g.strokeCircle(32, 32, 28);
        g.generateTexture('ring', 64, 64);
        g.destroy();
    }

    private generateGlowTexture(): void {
        const size = 128;
        const canvas = document.createElement('canvas');
        canvas.width = size;
        canvas.height = size;
        const ctx = canvas.getContext('2d')!;
        const gradient = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
        gradient.addColorStop(0, 'rgba(152, 193, 217, 0.3)');
        gradient.addColorStop(0.5, 'rgba(152, 193, 217, 0.08)');
        gradient.addColorStop(1, 'rgba(152, 193, 217, 0)');
        ctx.fillStyle = gradient;
        ctx.fillRect(0, 0, size, size);
        this.textures.addCanvas('glow', canvas);
    }
}
