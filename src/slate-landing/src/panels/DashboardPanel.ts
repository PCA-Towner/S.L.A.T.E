// Created: 2026-02-11T23:32:00-05:00 | Author: Gemini (Antigravity) | Change: Modular panel base class
// NOTE: All AIs modifying this file must add a dated comment.
// ─── DashboardPanel ─────────────────────────────────────────────────────
// Unix philosophy: each panel does ONE thing well.
// All dashboard panels extend this base class for consistent interface.

import { Scene, GameObjects } from 'phaser';
import { aurora, sampleAurora, hslToHex, hexToCSS, FONTS, WEIGHT, ENGINEERING } from '../systems/AuroraTheme';

export interface PanelConfig {
    x: number;
    y: number;
    width: number;
    height: number;
}

/**
 * Base class for all modular dashboard panels.
 * Each panel owns its own creation, update loop, and data binding.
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
        this.scene.add.rectangle(x + w / 2, y + h / 2, w, h, aurora.getSurface(), 0.8)
            .setStrokeStyle(1, aurora.getBorderColor(), 0.3);
        this.scene.add.text(x + 15, y + 8, title, {
            fontFamily: FONTS.MONO,
            fontSize: '10px', color: hexToCSS(ENGINEERING.DIMENSION_COLOR), letterSpacing: 2,
        });
    }

    protected label(x: number, y: number, text: string): GameObjects.Text {
        return this.scene.add.text(x, y, text, {
            fontFamily: FONTS.MONO,
            fontSize: '8px', color: hexToCSS(ENGINEERING.DIMENSION_COLOR), letterSpacing: 1,
        });
    }

    protected value(x: number, y: number, text: string, size = '16px'): GameObjects.Text {
        return this.scene.add.text(x, y, text, {
            fontFamily: FONTS.BODY,
            fontSize: size, fontStyle: WEIGHT.BOLD, color: aurora.getTextPrimary(),
        });
    }

    protected mono(x: number, y: number, text: string, color?: string): GameObjects.Text {
        return this.scene.add.text(x, y, text, {
            fontFamily: FONTS.MONO,
            fontSize: '10px', color: color ?? aurora.getTextSecondary(),
        });
    }
}
