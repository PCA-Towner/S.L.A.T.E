/**
 * FORGE Effects — Particle system, fog, sfumato dithering, screen effects
 * Turner-style atmospheric fog layers
 * Da Vinci sfumato pixel dithering for transitions
 */

FORGE.Effects = (function() {
    'use strict';

    function Effects() {
        this.particles = [];
        this._maxParticles = 100;
    }

    /**
     * Spawn a particle.
     * @param {'spark'|'smoke'|'heal'|'blood'|'fire'|'coin'|'xp'|'text'} type
     * @param {number} x - World X
     * @param {number} y - World Y
     * @param {object} config - { color, text, speed, count }
     */
    Effects.prototype.spawn = function(type, x, y, config) {
        config = config || {};
        var count = config.count || 1;

        for (var i = 0; i < count; i++) {
            if (this.particles.length >= this._maxParticles) {
                this.particles.shift();
            }

            var p = {
                type: type,
                x: x + (Math.random() - 0.5) * 4,
                y: y + (Math.random() - 0.5) * 4,
                vx: (Math.random() - 0.5) * (config.speed || 1),
                vy: -(Math.random() * (config.speed || 1)),
                life: 1.0,
                decay: config.decay || 0.02,
                size: config.size || 2,
                color: config.color || FORGE.Palette.GOLD,
                text: config.text || '',
            };

            switch (type) {
                case 'spark':
                    p.color = FORGE.Palette.GOLD;
                    p.vx = (Math.random() - 0.5) * 2;
                    p.vy = -Math.random() * 2;
                    p.decay = 0.04;
                    p.size = 1;
                    break;
                case 'smoke':
                    p.color = FORGE.Palette.STONE;
                    p.vy = -0.3;
                    p.vx = (Math.random() - 0.5) * 0.3;
                    p.decay = 0.01;
                    p.size = 3;
                    break;
                case 'heal':
                    p.color = FORGE.Palette.HEAL_GREEN;
                    p.vy = -1;
                    p.decay = 0.03;
                    p.size = 2;
                    break;
                case 'blood':
                    p.color = FORGE.Palette.BLOOD;
                    p.vx = (Math.random() - 0.5) * 3;
                    p.vy = -Math.random() * 2;
                    p.decay = 0.03;
                    p.size = 2;
                    break;
                case 'fire':
                    p.color = Math.random() > 0.5 ? FORGE.Palette.COPPER_LIGHT : FORGE.Palette.GOLD;
                    p.vy = -1 - Math.random();
                    p.vx = (Math.random() - 0.5) * 0.5;
                    p.decay = 0.03;
                    p.size = 2;
                    break;
                case 'coin':
                    p.color = FORGE.Palette.GOLD;
                    p.vy = -2;
                    p.decay = 0.025;
                    p.size = 3;
                    break;
                case 'xp':
                    p.color = FORGE.Palette.FOG_BLUE;
                    p.vy = -1.5;
                    p.decay = 0.02;
                    p.size = 2;
                    break;
                case 'text':
                    p.vy = -0.8;
                    p.decay = 0.015;
                    p.size = 0; // Text size handled separately
                    break;
            }

            this.particles.push(p);
        }
    };

    /**
     * Spawn floating damage/heal text.
     */
    Effects.prototype.spawnText = function(x, y, text, color) {
        this.spawn('text', x, y, {
            text: text,
            color: color || FORGE.Palette.PARCHMENT,
            speed: 0.8,
            decay: 0.015,
        });
    };

    /**
     * Update all particles.
     * @param {number} dt - Delta time in ms
     */
    Effects.prototype.update = function(dt) {
        var factor = dt / 16.67; // Normalize to 60fps
        for (var i = this.particles.length - 1; i >= 0; i--) {
            var p = this.particles[i];
            p.x += p.vx * factor;
            p.y += p.vy * factor;
            p.life -= p.decay * factor;

            // Gravity for some types
            if (p.type === 'blood' || p.type === 'spark') {
                p.vy += 0.05 * factor;
            }

            if (p.life <= 0) {
                this.particles.splice(i, 1);
            }
        }
    };

    /**
     * Draw all particles.
     * @param {CanvasRenderingContext2D} ctx
     * @param {object} camera - { x, y }
     */
    Effects.prototype.draw = function(ctx, camera) {
        for (var i = 0; i < this.particles.length; i++) {
            var p = this.particles[i];
            var sx = Math.floor(p.x - camera.x);
            var sy = Math.floor(p.y - camera.y);

            ctx.globalAlpha = p.life;

            if (p.type === 'text') {
                ctx.font = '7px monospace';
                ctx.fillStyle = p.color;
                ctx.textAlign = 'center';
                ctx.fillText(p.text, sx, sy);
            } else {
                ctx.fillStyle = p.color;
                ctx.fillRect(sx, sy, p.size, p.size);
            }
        }
        ctx.globalAlpha = 1;
    };

    /**
     * Draw Turner-style atmospheric fog.
     * Multiple layers for depth effect.
     * @param {CanvasRenderingContext2D} ctx
     * @param {number} width
     * @param {number} height
     * @param {number} intensity - 0-1
     * @param {number} time - Animation time in ms
     */
    Effects.prototype.drawTurnerFog = function(ctx, width, height, intensity, time) {
        if (intensity <= 0) return;

        var t = (time || 0) / 5000;

        // Bottom fog layer
        ctx.globalAlpha = intensity * 0.3;
        var gradient = ctx.createLinearGradient(0, height * 0.6, 0, height);
        gradient.addColorStop(0, 'transparent');
        gradient.addColorStop(1, FORGE.Palette.FOG_BLUE);
        ctx.fillStyle = gradient;
        ctx.fillRect(0, 0, width, height);

        // Top atmospheric haze
        ctx.globalAlpha = intensity * 0.15;
        var topGrad = ctx.createLinearGradient(0, 0, 0, height * 0.3);
        topGrad.addColorStop(0, FORGE.Palette.FOG_BLUE);
        topGrad.addColorStop(1, 'transparent');
        ctx.fillStyle = topGrad;
        ctx.fillRect(0, 0, width, height);

        // Drifting fog wisps (simple sine movement)
        ctx.globalAlpha = intensity * 0.08;
        ctx.fillStyle = FORGE.Palette.PARCHMENT;
        for (var i = 0; i < 3; i++) {
            var fogY = height * (0.5 + i * 0.15) + Math.sin(t + i) * 5;
            ctx.fillRect(0, Math.floor(fogY), width, 2);
        }

        ctx.globalAlpha = 1;
    };

    return Effects;
})();
