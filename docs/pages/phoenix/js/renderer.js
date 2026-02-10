/**
 * Project Dragon Renderer
 * Handles Canvas 2.5D rendering with "Blueprint" aesthetic.
 */
class ProjectDragonRenderer {
    constructor(canvas, config) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d', { alpha: false });
        this.config = config || {};

        this.width = 0;
        this.height = 0;

        // Asset Colors
        this.col = {
            bg: '#0D1B2A',
            grid: '#1B3A4B',
            accent: '#98C1D9',
            node: '#E0FBFC',
            alert: '#FF4B4B'
        };

        this.init();
    }

    init() {
        this.resize();
        window.addEventListener('resize', () => this.resize());
    }

    resize() {
        this.width = window.innerWidth;
        this.height = window.innerHeight;
        this.canvas.width = this.width;
        this.canvas.height = this.height;
        this.ctx.imageSmoothingEnabled = false;
    }

    // World X -> Screen X
    applyCamera(x, state) {
        return x - state.camera.x;
    }

    render(state) {
        // Clear
        this.ctx.fillStyle = this.col.bg;
        this.ctx.fillRect(0, 0, this.width, this.height);

        // 1. Background Layers
        this.drawGrid(state.camera.x * 0.5, 0.5, this.col.grid); // Far
        this.drawGrid(state.camera.x * 1.0, 1.0, this.col.grid); // Near

        // 2. Level Geometry
        this.ctx.strokeStyle = this.col.accent;
        this.ctx.lineWidth = 2;
        this.ctx.beginPath();
        this.ctx.moveTo(0, this.height - 100);
        this.ctx.lineTo(this.width, this.height - 100);
        this.ctx.stroke();

        if (state.hazards) {
            this.drawHazards(state.hazards, state);
        }

        // 3. Entities
        if (state.player) {
            this.drawPlayer(state.player, state);
        }

        // 4. Foreground / UI Effects
        this.drawParticles(state.particles, state);

        // Victory Line
        if (state.victoryX) {
            this.drawVictoryLine(state);
        }

        // Glitch Overlay if Dead
        if (state.player && state.player.dead) {
            this.drawGlitchEffect();
        }
    }

    drawGlitchEffect() {
        const w = this.width;
        const h = this.height;

        // Random slices
        for (let i = 0; i < 5; i++) {
            const y = Math.random() * h;
            const hSlice = Math.random() * 50;

            // Colored bands
            this.ctx.fillStyle = `rgba(${Math.random() > 0.5 ? 255 : 0}, ${Math.random() * 50}, ${Math.random() * 255}, 0.2)`;
            this.ctx.fillRect(0, y, w, hSlice);

            // Lines
            this.ctx.fillStyle = `rgba(255, 0, 255, 0.5)`;
            this.ctx.fillRect(Math.random() * w, Math.random() * h, 100, 2);
        }
    }

    drawVictoryLine(state) {
        const vx = this.applyCamera(state.victoryX, state);
        const y = this.height - 100;

        this.ctx.strokeStyle = '#FFD700'; // Gold
        this.ctx.lineWidth = 4;
        this.ctx.beginPath();
        this.ctx.moveTo(vx, y);
        this.ctx.lineTo(vx, y - 200);
        this.ctx.stroke();

        // TEXT
        this.ctx.fillStyle = '#FFD700';
        this.ctx.font = '20px monospace';
        this.ctx.fillText("GOAL", vx - 20, y - 210);
    }

    drawHazards(hazards, state) {
        for (const h of hazards) {
            const x = this.applyCamera(h.x, state);
            const y = this.height - 100 - h.y - h.h;

            this.ctx.fillStyle = this.col.alert;
            this.ctx.strokeStyle = this.col.alert;
            this.ctx.lineWidth = 2;

            if (h.type === 'spike') {
                this.ctx.beginPath();
                this.ctx.moveTo(x, y + h.h);
                this.ctx.lineTo(x + h.w / 2, y);
                this.ctx.lineTo(x + h.w, y + h.h);
                this.ctx.closePath();
                this.ctx.stroke();
            } else if (h.type === 'lava') {
                this.ctx.fillStyle = '#FF4B4B';
                this.ctx.fillRect(x, y + h.h - 10, h.w, 10);
            } else if (h.type === 'mine') {
                this.ctx.beginPath();
                this.ctx.arc(x + h.w / 2, y + h.h / 2, h.w / 2, 0, Math.PI * 2);
                this.ctx.stroke();
                this.ctx.beginPath();
                this.ctx.arc(x + h.w / 2, y + h.h / 2, 4, 0, Math.PI * 2);
                this.ctx.fill();
            }
        }
    }

    drawGrid(offsetX, scale, color) {
        const gridSize = 50 * scale;
        const w = this.width;
        const h = this.height;

        this.ctx.strokeStyle = color;
        this.ctx.lineWidth = 1 * scale;
        this.ctx.globalAlpha = 0.3 * scale;

        const xStart = -(offsetX % gridSize);

        this.ctx.beginPath();
        for (let x = xStart; x < w; x += gridSize) {
            this.ctx.moveTo(x, 0);
            this.ctx.lineTo(x, h);
        }
        for (let y = 0; y < h; y += gridSize) {
            this.ctx.moveTo(0, y);
            this.ctx.lineTo(w, y);
        }
        this.ctx.stroke();
        this.ctx.globalAlpha = 1.0;
    }

    drawPlayer(player, state) {
        const x = this.applyCamera(player.x, state);
        const y = this.height - 100 - player.y;

        // Jitter if dead
        const jitterX = player.dead ? (Math.random() - 0.5) * 10 : 0;
        const jitterY = player.dead ? (Math.random() - 0.5) * 10 : 0;

        this.ctx.strokeStyle = player.dead ? this.col.alert : this.col.node;
        this.ctx.fillStyle = this.col.bg;
        this.ctx.lineWidth = 2;

        this.ctx.beginPath();
        this.ctx.arc(x + jitterX, y - 20 + jitterY, 20, 0, Math.PI * 2);
        this.ctx.fill();
        this.ctx.stroke();

        this.ctx.beginPath();
        this.ctx.moveTo(x - 20 + jitterX, y - 20 + jitterY);
        this.ctx.lineTo(x + 20 + jitterX, y - 20 + jitterY);
        this.ctx.moveTo(x + jitterX, y - 40 + jitterY);
        this.ctx.lineTo(x + jitterX, y + jitterY);
        this.ctx.stroke();
    }

    drawParticles(particles, state) {
        if (!particles) return;

        for (const p of particles) {
            const x = this.applyCamera(p.x, state);
            const y = this.height - 100 - p.y;

            if (p.type === 'glitch') {
                // Pixelated glitch blocks
                this.ctx.fillStyle = `hsl(${Math.random() * 360}, 100%, 50%)`;
                this.ctx.fillRect(x, y, Math.random() * 15, Math.random() * 5);
            } else {
                // Dust/Sparks
                this.ctx.fillStyle = this.col.node;
                this.ctx.globalAlpha = Math.max(0, p.life);
                this.ctx.fillRect(x, y, 3, 3);
                this.ctx.globalAlpha = 1.0;
            }
        }
    }
}
