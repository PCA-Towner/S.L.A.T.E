// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: Tactile feedback system for 244Hz responsive UI
// Spec 028 NFR-007: Tactile feedback on all interactive elements

import Phaser from 'phaser';
import { SLATE } from '../config';

const T = SLATE.TACTILE;

/** Make any game object tactile — adds hover lift, click depress, glow pulse */
export function makeTactile(
    scene: Phaser.Scene,
    obj: Phaser.GameObjects.GameObject & { setScale: Function; scaleX: number; scaleY: number },
    opts?: { glow?: boolean; sound?: boolean }
): void {
    const baseScaleX = obj.scaleX;
    const baseScaleY = obj.scaleY;

    obj.setInteractive({ useHandCursor: true });

    obj.on('pointerover', () => {
        scene.tweens.add({
            targets: obj,
            scaleX: baseScaleX * 1.06,
            scaleY: baseScaleY * 1.06,
            duration: T.HOVER_SCALE,
            ease: 'Back.easeOut',
        });
    });

    obj.on('pointerout', () => {
        scene.tweens.add({
            targets: obj,
            scaleX: baseScaleX,
            scaleY: baseScaleY,
            duration: T.HOVER_SCALE,
            ease: 'Sine.easeOut',
        });
    });

    obj.on('pointerdown', () => {
        scene.tweens.add({
            targets: obj,
            scaleX: baseScaleX * 0.94,
            scaleY: baseScaleY * 0.94,
            duration: T.CLICK_DEPRESS,
            ease: 'Power2',
        });
    });

    obj.on('pointerup', () => {
        scene.tweens.add({
            targets: obj,
            scaleX: baseScaleX,
            scaleY: baseScaleY,
            duration: T.CLICK_RELEASE,
            ease: 'Back.easeOut',
        });
    });
}

/** Shake the camera — call on errors */
export function shakeCamera(scene: Phaser.Scene): void {
    scene.cameras.main.shake(T.SHAKE_DURATION, T.SHAKE_INTENSITY / 1000);
}

/** Pulse a status jewel (circle) with glow animation */
export function pulseJewel(scene: Phaser.Scene, circle: Phaser.GameObjects.Arc, color: number): void {
    circle.setFillStyle(color, 0.9);
    scene.tweens.add({
        targets: circle,
        alpha: { from: 1, to: 0.5 },
        duration: T.GLOW_PULSE,
        yoyo: true,
        repeat: -1,
        ease: 'Sine.easeInOut',
    });
}

/** Smooth scene transition — fade out current, start target */
export function transitionTo(scene: Phaser.Scene, targetScene: string, data?: object): void {
    scene.cameras.main.fadeOut(T.TRANSITION, 0x0D, 0x1B, 0x2A);
    scene.cameras.main.once('camerafadeoutcomplete', () => {
        scene.scene.start(targetScene, data);
    });
}

/** Draw the blueprint grid background (shared across all scenes) */
export function drawBlueprintGrid(scene: Phaser.Scene): Phaser.GameObjects.Graphics {
    const { width, height } = scene.cameras.main;
    const gfx = scene.add.graphics();
    const gridSize = SLATE.GRID_SIZE;

    // Faint grid lines
    gfx.lineStyle(1, SLATE.COLOR.GRID_LINE, 0.15);
    for (let x = 0; x <= width; x += gridSize) {
        gfx.lineBetween(x, 0, x, height);
    }
    for (let y = 0; y <= height; y += gridSize) {
        gfx.lineBetween(0, y, width, y);
    }

    // Major grid lines every 4 cells
    gfx.lineStyle(1, SLATE.COLOR.GRID_LINE, 0.3);
    for (let x = 0; x <= width; x += gridSize * 4) {
        gfx.lineBetween(x, 0, x, height);
    }
    for (let y = 0; y <= height; y += gridSize * 4) {
        gfx.lineBetween(0, y, width, y);
    }

    // Center crosshair
    gfx.lineStyle(1, SLATE.COLOR.BLUEPRINT_ACCENT, 0.08);
    gfx.lineBetween(width / 2, 0, width / 2, height);
    gfx.lineBetween(0, height / 2, width, height / 2);

    return gfx;
}

/** Create a tactile button with label */
export function createButton(
    scene: Phaser.Scene,
    x: number,
    y: number,
    label: string,
    onClick: () => void,
    width: number = 140,
    height: number = 36,
): Phaser.GameObjects.Container {
    const bg = scene.add.rectangle(0, 0, width, height, SLATE.COLOR.SURFACE_ELEVATED, 0.9)
        .setStrokeStyle(1, SLATE.COLOR.PRIMARY, 0.6);

    const text = scene.add.text(0, 0, label, {
        fontFamily: SLATE.FONT.MONO,
        fontSize: '13px',
        color: SLATE.HEX.ON_SURFACE,
    }).setOrigin(0.5);

    const container = scene.add.container(x, y, [bg, text]);
    container.setSize(width, height);

    makeTactile(scene, container);
    container.on('pointerdown', onClick);

    return container;
}

/** FPS overlay (toggle with F12) — NFR-009 */
export class FPSOverlay {
    private text: Phaser.GameObjects.Text;
    private visible = false;

    constructor(scene: Phaser.Scene) {
        this.text = scene.add.text(8, 8, '', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '11px',
            color: SLATE.HEX.BLUEPRINT_ACCENT,
            backgroundColor: 'rgba(13,27,42,0.85)',
            padding: { x: 6, y: 4 },
        }).setDepth(9999).setScrollFactor(0).setVisible(false);

        scene.input.keyboard?.on('keydown-F12', () => {
            this.visible = !this.visible;
            this.text.setVisible(this.visible);
        });
    }

    update(scene: Phaser.Scene): void {
        if (!this.visible) return;
        const fps = Math.round(scene.game.loop.actualFps);
        const delta = scene.game.loop.delta.toFixed(1);
        const target = SLATE.TARGET_FPS;
        const color = fps >= target * 0.9 ? SLATE.HEX.JEWEL_ACTIVE :
                      fps >= target * 0.5 ? SLATE.HEX.JEWEL_PENDING : SLATE.HEX.JEWEL_ERROR;
        this.text.setColor(color);
        this.text.setText(`FPS: ${fps}/${target} | ${delta}ms`);
    }
}
