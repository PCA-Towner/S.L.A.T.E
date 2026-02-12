// Created: 2026-02-12T01:25:00-05:00 | Author: Gemini (Antigravity)
// Change: Parallax mouse-follow system for false 3D depth in 2D Phaser scenes
// NOTE: All AIs modifying this file must add a dated comment.
// ─── ParallaxManager ────────────────────────────────────────────────────
// Tracks mouse position and applies subtle positional offsets to registered
// game objects, creating a false-3D layered depth effect in 2D.
//
// USAGE:
//   const parallax = new ParallaxManager(this);
//   parallax.register(bgLayer, 0.02);       // barely moves
//   parallax.register(midLayer, 0.05);      // subtle shift
//   parallax.register(fgElement, 0.12);     // stronger follow
//   // In update(): parallax.update();
//
// The effect creates the illusion that elements are on different planes.
// Foreground elements track the mouse more aggressively than background.

import { Scene, GameObjects } from 'phaser';

interface ParallaxLayer {
    target: GameObjects.GameObject & { x: number; y: number };
    originX: number;
    originY: number;
    depth: number;  // 0.01 = barely moves, 0.2 = strong follow
}

export class ParallaxManager {
    private scene: Scene;
    private layers: ParallaxLayer[] = [];
    private mouseX = 0;
    private mouseY = 0;
    private centerX: number;
    private centerY: number;
    private smoothX = 0;
    private smoothY = 0;
    private readonly SMOOTHING = 0.08; // Low = smoother, high = snappier

    constructor(scene: Scene) {
        this.scene = scene;
        this.centerX = scene.scale.width / 2;
        this.centerY = scene.scale.height / 2;

        // Track mouse globally
        scene.input.on('pointermove', (pointer: Phaser.Input.Pointer) => {
            this.mouseX = pointer.x;
            this.mouseY = pointer.y;
        });
    }

    /**
     * Register a game object for parallax.
     * @param target The Phaser object to shift
     * @param depth Movement intensity (0.01-0.3 typical)
     */
    register(
        target: GameObjects.GameObject & { x: number; y: number },
        depth: number,
    ): void {
        this.layers.push({
            target,
            originX: target.x,
            originY: target.y,
            depth,
        });
    }

    /**
     * Register multiple objects at the same depth.
     */
    registerAll(
        targets: (GameObjects.GameObject & { x: number; y: number })[],
        depth: number,
    ): void {
        for (const t of targets) this.register(t, depth);
    }

    /**
     * Call in scene update(). Smoothly interpolates all registered objects
     * toward the mouse-offset position.
     */
    update(): void {
        // Normalized mouse offset from center (-1 to +1)
        const rawX = (this.mouseX - this.centerX) / this.centerX;
        const rawY = (this.mouseY - this.centerY) / this.centerY;

        // Smooth interpolation for buttery feel
        this.smoothX += (rawX - this.smoothX) * this.SMOOTHING;
        this.smoothY += (rawY - this.smoothY) * this.SMOOTHING;

        for (const layer of this.layers) {
            if (!layer.target.active) continue;
            const maxShift = Math.min(this.centerX, this.centerY) * layer.depth;
            layer.target.x = layer.originX + this.smoothX * maxShift;
            layer.target.y = layer.originY + this.smoothY * maxShift;
        }
    }

    /**
     * Get the current smoothed mouse offset for manual use.
     * Returns { x, y } in range [-1, +1].
     */
    getOffset(): { x: number; y: number } {
        return { x: this.smoothX, y: this.smoothY };
    }

    /** Remove all registered layers (e.g. on scene shutdown) */
    destroy(): void {
        this.layers.length = 0;
    }
}

// ═══════════════════════════════════════════════════════════════════
// GLOW UTILITIES — lit text + surface reflections
// ═══════════════════════════════════════════════════════════════════

/**
 * Add a radial glow behind a text object to simulate "lit" text.
 * The glow color matches the text color at reduced alpha.
 */
export function addTextGlow(
    scene: Scene,
    text: GameObjects.Text,
    glowColor: number = 0xFFFFFF,
    radius = 20,
    alpha = 0.15,
): GameObjects.Graphics {
    const g = scene.add.graphics();
    const bounds = text.getBounds();
    const cx = bounds.centerX;
    const cy = bounds.centerY;

    // Radial gradient approximation using concentric circles
    const steps = 6;
    for (let i = steps; i >= 0; i--) {
        const t = i / steps;
        const r = radius * (1 - t * 0.6);
        g.fillStyle(glowColor, alpha * t * t); // quadratic falloff
        g.fillCircle(cx, cy, r);
    }

    return g;
}

/**
 * Create a surface reflection line that responds to parallax offset.
 * Simulates light reflecting off a glass surface as the user moves the mouse.
 */
export function createSurfaceReflection(
    scene: Scene,
    x: number, y: number,
    width: number, height: number,
): GameObjects.Graphics {
    const g = scene.add.graphics();

    // Horizontal highlight line (moves with parallax)
    g.fillStyle(0xFFFFFF, 0.04);
    g.fillRect(x + 2, y + Math.round(height * 0.3), width - 4, 1);

    // Diagonal specular highlight
    g.lineStyle(1, 0xFFFFFF, 0.03);
    g.beginPath();
    g.moveTo(x + width * 0.2, y + 2);
    g.lineTo(x + width * 0.8, y + height * 0.15);
    g.strokePath();

    return g;
}
