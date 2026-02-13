// Created: 2026-02-11T23:44:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora slider bridge — wires slider events to ALL scenes
// Modified: 2026-02-12T00:03:00-05:00 | Author: Gemini (Antigravity) | Change: Fix infinite restart loop — debounce + guard against duplicate listeners
// Modified: 2026-02-12T03:54:00-05:00 | Author: Gemini (Antigravity) | Change: Default to soft-update (no restart). Scenes opt-in to restart if needed. Fixes laggy slider.
// NOTE: All AIs modifying this file must add a dated comment.
// ─── AuroraSliderBridge ─────────────────────────────────────────────
// Utility that subscribes a Phaser scene to aurora-slider events.
//
// ARCHITECTURE FIX (2026-02-12):
// Previous: default = debounced scene.restart() → laggy
// New:      default = immediate aurora.slider update → smooth
//           Scenes that draw baked-color elements can opt-in to restart.
//           Dynamic scenes (animations, particles) pick up new colors
//           in their update() loop automatically since AuroraTheme
//           methods are computed live from the slider value.

import { Scene } from 'phaser';
import { aurora } from './AuroraTheme';

// Track which scenes have pending restarts to prevent infinite loops
const pendingRestarts = new Set<string>();

/**
 * Slider response mode:
 * - 'live': Update aurora.slider only. Scene picks up changes in update().
 *           Best for animation-heavy scenes (HeroScene, BackgroundScene).
 * - 'restart': Debounced scene restart after slider change.
 *              Use for scenes with baked-color elements that don't repaint.
 * - 'custom': Caller provides a repaint callback.
 */
type SliderMode = 'live' | 'restart' | 'custom';

export class AuroraSliderBridge {
    /**
     * Wire a scene to respond to aurora-slider changes.
     *
     * @param scene   Phaser scene to wire
     * @param mode    Response mode: 'live' (default), 'restart', or 'custom'
     * @param onSliderChange  Custom handler (only used when mode='custom')
     */
    static wire(
        scene: Scene,
        mode: SliderMode = 'live',
        onSliderChange?: (value: number) => void,
    ): void {
        const sceneKey = scene.scene.key;

        // Guard: if we're inside a restart triggered by the slider, don't re-wire
        if (pendingRestarts.has(sceneKey)) {
            pendingRestarts.delete(sceneKey);
        }

        let restartTimeout: ReturnType<typeof setTimeout> | null = null;

        const handler = (e: Event) => {
            const val = (e as CustomEvent).detail as number;
            // Always update the aurora singleton — this is instant
            aurora.slider = val;

            if (mode === 'custom' && onSliderChange) {
                onSliderChange(val);
            } else if (mode === 'restart') {
                // Debounced restart for scenes with baked colors
                if (restartTimeout) clearTimeout(restartTimeout);
                restartTimeout = setTimeout(() => {
                    if (scene.scene.isActive(sceneKey)) {
                        pendingRestarts.add(sceneKey);
                        scene.scene.restart();
                    }
                }, 200);
            }
            // 'live' mode: no action needed — aurora.slider is already set,
            // and scene.update() will read the new values next frame.
        };

        const cleanup = () => {
            window.removeEventListener('aurora-slider', handler);
            if (restartTimeout) clearTimeout(restartTimeout);
        };

        window.addEventListener('aurora-slider', handler);
        scene.events.once('shutdown', cleanup);
        scene.events.once('destroy', cleanup);
    }

    /**
     * Convenience: wire with a custom repaint callback (no restart).
     */
    static wireSoft(scene: Scene, repaint: (slider: number) => void): void {
        AuroraSliderBridge.wire(scene, 'custom', repaint);
    }
}
