// Created: 2026-02-11T23:44:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora slider bridge — wires slider events to ALL scenes
// Modified: 2026-02-12T00:03:00-05:00 | Author: Gemini (Antigravity) | Change: Fix infinite restart loop — debounce + guard against duplicate listeners
// NOTE: All AIs modifying this file must add a dated comment.
// ─── AuroraSliderBridge ─────────────────────────────────────────────
// Utility that subscribes a Phaser scene to aurora-slider events.
// When the slider changes, the scene restarts to re-render with new colors.
// Usage: call `AuroraSliderBridge.wire(this)` in any scene's create().

import { Scene } from 'phaser';
import { aurora } from './AuroraTheme';

// Track which scenes have pending restarts to prevent infinite loops
const pendingRestarts = new Set<string>();

export class AuroraSliderBridge {
    /**
     * Wire a scene to listen for aurora-slider changes.
     * Default behavior: update aurora.slider and restart the scene (debounced).
     * Pass a custom handler to avoid full restart (for animation-heavy scenes).
     */
    static wire(scene: Scene, onSliderChange?: (value: number) => void): void {
        const sceneKey = scene.scene.key;

        // Guard: if we're inside a restart triggered by the slider, don't re-wire
        if (pendingRestarts.has(sceneKey)) {
            pendingRestarts.delete(sceneKey);
            // Still listen, but skip the immediate restart guard
        }

        let restartTimeout: ReturnType<typeof setTimeout> | null = null;

        const handler = (e: Event) => {
            const val = (e as CustomEvent).detail as number;
            aurora.slider = val;
            if (onSliderChange) {
                onSliderChange(val);
            } else {
                // Debounce: only restart once per 200ms to prevent infinite loops
                if (restartTimeout) clearTimeout(restartTimeout);
                restartTimeout = setTimeout(() => {
                    if (scene.scene.isActive(sceneKey)) {
                        pendingRestarts.add(sceneKey);
                        scene.scene.restart();
                    }
                }, 200);
            }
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
     * Wire a scene with a soft update (no restart).
     * Useful for scenes where restart would be jarring (e.g. animations in progress).
     * Caller provides a repaint callback that updates colors in-place.
     */
    static wireSoft(scene: Scene, repaint: (slider: number) => void): void {
        AuroraSliderBridge.wire(scene, (val) => {
            repaint(val);
        });
    }
}
