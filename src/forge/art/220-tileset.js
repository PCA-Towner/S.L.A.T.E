/**
 * FORGE Tileset — Blueprint-style dungeon tiles
 * Floor uses SLATE blueprint grid, walls use engineering crosshatch
 * Tile IDs: 0=empty, 1=floor, 2=wall_top, 3=wall_side, 4=door, 5=chest, 6=stairs, 7=torch
 */

FORGE.Tileset = (function() {
    'use strict';

    var TILE_CACHE = {};

    function Tileset() {
        this._buildTiles();
    }

    Tileset.prototype._buildTiles = function() {
        var size = FORGE.TILE_SIZE;
        var P = FORGE.Palette;

        // Tile 1: Floor (blueprint grid)
        TILE_CACHE[1] = this._createTile(size, function(ctx, s) {
            ctx.fillStyle = P.DEEP_BLUE;
            ctx.fillRect(0, 0, s, s);
            ctx.strokeStyle = P.BLUEPRINT;
            ctx.lineWidth = 0.5;
            ctx.globalAlpha = 0.4;
            ctx.strokeRect(0.5, 0.5, s - 1, s - 1);
            ctx.globalAlpha = 1;
            // Center dot (blueprint convention)
            ctx.fillStyle = P.BLUEPRINT;
            ctx.fillRect(s / 2, s / 2, 1, 1);
        });

        // Tile 2: Wall top (stone with crosshatch)
        TILE_CACHE[2] = this._createTile(size, function(ctx, s) {
            ctx.fillStyle = P.STONE;
            ctx.fillRect(0, 0, s, s);
            // Engineering crosshatch for material fill
            ctx.strokeStyle = P.PARCHMENT_DIM;
            ctx.lineWidth = 0.5;
            ctx.globalAlpha = 0.3;
            for (var i = 0; i < s; i += 3) {
                ctx.beginPath();
                ctx.moveTo(i, 0);
                ctx.lineTo(0, i);
                ctx.stroke();
                ctx.beginPath();
                ctx.moveTo(i, s);
                ctx.lineTo(s, i);
                ctx.stroke();
            }
            ctx.globalAlpha = 1;
            // Bottom edge highlight
            ctx.fillStyle = P.COPPER_DARK;
            ctx.fillRect(0, s - 1, s, 1);
        });

        // Tile 3: Wall side
        TILE_CACHE[3] = this._createTile(size, function(ctx, s) {
            ctx.fillStyle = '#3D3832';
            ctx.fillRect(0, 0, s, s);
            // Brick pattern
            ctx.strokeStyle = P.PARCHMENT_DIM;
            ctx.lineWidth = 0.5;
            ctx.globalAlpha = 0.2;
            ctx.strokeRect(1, 1, s / 2 - 1, s / 2 - 1);
            ctx.strokeRect(s / 2, s / 2, s / 2 - 1, s / 2 - 1);
            ctx.strokeRect(s / 2, 0, s / 2 - 1, s / 2 - 1);
            ctx.strokeRect(0, s / 2, s / 2 - 1, s / 2 - 1);
            ctx.globalAlpha = 1;
        });

        // Tile 4: Door
        TILE_CACHE[4] = this._createTile(size, function(ctx, s) {
            ctx.fillStyle = P.DEEP_BLUE;
            ctx.fillRect(0, 0, s, s);
            ctx.fillStyle = P.COPPER_DARK;
            ctx.fillRect(2, 0, s - 4, s);
            ctx.fillStyle = P.COPPER;
            ctx.fillRect(3, 1, s - 6, s - 2);
            // Doorknob
            ctx.fillStyle = P.GOLD;
            ctx.fillRect(s - 5, s / 2 - 1, 2, 2);
        });

        // Tile 5: Chest
        TILE_CACHE[5] = this._createTile(size, function(ctx, s) {
            // Floor underneath
            ctx.fillStyle = P.DEEP_BLUE;
            ctx.fillRect(0, 0, s, s);
            // Chest body
            ctx.fillStyle = P.COPPER_DARK;
            ctx.fillRect(2, 6, s - 4, s - 8);
            ctx.fillStyle = P.COPPER;
            ctx.fillRect(3, 7, s - 6, s - 10);
            // Lid
            ctx.fillStyle = P.COPPER_DARK;
            ctx.fillRect(2, 4, s - 4, 3);
            // Lock
            ctx.fillStyle = P.GOLD;
            ctx.fillRect(s / 2 - 1, 8, 2, 2);
        });

        // Tile 6: Stairs down
        TILE_CACHE[6] = this._createTile(size, function(ctx, s) {
            ctx.fillStyle = P.DEEP_BLUE;
            ctx.fillRect(0, 0, s, s);
            // Descending steps
            for (var i = 0; i < 4; i++) {
                var shade = i * 20;
                ctx.fillStyle = 'rgb(' + (60 - shade) + ',' + (50 - shade) + ',' + (45 - shade) + ')';
                ctx.fillRect(i * 2, i * 4, s - i * 4, 4);
            }
        });

        // Tile 7: Torch (on wall)
        TILE_CACHE[7] = this._createTile(size, function(ctx, s) {
            // Wall background
            ctx.fillStyle = P.STONE;
            ctx.fillRect(0, 0, s, s);
            // Torch bracket
            ctx.fillStyle = P.COPPER_DARK;
            ctx.fillRect(s / 2 - 1, 6, 2, 8);
            // Flame
            ctx.fillStyle = P.GOLD;
            ctx.fillRect(s / 2 - 2, 3, 4, 4);
            ctx.fillStyle = P.COPPER_LIGHT;
            ctx.fillRect(s / 2 - 1, 2, 2, 3);
            // Glow
            ctx.globalAlpha = 0.15;
            ctx.fillStyle = P.GOLD;
            ctx.beginPath();
            ctx.arc(s / 2, 4, 6, 0, Math.PI * 2);
            ctx.fill();
            ctx.globalAlpha = 1;
        });
    };

    Tileset.prototype._createTile = function(size, drawFn) {
        var canvas = document.createElement('canvas');
        canvas.width = size;
        canvas.height = size;
        var ctx = canvas.getContext('2d');
        drawFn(ctx, size);
        return canvas;
    };

    /**
     * Draw a tile at position.
     * @param {CanvasRenderingContext2D} ctx
     * @param {number} tileId
     * @param {number} x - Screen X
     * @param {number} y - Screen Y
     * @param {number} size - Tile size
     */
    Tileset.prototype.drawTile = function(ctx, tileId, x, y, size) {
        var tile = TILE_CACHE[tileId];
        if (tile) {
            ctx.drawImage(tile, Math.floor(x), Math.floor(y));
        }
    };

    return Tileset;
})();
