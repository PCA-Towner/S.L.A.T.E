/**
 * FORGE Palette — 16-color Da Vinci/Turner palette
 * Mapped directly from SLATE design tokens (.slate_identity/design-tokens.json)
 * Da Vinci: warm browns, anatomical precision, sfumato gradients
 * Turner: atmospheric blues, fog, dramatic light
 */

FORGE.Palette = {
    // ─── Da Vinci Warm Tones (from SLATE primary) ───────────────────
    COPPER:       '#B85A3C',  // Primary — treasure, highlights, UI accents
    COPPER_LIGHT: '#D4785A',  // Lit surfaces, fire glow
    COPPER_DARK:  '#8B4530',  // Deep shadows, pressed states
    GOLD:         '#D4A054',  // XP, coins, jewel-pending

    // ─── Turner Atmospheric (from SLATE blueprint) ──────────────────
    DEEP_BLUE:    '#0D1B2A',  // Dungeon void, deepest background
    BLUEPRINT:    '#1B3A4B',  // Grid lines, structural elements
    FOG_BLUE:     '#98C1D9',  // Atmospheric fog, distant walls
    STORM_GRAY:   '#5D5D74',  // Cloth, armor, secondary elements

    // ─── Parchment & Text ───────────────────────────────────────────
    PARCHMENT:    '#E7E0D8',  // Primary text, bright surfaces
    PARCHMENT_DIM:'#78716C',  // Secondary text, inactive elements
    INK:          '#0A0A0A',  // True black, deepest shadow

    // ─── Life & Nature ──────────────────────────────────────────────
    HEAL_GREEN:   '#22C55E',  // Health, healing, jewel-active
    NATURE:       '#6B8E23',  // Plants, potions, nature elements
    BLOOD:        '#C47070',  // Damage, fire effects, jewel-error
    SKIN:         '#D4A574',  // Character skin tones

    // ─── Stone & Metal ──────────────────────────────────────────────
    STONE:        '#78716C',  // Dungeon walls, stone surfaces
};

/**
 * Indexed palette for sprite rendering (0-15).
 * Maps index to hex color for programmatic sprite generation.
 */
FORGE.Palette.INDEXED = [
    '#000000',  // 0: Transparent / void
    '#0D1B2A',  // 1: Deep blue (dungeon dark)
    '#1B3A4B',  // 2: Blueprint grid
    '#78716C',  // 3: Stone gray
    '#5D5D74',  // 4: Storm gray (cloth)
    '#8B4530',  // 5: Copper dark
    '#B85A3C',  // 6: Copper
    '#D4785A',  // 7: Copper light
    '#D4A054',  // 8: Gold
    '#D4A574',  // 9: Skin
    '#6B8E23',  // 10: Nature green
    '#22C55E',  // 11: Heal green
    '#C47070',  // 12: Blood/fire red
    '#98C1D9',  // 13: Fog blue
    '#E7E0D8',  // 14: Parchment white
    '#0A0A0A',  // 15: Ink black
];

/**
 * Create a canvas from indexed pixel data.
 * @param {number[][]} pixels - 2D array of palette indices
 * @param {number} scale - Pixel scale (default 1)
 * @returns {HTMLCanvasElement}
 */
FORGE.Palette.createSprite = function(pixels, scale) {
    scale = scale || 1;
    var h = pixels.length;
    var w = pixels[0].length;
    var canvas = document.createElement('canvas');
    canvas.width = w * scale;
    canvas.height = h * scale;
    var ctx = canvas.getContext('2d');

    for (var y = 0; y < h; y++) {
        for (var x = 0; x < w; x++) {
            var idx = pixels[y][x];
            if (idx === 0) continue; // Transparent
            ctx.fillStyle = FORGE.Palette.INDEXED[idx];
            ctx.fillRect(x * scale, y * scale, scale, scale);
        }
    }
    return canvas;
};

/**
 * Apply Da Vinci sfumato dithering between two colors.
 * Returns a canvas with a dithered gradient effect.
 * @param {number} width
 * @param {number} height
 * @param {string} color1 - Start color hex
 * @param {string} color2 - End color hex
 * @param {string} direction - 'horizontal' or 'vertical'
 * @returns {HTMLCanvasElement}
 */
FORGE.Palette.sfumatoDither = function(width, height, color1, color2, direction) {
    var canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    var ctx = canvas.getContext('2d');

    var isHoriz = direction === 'horizontal';
    var len = isHoriz ? width : height;

    for (var i = 0; i < len; i++) {
        var t = i / len;
        // Dither: use random threshold for pixel-art feel
        var threshold = t + (Math.random() - 0.5) * 0.15;
        ctx.fillStyle = threshold < 0.5 ? color1 : color2;

        if (isHoriz) {
            ctx.fillRect(i, 0, 1, height);
        } else {
            ctx.fillRect(0, i, width, 1);
        }
    }
    return canvas;
};
