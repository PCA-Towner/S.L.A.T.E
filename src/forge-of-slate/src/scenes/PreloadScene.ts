// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: Dashboard preload — loading bar (spec 028 v2)
import Phaser from 'phaser';
import { SLATE } from '../config';

export class PreloadScene extends Phaser.Scene {
    constructor() {
        super({ key: 'PreloadScene' });
    }

    preload(): void {
        const { width, height } = this.cameras.main;
        const barWidth = width * 0.4;
        const barHeight = 4;
        const barX = (width - barWidth) / 2;
        const barY = height / 2 + 40;

        // Title
        this.add.text(width / 2, height / 2 - 20, 'S.L.A.T.E.', {
            fontFamily: SLATE.FONT.HEADING,
            fontSize: '32px',
            fontStyle: 'bold',
            color: SLATE.HEX.PRIMARY,
        }).setOrigin(0.5);

        this.add.text(width / 2, height / 2 + 16, 'Initializing dashboard...', {
            fontFamily: SLATE.FONT.MONO,
            fontSize: '12px',
            color: SLATE.HEX.ON_SURFACE_DIM,
        }).setOrigin(0.5);

        // Progress bar
        this.add.rectangle(barX + barWidth / 2, barY, barWidth, barHeight, SLATE.COLOR.GRID_LINE).setOrigin(0.5);
        const fill = this.add.rectangle(barX, barY, 0, barHeight, SLATE.COLOR.PRIMARY).setOrigin(0, 0.5);

        this.load.on('progress', (value: number) => { fill.width = barWidth * value; });

        // Placeholder load to trigger progress (no real assets yet — all procedural)
        this.load.json('dashboard-manifest', 'data:application/json,{"version":"2.0.0"}');
    }

    create(): void {
        // Route to the correct scene based on URL hash (set by main.ts hash router)
        const startScene = this.registry.get('startScene') || 'LandingScene';

        // Brief fade-in transition
        this.cameras.main.fadeIn(SLATE.TACTILE.TRANSITION, 0x0D, 0x1B, 0x2A);
        this.time.delayedCall(SLATE.TACTILE.TRANSITION, () => {
            this.scene.start(startScene);
        });
    }
}
