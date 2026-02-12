// Created: 2026-02-11T23:32:00-05:00 | Author: Gemini (Antigravity) | Change: Modular panel base class
// Modified: 2026-02-12T01:25:00-05:00 | Author: Gemini (Antigravity) | Change: Larger text, clear glass frames, lit text glow
// NOTE: All AIs modifying this file must add a dated comment.
// ─── DashboardPanel ─────────────────────────────────────────────────────
// Unix philosophy: each panel does ONE thing well.
// All dashboard panels extend this base class for consistent interface.

import { Scene, GameObjects } from 'phaser';
import { aurora, hexToCSS, FONTS, WEIGHT, ENGINEERING } from '../systems/AuroraTheme';

export interface PanelConfig {
    x: number;
    y: number;
    width: number;
    height: number;
}

/**
 * Base class for all modular dashboard panels.
 * Each panel owns its own creation, update loop, and data binding.
 * All text uses "lit" styling — slight glow shadow for readability + premium feel.
 */
export abstract class DashboardPanel {
    protected scene: Scene;
    protected config: PanelConfig;
    protected elapsed = 0;

    constructor(scene: Scene, config: PanelConfig) {
        this.scene = scene;
        this.config = config;
    }

    /** Create the panel frame + title, then delegate to subclass */
    init(title: string): this {
        this.createFrame(title);
        this.create();
        return this;
    }

    /** Subclasses build their UI here */
    abstract create(): void;

    /** Called every frame — override for animations */
    update(delta: number): void {
        this.elapsed += delta / 1000;
    }

    /** Bind fresh data from API or simulation */
    abstract applyData(data: any): void;

    // ─── Shared utilities ─────────────────────────────────

    protected createFrame(title: string): void {
        const { x, y, width: w, height: h } = this.config;

        // Clear glass panel — visible frosted surface
        this.scene.add.rectangle(x + w / 2, y + h / 2, w, h, aurora.getSurface(), 0.12)
            .setStrokeStyle(1.5, aurora.getBorderColor(), 0.25);

        // Top edge shine — glass depth cue
        const shine = this.scene.add.graphics();
        shine.fillStyle(0xFFFFFF, 0.08);
        shine.fillRect(x + 2, y + 1, w - 4, 2);

        // Bottom subtle reflection
        const reflect = this.scene.add.graphics();
        reflect.fillStyle(0xFFFFFF, 0.02);
        reflect.fillRect(x + 4, y + h - 3, w - 8, 1);

        // Title with lit glow effect
        this.scene.add.text(x + 15, y + 10, title, {
            fontFamily: FONTS.MONO,
            fontSize: '14px',
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
            letterSpacing: 3,
            shadow: {
                offsetX: 0, offsetY: 0, blur: 8,
                color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
                fill: true, stroke: false,
            },
        });
    }

    /** Label text — engineering spec style with lit glow */
    protected label(x: number, y: number, text: string): GameObjects.Text {
        return this.scene.add.text(x, y, text, {
            fontFamily: FONTS.MONO,
            fontSize: '12px',
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
            letterSpacing: 1,
            shadow: {
                offsetX: 0, offsetY: 0, blur: 4,
                color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
                fill: true, stroke: false,
            },
        });
    }

    /** Large value text — bold, lit with warm glow */
    protected value(x: number, y: number, text: string, size = '22px'): GameObjects.Text {
        return this.scene.add.text(x, y, text, {
            fontFamily: FONTS.BODY,
            fontSize: size,
            fontStyle: WEIGHT.BOLD,
            color: aurora.getTextPrimary(),
            shadow: {
                offsetX: 0, offsetY: 0, blur: 10,
                color: 'rgba(255,255,255,0.3)',
                fill: true, stroke: false,
            },
        });
    }

    /** Mono-spaced detail text */
    protected mono(x: number, y: number, text: string, color?: string): GameObjects.Text {
        return this.scene.add.text(x, y, text, {
            fontFamily: FONTS.MONO,
            fontSize: '13px',
            color: color ?? aurora.getTextSecondary(),
        });
    }
}
