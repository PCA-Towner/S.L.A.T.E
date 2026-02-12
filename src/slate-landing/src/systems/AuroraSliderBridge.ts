// Created: 2026-02-11T23:44:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora slider bridge — wires slider events to ALL scenes
// NOTE: All AIs modifying this file must add a dated comment.
// ─── AuroraSliderBridge ─────────────────────────────────────────────
// Utility that subscribes a Phaser scene to aurora-slider events.
// When the slider changes, the scene restarts to re-render with new colors.
// Usage: call `AuroraSliderBridge.wire(this)` in any scene's create().
// Lightweight scenes restart; heavy scenes can pass a custom handler instead.

import { Scene } from 'phaser';
import { aurora } from './AuroraTheme';

export class AuroraSliderBridge {
    /**
     * Wire a scene to listen for aurora-slider changes.
     * Default behavior: update aurora.slider and restart the scene.
     * Pass a custom handler to avoid full restart (for animation-heavy scenes).
     */
    static wire(scene: Scene, onSliderChange?: (value: number) => void): void {
        const handler = (e: Event) => {
            const val = (e as CustomEvent).detail as number;
            aurora.slider = val;
            if (onSliderChange) {
                onSliderChange(val);
            } else {
                // Default: restart scene to re-render with new colors
                scene.scene.restart();
            }
        };

        window.addEventListener('aurora-slider', handler);
        scene.events.once('shutdown', () => window.removeEventListener('aurora-slider', handler));
        scene.events.once('destroy', () => window.removeEventListener('aurora-slider', handler));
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
