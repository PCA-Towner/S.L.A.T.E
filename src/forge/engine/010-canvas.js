/**
 * FORGE Canvas — 2.5D Parallax Renderer
 * 3 depth layers: background (fog/architecture), midground (walls/floor), foreground (entities)
 * Pixel-perfect rendering with SLATE blueprint grid as dungeon floor
 */

FORGE.Canvas = (function() {
    'use strict';

    function Canvas(canvasId) {
        this.el = document.getElementById(canvasId);
        this.ctx = this.el.getContext('2d');

        // Internal resolution (pixel-art native)
        this.width = 256;
        this.height = 192;

        // Viewport for scrolling
        this.camera = { x: 0, y: 0 };

        // Screen shake
        this._shake = { intensity: 0, duration: 0, timer: 0 };

        // Flash effect
        this._flash = { color: '', alpha: 0, duration: 0, timer: 0 };

        // Parallax layers
        this._layers = [
            { speed: 0.2, objects: [] },  // Background (distant fog, architecture)
            { speed: 0.6, objects: [] },  // Midground (walls, floor)
            { speed: 1.0, objects: [] },  // Foreground (player, enemies, items)
        ];

        this._init();
    }

    Canvas.prototype._init = function() {
        this.el.width = this.width;
        this.el.height = this.height;
        this.ctx.imageSmoothingEnabled = false;
        this._resize();
        window.addEventListener('resize', this._resize.bind(this));
    };

    Canvas.prototype._resize = function() {
        // Scale canvas to fill viewport while maintaining aspect ratio
        var aspect = this.width / this.height;
        var ww = window.innerWidth;
        var wh = window.innerHeight;
        var scale;

        if (ww / wh > aspect) {
            scale = wh / this.height;
        } else {
            scale = ww / this.width;
        }

        // Use integer scaling for pixel-perfect rendering
        scale = Math.max(1, Math.floor(scale));

        this.el.style.width = (this.width * scale) + 'px';
        this.el.style.height = (this.height * scale) + 'px';
        this.el.style.position = 'absolute';
        this.el.style.left = ((ww - this.width * scale) / 2) + 'px';
        this.el.style.top = ((wh - this.height * scale) / 2) + 'px';
        this.scale = scale;
    };

    Canvas.prototype.clear = function() {
        this.ctx.fillStyle = FORGE.TOKENS.BLUEPRINT_BG;
        this.ctx.fillRect(0, 0, this.width, this.height);
    };

    /**
     * Draw a blueprint grid pattern (dungeon floor).
     */
    Canvas.prototype.drawGrid = function(offsetX, offsetY) {
        var ctx = this.ctx;
        var size = FORGE.TILE_SIZE;
        ctx.strokeStyle = FORGE.TOKENS.BLUEPRINT_GRID;
        ctx.lineWidth = 0.5;
        ctx.globalAlpha = 0.3;

        var startX = -(offsetX % size);
        var startY = -(offsetY % size);

        for (var x = startX; x < this.width; x += size) {
            ctx.beginPath();
            ctx.moveTo(Math.floor(x) + 0.5, 0);
            ctx.lineTo(Math.floor(x) + 0.5, this.height);
            ctx.stroke();
        }
        for (var y = startY; y < this.height; y += size) {
            ctx.beginPath();
            ctx.moveTo(0, Math.floor(y) + 0.5);
            ctx.lineTo(this.width, Math.floor(y) + 0.5);
            ctx.stroke();
        }
        ctx.globalAlpha = 1;
    };

    /**
     * Draw a sprite from pixel data.
     * @param {ImageData|HTMLCanvasElement} sprite - Sprite source
     * @param {number} x - World X position
     * @param {number} y - World Y position
     * @param {boolean} flipX - Mirror horizontally
     */
    Canvas.prototype.drawSprite = function(sprite, x, y, flipX) {
        if (!sprite) return;
        var ctx = this.ctx;
        var sx = Math.floor(x - this.camera.x);
        var sy = Math.floor(y - this.camera.y);

        if (flipX) {
            ctx.save();
            ctx.translate(sx + sprite.width, sy);
            ctx.scale(-1, 1);
            ctx.drawImage(sprite, 0, 0);
            ctx.restore();
        } else {
            ctx.drawImage(sprite, sx, sy);
        }
    };

    /**
     * Draw a tilemap layer.
     * @param {Array<Array<number>>} map - 2D tile index array
     * @param {object} tileset - Tileset with drawTile(ctx, id, x, y) method
     */
    Canvas.prototype.drawTilemap = function(map, tileset) {
        if (!map || !tileset) return;
        var size = FORGE.TILE_SIZE;
        var startCol = Math.floor(this.camera.x / size);
        var startRow = Math.floor(this.camera.y / size);
        var endCol = startCol + Math.ceil(this.width / size) + 1;
        var endRow = startRow + Math.ceil(this.height / size) + 1;

        for (var row = startRow; row < endRow && row < map.length; row++) {
            if (row < 0) continue;
            for (var col = startCol; col < endCol && col < map[row].length; col++) {
                if (col < 0) continue;
                var tileId = map[row][col];
                if (tileId > 0) {
                    var px = Math.floor(col * size - this.camera.x);
                    var py = Math.floor(row * size - this.camera.y);
                    tileset.drawTile(this.ctx, tileId, px, py, size);
                }
            }
        }
    };

    /**
     * Draw text with SLATE styling.
     */
    Canvas.prototype.drawText = function(text, x, y, options) {
        var ctx = this.ctx;
        var opts = options || {};
        ctx.font = (opts.size || 8) + 'px monospace';
        ctx.fillStyle = opts.color || FORGE.TOKENS.ON_SURFACE;
        ctx.textAlign = opts.align || 'left';
        ctx.textBaseline = opts.baseline || 'top';

        if (opts.shadow) {
            ctx.fillStyle = 'rgba(0,0,0,0.5)';
            ctx.fillText(text, x + 1, y + 1);
            ctx.fillStyle = opts.color || FORGE.TOKENS.ON_SURFACE;
        }
        ctx.fillText(text, x, y);
    };

    /**
     * Draw a filled rectangle with optional glassmorphism.
     */
    Canvas.prototype.drawPanel = function(x, y, w, h, options) {
        var ctx = this.ctx;
        var opts = options || {};

        // Background
        ctx.globalAlpha = opts.alpha || 0.75;
        ctx.fillStyle = opts.bg || FORGE.TOKENS.SURFACE_ELEVATED;
        ctx.fillRect(Math.floor(x), Math.floor(y), w, h);
        ctx.globalAlpha = 1;

        // Border
        ctx.strokeStyle = opts.border || FORGE.TOKENS.PRIMARY;
        ctx.lineWidth = 1;
        ctx.strokeRect(Math.floor(x) + 0.5, Math.floor(y) + 0.5, w - 1, h - 1);
    };

    /**
     * Trigger screen shake.
     */
    Canvas.prototype.shake = function(intensity, durationMs) {
        this._shake.intensity = intensity || 3;
        this._shake.duration = durationMs || 200;
        this._shake.timer = 0;
    };

    /**
     * Trigger full-screen flash.
     */
    Canvas.prototype.flash = function(color, durationMs) {
        this._flash.color = color || '#FFFFFF';
        this._flash.alpha = 1;
        this._flash.duration = durationMs || 300;
        this._flash.timer = 0;
    };

    /**
     * Update effects (call each frame with dt in ms).
     */
    Canvas.prototype.updateEffects = function(dt) {
        // Shake
        if (this._shake.timer < this._shake.duration) {
            this._shake.timer += dt;
            var i = this._shake.intensity * (1 - this._shake.timer / this._shake.duration);
            this.camera.x += (Math.random() - 0.5) * i;
            this.camera.y += (Math.random() - 0.5) * i;
        }

        // Flash
        if (this._flash.alpha > 0) {
            this._flash.timer += dt;
            this._flash.alpha = Math.max(0, 1 - this._flash.timer / this._flash.duration);
        }
    };

    /**
     * Draw flash overlay (call after all other rendering).
     */
    Canvas.prototype.drawFlash = function() {
        if (this._flash.alpha > 0) {
            this.ctx.globalAlpha = this._flash.alpha;
            this.ctx.fillStyle = this._flash.color;
            this.ctx.fillRect(0, 0, this.width, this.height);
            this.ctx.globalAlpha = 1;
        }
    };

    /**
     * Draw Turner-style atmospheric fog gradient.
     * @param {number} opacity - Fog density (0-1)
     * @param {string} color - Fog tint color
     */
    Canvas.prototype.drawFog = function(opacity, color) {
        var ctx = this.ctx;
        var gradient = ctx.createLinearGradient(0, 0, 0, this.height);
        var fogColor = color || FORGE.TOKENS.BLUEPRINT_ACCENT;

        gradient.addColorStop(0, fogColor);
        gradient.addColorStop(0.4, 'transparent');
        gradient.addColorStop(0.7, 'transparent');
        gradient.addColorStop(1, fogColor);

        ctx.globalAlpha = opacity || 0.15;
        ctx.fillStyle = gradient;
        ctx.fillRect(0, 0, this.width, this.height);
        ctx.globalAlpha = 1;
    };

    return Canvas;
})();
